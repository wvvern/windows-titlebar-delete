<#
.SYNOPSIS
Tests each target on a hidden desktop and checks the window style from outside the game.

.DESCRIPTION
Runs the dev harness (core/src/harness/java/wvv/windowstitlebardelete/core/dev/Harness.java) with a commands file
from tools/harness/. Sound and narrator are disabled, and the game does not pause on focus loss.

Commands file format:
- Commands: "wait <ticks>", "toggle", "style", "fullscreen <on|off>", or "quit". Lines starting with "#" are comments.
- Each "style" command is a checkpoint: the game logs its window style to log.txt, and this script immediately reads
  the same window's style externally and verifies they match.
- Place an "# expect" line before each "style" command with <bit> <on|off> pairs (caption, thickframe, popup) or
  "style <hex>" (e.g. 0x16CF0000).
- Put "wait 40" after each "style" command so the window remains stable while the external style is sampled.
- Optional "# config-start <text>" initializes the config file before launch; otherwise no config file exists at start.
- Optional "# config-end <text>" asserts the saved config file contains <text> after shutdown.
- End the file with "quit".
- Forge 1.8.9 and 1.12.2 use <name>-legacy.txt instead of <name>.txt when present (legacy targets lack fullscreen).

A run passes when every checkpoint passes, log.txt has no "!" error lines, the game reaches "quit", and config-end
matches. Logs and result.txt are written to <OutDir>\<target>\. Exits 1 if any target fails.

