# <img src="core/src/main/resources/assets/windowstitlebardelete/icon.png" alt="" width="40" height="40" align="absmiddle"> Windows Titlebar Delete

Removes the Windows titlebar from the Minecraft window. Press `Win+Up` to maximize the window for a borderless fullscreen layout without leaving windowed mode.

Windows only. On Linux and macOS the mod logs a single message and does nothing.

## Install

Download the jar for your Minecraft version and loader from [Modrinth](https://modrinth.com/mod/windows-titlebar-delete) or [GitHub Releases](https://github.com/wvvern/windows-titlebar-delete/releases) and drop it in your `mods` folder.

| Loader | Minecraft |
|--------|-----------|
| Fabric | 1.16.5, 1.17.1, 1.18.2, 1.19.x, 1.20.x, 1.21.x, 26.1 to 26.4 |
| Quilt | 1.16.5 to 1.21.x (Fabric jar) |
| NeoForge | 1.20.4, 1.20.6, 1.21.x, 26.1 to 26.4 |
| Forge | 1.8.9, 1.12.2, 1.16.5, 1.17.1, 1.18.2, 1.19.x, 1.20.1, 1.20.4 |

## Usage

Press `F12` in-game to toggle the titlebar (rebindable under **Controls -> Miscellaneous** as *Toggle Titlebar*).

The titlebar is hidden on a fresh install, and your toggle state is saved across restarts in `config/windowstitlebardelete.json`:

```json
{
  "hidden": true,
  "keepResizeBorder": true
}
```

- `hidden`: whether to hide the titlebar on startup, updated automatically when you toggle.
- `keepResizeBorder`: keeps the thin resize frame so you can drag edges and maximize with `Win+Up`. Set to `false` while the game is closed for a completely frameless window.

## Limits

- Does not modify the window in fullscreen. Toggling in fullscreen takes effect when you return to windowed mode.
- Toggling fullscreen on and off while unmaximized and borderless can slightly grow the window height each time.
- Leaves windows already set to `WS_POPUP` untouched, so other borderless-window mods stay in control.

## License

[Apache 2.0](LICENSE).

Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.

For build instructions and internals, see [ARCHITECTURE.md](ARCHITECTURE.md) and [RULES.md](RULES.md).
