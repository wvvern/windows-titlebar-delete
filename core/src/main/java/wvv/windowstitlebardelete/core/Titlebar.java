package wvv.windowstitlebardelete.core;

import wvv.windowstitlebardelete.core.config.Config;
import wvv.windowstitlebardelete.core.config.ConfigCodec;
import wvv.windowstitlebardelete.core.win32.JnaWindow;
import wvv.windowstitlebardelete.core.win32.NativeWindow;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

public final class Titlebar {
    public static final String MOD_ID = "windowstitlebardelete";
    public static final String MOD_NAME = "Windows Titlebar Delete";
    public static final String KEY_NAME = "Toggle Titlebar";
    static final String CONFIG_FILE = "windowstitlebardelete.json";

    // Synchronized because Forge and NeoForge initialize mods off the client thread.
    private static Platform platform;
    private static File configFile;
    private static Config config = Config.DEFAULTS;
    private static NativeWindow window = NativeWindow.NONE;

    private Titlebar() {}

    public static synchronized void init(Platform platform) {
        init(platform, window(platform, System.getProperty("os.name", "")));
    }

    public static synchronized void init(Platform platform, NativeWindow nativeWindow) {
        Titlebar.platform = platform;
        configFile = new File(platform.configDir(), CONFIG_FILE);
        config = load();
        window = nativeWindow;
        DevMode.install(platform);
    }

    static NativeWindow window(Platform platform, String osName) {
        if (!osName.startsWith("Windows")) {
            platform.info(MOD_NAME + " is Windows-only; skipping on " + osName + ".");
            return NativeWindow.NONE;
        }
        try {
            return new JnaWindow();
        } catch (Throwable error) {
            nativeFailed(platform, error);
            return NativeWindow.NONE;
        }
    }

    public static synchronized void tick() {
        if (platform == null) return;
        // Leaving fullscreen or recreating the window restores the titlebar without notifying us.
        if (config.hidden()) writeStyle();
        DevMode.tick();
    }

    public static synchronized void toggle() {
        if (platform == null) return;
        config = config.withHidden(!config.hidden());
        save(config);
        writeStyle();
    }

    private static void writeStyle() {
        if (platform.isFullscreen()) return;
        try {
            if (!window.found()) return;
            int style = window.style();
            int wanted = config.hidden() ? Styles.hidden(style, config.keepResizeBorder()) : Styles.shown(style);
            if (wanted != style) window.setStyle(wanted);
        } catch (Throwable error) {
            nativeFailed(platform, error);
        }
    }

    public static synchronized Integer windowStyle() {
        try {
            return window.found() ? Integer.valueOf(window.style()) : null;
        } catch (Throwable error) {
            nativeFailed(platform, error);
            return null;
        }
    }

    private static void nativeFailed(Platform platform, Throwable error) {
        window = NativeWindow.NONE;
        platform.warn(MOD_NAME + " failed to update the window on " + platform.describe() + "; leaving the titlebar as is.", error);
    }

    public static synchronized boolean hidden() { return config.hidden(); }

    private static Config load() {
        if (!configFile.isFile()) {
            save(Config.DEFAULTS);
            return Config.DEFAULTS;
        }
        try {
            return ConfigCodec.decode(new String(Files.readAllBytes(configFile.toPath()), StandardCharsets.UTF_8));
        } catch (IOException | RuntimeException error) {
            platform.warn("Invalid config file " + configFile + "; using defaults.", error);
            return Config.DEFAULTS;
        }
    }

    private static void save(Config value) {
        try {
            File dir = configFile.getParentFile();
            if (dir != null) Files.createDirectories(dir.toPath());
            Files.write(configFile.toPath(), ConfigCodec.encode(value).getBytes(StandardCharsets.UTF_8));
        } catch (IOException error) {
            platform.warn("Failed to save " + configFile, error);
        }
    }
}
