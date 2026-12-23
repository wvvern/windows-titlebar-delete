# Rules

## Setup

JDK 21 and 25 (Gradle downloads any node-specific JDKs automatically). Harness runs require Windows with PowerShell (`pwsh`).

## Code

- `core/` compiles for Java 8 and uses no Minecraft, loader, Mixin, LWJGL, AWT, Swing, or ImageIO types.
- Only `core.win32` may use JNA, restricted to APIs compatible with JNA 3.4.0 through 5.x (no `jna-platform`).
- Keep decisions in `core/`; mixin handlers and loader events only forward calls. Mixin handler names start with `wtd$`.
- Config objects are immutable; update via `with*` methods.
- Stonecutter comments (`//? if`) belong only in `modern/`, never in `core/`. Keep Stonecutter active on `26.4`.
- Release builds must never include harness code. Pass `--project-cache-dir .gradle-harness -Pharness=<dir>` for harness runs so caches stay isolated.
- Tracked text files are ASCII with spaces (no tabs, no trailing spaces, trailing newline). Comments explain why, not what. No `TODO` or `FIXME`.

## Test

Add or update a JUnit test in `core/src/test` for any core behavior change. Before pushing:

```bash
(cd modern && ./gradlew --configure-on-demand :core:check)
bash tools/lint.sh
python3 -m unittest discover -s tools -p 'test_*.py'
```

Build a single Minecraft version per Gradle invocation in `modern/` with `--configure-on-demand` so Loom caches do not collide across versions:

```bash
cd modern && ./gradlew --configure-on-demand :fabric:1.21.11:releaseJar :neoforge:1.21.11:releaseJar
cd legacy && ./gradlew build
```

Run the hidden-desktop harness on Windows before releasing:

```powershell
pwsh -Command "./tools/harness.ps1 -Targets forge-1.8.9,fabric-1.21.11,neoforge-26.4 -OutDir build\harness"
pwsh -Command "./tools/harness.ps1 -Targets forge-1.8.9,fabric-1.21.11,neoforge-26.4 -Commands remember.txt -OutDir build\harness-remember"
```

## Commit

`type: Imperative summary` (max 72 chars, no trailing period). Types: `feat`, `fix`, `perf`, `refactor`, `test`, `docs`, `ci`, `chore`.

## Release

1. Verify CI is green on `master` and harness runs pass on Windows.
2. For a full release, bump `mod_version` in `modern/gradle.properties` and add `## X.Y.Z` to `CHANGELOG.md` (`bash tools/release-notes.sh X.Y.Z` must print it). For a compatibility-only release of new Minecraft version(s), keep `mod_version` unchanged and add `## X.Y.Z+mc<node>` to `CHANGELOG.md` (`bash tools/release-notes.sh vX.Y.Z+mc<node>`).
3. Push `master`, then push tag `vX.Y.Z` for a full release (all 41 jars) or `vX.Y.Z+mc<node>` (e.g. `v2.0.1+mc26.4`) for a compatibility-only release that builds and publishes only new Minecraft node(s) not yet published under `vX.Y.Z` (rebuilding an already-published version requires bumping `mod_version`). CI publishes the GitHub release with attestations, uploads to Modrinth, sets versions to client-only, and syncs `modrinth/DESCRIPTION.md`.