.EXAMPLE
pwsh -Command "./tools/harness.ps1 -Targets forge-1.8.9,fabric-1.21.11,neoforge-26.3 -OutDir build\harness"
pwsh -Command "./tools/harness.ps1 -Targets forge-1.8.9,fabric-1.21.11,neoforge-26.3 -Commands remember.txt -OutDir build\harness-remember"
#>
param(
    # <loader>-<node>: forge-1.8.9 and forge-1.12.2 run in legacy/; all other targets run in modern/.
    [string[]]$Targets = @("forge-1.8.9", "forge-1.12.2"),
    # Output directory relative to the repository root.
    [string]$OutDir = "build\harness",
    [int]$TimeoutSeconds = 600,
    # Commands file in tools/harness/.
    [string]$Commands = "titlebar.txt"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$desktop = "WtdHarness"
$legacyVersions = @("1.8.9", "1.12.2")
$styleBits = @{ popup = 0x80000000; caption = 0x00C00000; thickframe = 0x00040000 }

Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class WtdOutside {
    private delegate bool EnumProc(IntPtr hwnd, IntPtr data);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr OpenDesktop(string name, int flags, bool inherit, uint access);
    [DllImport("user32.dll")]
    private static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32.dll")]
    private static extern bool EnumDesktopWindows(IntPtr desktop, EnumProc proc, IntPtr data);
    [DllImport("user32.dll")]
    private static extern int GetWindowThreadProcessId(IntPtr hwnd, out int pid);
    [DllImport("user32.dll")]
    private static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern int GetClassName(IntPtr hwnd, StringBuilder name, int length);
    [DllImport("user32.dll", EntryPoint = "GetWindowLongW")]
    private static extern int GetWindowLong(IntPtr hwnd, int index);

    // The visible top-level windows of a desktop as "pid|class|style", where style is GWL_STYLE in hexadecimal.
    public static string[] Windows(string desktopName) {
        // DESKTOP_READOBJECTS | DESKTOP_ENUMERATE.
        IntPtr desktop = OpenDesktop(desktopName, 0, false, 0x0041);
        if (desktop == IntPtr.Zero) return new string[0];
        List<string> found = new List<string>();
        try {
            EnumProc proc = delegate(IntPtr hwnd, IntPtr data) {
                if (!IsWindowVisible(hwnd)) return true;
                int pid;
                GetWindowThreadProcessId(hwnd, out pid);
                StringBuilder name = new StringBuilder(256);
                GetClassName(hwnd, name, name.Capacity);
                found.Add(pid + "|" + name + "|" + GetWindowLong(hwnd, -16).ToString("X8"));
                return true;
            };
            EnumDesktopWindows(desktop, proc, IntPtr.Zero);
            GC.KeepAlive(proc);
        } finally {
            CloseDesktop(desktop);
        }
        return found.ToArray();
    }
}
"@

function Set-Options([string]$runDir) {
    # Disable sound, narrator onboarding, and pause-on-lost-focus before launch.
    New-Item -ItemType Directory -Force $runDir | Out-Null
    @("soundCategory_master:0.0", "narrator:0", "onboardAccessibility:false", "pauseOnLostFocus:false", "tutorialStep:none",
        "skipMultiplayerWarning:true", "joinedFirstServer:true", "fullscreen:false", "exclusiveFullscreen:false") |
        Set-Content -Encoding ascii (Join-Path $runDir "options.txt")
}

function Set-FmlConfig([string]$runDir) {
    # Disable Forge/NeoForge earlyWindowControl so the game creates its own window like vanilla.
    $config = Join-Path $runDir "config"
    New-Item -ItemType Directory -Force $config | Out-Null
    $file = Join-Path $config "fml.toml"
    $lines = @(if (Test-Path $file) { Get-Content $file | Where-Object { $_ -notmatch "^\s*earlyWindowControl\s*=" } })
    @($lines) + "earlyWindowControl = false" | Set-Content -Encoding ascii $file
}

# Parse each "# expect" line before a "style" command, in order.
function Read-Expectations([string]$file) {
    $result = @()
    $pending = $null
    foreach ($line in Get-Content $file) {
        $trimmed = $line.Trim()
        if ($trimmed -match "^#\s*expect\s+(.+)$") {
            $words = $Matches[1] -split "\s+"
            if ($words.Count % 2 -ne 0) { throw "${file}: expect needs <bit> <on|off> pairs or style <hex>: $trimmed" }
            $pending = [ordered]@{}
            for ($i = 0; $i -lt $words.Count; $i += 2) {
                $full = $words[$i] -eq "style" -and $words[$i + 1] -match "^0x[0-9A-Fa-f]{8}$"
                if (-not $full -and (-not $styleBits.ContainsKey($words[$i]) -or $words[$i + 1] -notin @("on", "off"))) { throw "${file}: bad expect: $trimmed" }
                $pending[$words[$i]] = $words[$i + 1]
            }
        } elseif ($trimmed -eq "style") {
            $result += , $pending
            $pending = $null
        }
    }
    return , $result
}

# Read a "# <name> <text>" directive from a commands file, or return $null.
function Read-Directive([string]$file, [string]$name) {
    foreach ($line in Get-Content $file) { if ($line.Trim() -match "^#\s*$name\s+(.+)$") { return $Matches[1] } }
    return $null
}

# Collect all descendant PIDs of a process.
function Get-Descendants([int]$parent) {
    $all = Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId
    $ids = [Collections.Generic.HashSet[int]]::new()
    $queue = [Collections.Generic.Queue[int]]::new()
    $queue.Enqueue($parent)
    while ($queue.Count -gt 0) {
        $parentId = $queue.Dequeue()
        foreach ($child in $all | Where-Object { $_.ParentProcessId -eq $parentId -and $_.ProcessId -ne $parentId }) {
            if ($ids.Add([int]$child.ProcessId)) { $queue.Enqueue([int]$child.ProcessId) }
        }
    }
    return $ids
}

# Find Java processes whose command line references the harness directory.
function Get-GamePids([string]$harness) {
    return @(Get-CimInstance Win32_Process -Filter "Name = 'java.exe' OR Name = 'javaw.exe'" -Property ProcessId, CommandLine |
        Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($harness, [StringComparison]::OrdinalIgnoreCase) -ge 0 } |
        ForEach-Object { [int]$_.ProcessId })
}

# Return the GWL_STYLE of the visible LWJGL, GLFW, or SDL window for one of the given PIDs, or $null.
function Get-OutsideStyle([int[]]$pids) {
    foreach ($entry in [WtdOutside]::Windows($desktop)) {
        $windowPid, $class, $style = $entry -split "\|"
        if ($pids -contains [int]$windowPid -and ($class -eq "LWJGL" -or $class -eq "GLFW30" -or $class.StartsWith("SDL"))) {
            return [Convert]::ToInt32($style, 16)
        }
    }
    return $null
}

