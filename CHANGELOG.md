# Changelog

## 2.0.1+mc26.4

Compatibility release for Minecraft 26.4 and 26.4.1 on Fabric and NeoForge. Older Minecraft versions are unchanged from `v2.0.1`.

- compat: Support Minecraft 26.4 and 26.4.1 on Fabric and NeoForge

## 2.0.1

- build: Package the Apache-2.0 `LICENSE` file in modern and legacy release jars

## 2.0.0

Ground-up rewrite supporting Minecraft 1.8.9 through 26.3 across Fabric, Quilt, Forge, and NeoForge.

- feat: Support Fabric, Forge, and NeoForge across Minecraft 1.8.9, 1.12.2, and 1.16.5 to 26.3
- feat: Add a rebindable Toggle Titlebar keybind under Controls (default F12)
- feat: Remember hidden/shown state across restarts in config/windowstitlebardelete.json
- feat: Add keepResizeBorder config option to optionally strip the thin resize frame
- feat: Add new pixel-art mod icon
- fix: Match the game window by process ID and window class instead of window title
- fix: Re-hide the titlebar after leaving fullscreen on all versions
- compat: Drop the Fabric API dependency (Fabric Loader only; Fabric jars work on Quilt through 1.21.11)
- config: Start with the titlebar hidden on fresh installs
