# Architecture

Windows Titlebar Delete strips the Win32 titlebar style bits from the Minecraft window through JNA, with thin version adapters around a single Java 8 core.

| Folder | Contents |
|--------|----------|
| `core/` | All logic in plain Java 8, with no Minecraft, loader, Mixin, or LWJGL imports |
| `modern/` | Fabric, Forge, and NeoForge adapters for 1.16.5 to 26.4, built with Stonecutter |
| `legacy/` | Forge adapter for 1.8.9 and 1.12.2 |
| `tools/` | Lint, release notes, and hidden-desktop harness scripts |

`modern/` and `legacy/` are separate Gradle builds because no single toolchain supports both 1.8.9 and 26.x. Both compile `core/` directly into their jars.

## Flow

```mermaid
flowchart LR
    A[Client tick / F12] --> B[ModernHooks or Legacy TitlebarForge] --> C[Titlebar]
    C --> D[Styles]
    C --> E[JnaWindow via user32]
```

While `hidden` is `true`, each client tick reads `GWL_STYLE` and reapplies `Styles.hidden` only if the game restored the titlebar (for example after leaving fullscreen). When `hidden` is `false`, `Titlebar.tick` does nothing; only `Titlebar.toggle` writes `Styles.shown`.

## Where to look

| Area | Location |
|------|----------|
| Entry point and tick loop | `core/.../core/Titlebar.java` |
| Win32 style bit masks | `core/.../core/Styles.java` |
| Config file codec | `core/.../core/config/` |
| JNA `user32` / `kernel32` calls | `core/.../core/win32/JnaWindow.java` |
| Modern hooks and mixins | `modern/common/` |
| Legacy Forge events | `legacy/src/main/` |
| Hidden-desktop test harness | `core/src/harness/`, `tools/harness.ps1` |

## Good to know

- `JnaWindow` sticks to JNA APIs shared by JNA 3.4.0 (1.8.9) through 5.x (`Native.register`, `Pointer`, callbacks) and never bundles JNA or uses `jna-platform`.
- Windows with `WS_POPUP` are left untouched so fullscreen and other borderless mods stay in control.
- On non-Windows systems (or after any native error), `Titlebar` falls back to `NativeWindow.NONE`.
- Harness code in `core/src/harness/` and `modern/common/src/main/.../harness/` is excluded from release builds; release jars compile `core/src/release/java/.../DevMode.java` instead.