function Read-SharedLines([string]$file) {
    if (-not (Test-Path $file)) { return @() }
    $stream = [IO.File]::Open($file, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete)
    try { $text = [IO.StreamReader]::new($stream).ReadToEnd() } finally { $stream.Dispose() }
    return @($text -split "\r?\n" | Where-Object { $_ -ne "" })
}

function Stop-Run([int]$launcher, [string]$harness) {
    # Only kill a live launcher PID in case Windows has already recycled it.
    if (Get-Process -Id $launcher -ErrorAction SilentlyContinue) {
        @(Get-Descendants $launcher) + $launcher | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }
    }
    Get-GamePids $harness | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }
}

function Format-Style($style) { if ($null -eq $style) { "none" } else { "0x{0:X8}" -f $style } }

$failed = 0
foreach ($target in $Targets) {
    $loader, $version = $target -split "-", 2
    $harness = Join-Path $env:TEMP "wtd-harness\$target"
    $commandsFile = Join-Path $PSScriptRoot "harness\$Commands"
    if ($loader -eq "forge" -and $legacyVersions -contains $version) {
        $dir = Join-Path $root "legacy"; $task = ":${version}:runClientDev"; $runDir = Join-Path $dir "versions\$version\run"; $gradleOptions = ""
        $legacyFile = $commandsFile -replace "\.txt$", "-legacy.txt"
        if (Test-Path $legacyFile) { $commandsFile = $legacyFile }
    } elseif ($loader -in @("fabric", "quilt", "forge", "neoforge")) {
        $dir = Join-Path $root "modern"; $task = ":${loader}:${version}:runClient"; $runDir = Join-Path $dir "$loader\versions\$version\run"
        # Configure on demand to keep Loom caches isolated per version.
        $gradleOptions = "--configure-on-demand"
        if ($loader -eq "quilt") {
            $task = ":fabric:${version}:runClient"; $runDir = Join-Path $dir "fabric\versions\$version\run\quilt"; $gradleOptions += " -Pquilt"
            & (Join-Path $dir "gradlew.bat") --no-daemon --project-cache-dir .gradle-harness --configure-on-demand -p $dir "-Pharness=$harness" ":fabric:${version}:releaseJar" | Out-Null
            if ($LASTEXITCODE) { throw "failed to build harness jar for $target" }
        } elseif ($loader -ne "fabric") { Set-FmlConfig $runDir }
    } else {
        throw "unknown target: $target"
    }
    $expectations = Read-Expectations $commandsFile

    Set-Options $runDir
    $configFile = Join-Path $runDir "config\windowstitlebardelete.json"
    $configStart = Read-Directive $commandsFile "config-start"
    Remove-Item -Force $configFile -ErrorAction SilentlyContinue
    if ($configStart) {
        New-Item -ItemType Directory -Force (Split-Path -Parent $configFile) | Out-Null
        Set-Content -Encoding ascii $configFile $configStart
    }

    Remove-Item -Recurse -Force $harness -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force $harness | Out-Null
    Copy-Item $commandsFile (Join-Path $harness "commands.txt")

    Write-Host "[$target] launching hidden with $(Split-Path -Leaf $commandsFile)"
    $gradleLog = Join-Path $harness "gradle.log"
    $launcher = & (Join-Path $PSScriptRoot "run-hidden.ps1") -Desktop $desktop -Dir $dir -Task $task -Options $gradleOptions -Harness $harness -Log $gradleLog
    $harnessLog = Join-Path $harness "log.txt"
    $outside = [Collections.Generic.List[object]]::new()
    $gamePids = @()
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 250
        $alive = [bool](Get-Process -Id $launcher -ErrorAction SilentlyContinue)
        $lines = Read-SharedLines $harnessLog
        $styles = @($lines | Where-Object { $_ -match "^(style 0x|! style)" })
        # The window is stable for 40 ticks after each style line, so one sample now is the outside style of that checkpoint.
        while ($outside.Count -lt $styles.Count) {
            $seen = Get-OutsideStyle $gamePids
            if ($null -eq $seen) {
                $gamePids = Get-GamePids $harness
                $seen = Get-OutsideStyle $gamePids
            }
            Write-Host "[$target] $($styles[$outside.Count]) | outside $(Format-Style $seen)"
            $outside.Add($seen)
        }
        if (-not $alive) { break }
        if ($lines -contains "> quit") {
            $quitBy = (Get-Date).AddSeconds(30)
            while ((Get-Date) -lt $quitBy -and (Get-Process -Id $launcher -ErrorAction SilentlyContinue)) { Start-Sleep -Seconds 1 }
            break
        }
    }
    if (Get-Process -Id $launcher -ErrorAction SilentlyContinue) {
        Write-Host "[$target] still running; stopping it"
    }
    Stop-Run $launcher $harness

    $out = Join-Path $root "$OutDir\$target"
    Remove-Item -Recurse -Force $out -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force $out | Out-Null
    Get-ChildItem $harness -Include log.txt, gradle.log -File -Recurse | Copy-Item -Destination $out -Force

    $lines = Read-SharedLines $harnessLog
    $styles = @($lines | Where-Object { $_ -match "^(style 0x|! style)" })
    $report = @("target $target", "commands $(Split-Path -Leaf $commandsFile)")
    if ($styles.Count -ne $expectations.Count) { $report += "FAIL: $($styles.Count) style lines, expected $($expectations.Count)" }
    for ($i = 0; $i -lt $styles.Count; $i++) {
        $problems = @()
        $inGame = if ($styles[$i] -match "^style 0x([0-9A-F]{8})") { [Convert]::ToInt32($Matches[1], 16) } else { $null }
        $seen = if ($i -lt $outside.Count) { $outside[$i] } else { $null }
        if ($null -eq $inGame) { $problems += "no in-game style" }
        if ($null -eq $seen) { $problems += "no outside style" }
        if ($null -ne $inGame -and $null -ne $seen -and $inGame -ne $seen) { $problems += "in-game and outside differ" }
        $expect = if ($i -lt $expectations.Count) { $expectations[$i] } else { $null }
        $expectText = if ($expect) { ($expect.GetEnumerator() | ForEach-Object { "$($_.Key) $($_.Value)" }) -join ", " } else { "nothing" }
        if ($expect -and $null -ne $seen) {
            foreach ($expectation in $expect.GetEnumerator()) {
                $bits = if ($expectation.Key -eq "style") { -1 } else { $styleBits[$expectation.Key] }
                $wanted = if ($expectation.Value -eq "on") { $bits } elseif ($expectation.Value -eq "off") { 0 } else { [Convert]::ToInt32($expectation.Value, 16) }
                if (($seen -band $bits) -ne $wanted) { $problems += "$($expectation.Key) is not $($expectation.Value)" }
            }
        }
        $status = if ($problems) { "FAIL: " + ($problems -join "; ") } else { "PASS" }
        $report += "checkpoint $($i + 1): expect $expectText | in-game $(Format-Style $inGame) | outside $(Format-Style $seen) | $status"
    }
    foreach ($err in $lines | Where-Object { $_.StartsWith("!") }) { $report += "FAIL: harness error: $err" }
    if ($lines -notcontains "> quit") { $report += "FAIL: game did not reach quit" }
    $configEnd = Read-Directive $commandsFile "config-end"
    if ($configEnd) {
        $saved = if (Test-Path $configFile) { Get-Content -Raw $configFile } else { "" }
        $report += "config file after the run: expect $configEnd | $(if ($saved.Contains($configEnd)) { 'PASS' } else { 'FAIL' })"
    }
    $result = if ($report -cmatch "FAIL") { $failed++; "FAIL" } else { "PASS" }
    $report + "result $result" | Set-Content -Encoding ascii (Join-Path $out "result.txt")
    Write-Host "[$target] ${result}: $($styles.Count) checkpoints, results in $out"
}
exit $(if ($failed) { 1 } else { 0 })
