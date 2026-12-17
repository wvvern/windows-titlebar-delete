package wvv.windowstitlebardelete.core;

import wvv.windowstitlebardelete.core.dev.Harness;

public final class DevMode {
    private static Harness.Host host;
    private static Harness harness;

    private DevMode() {}

    public static void register(Harness.Host harnessHost) {
        host = harnessHost;
    }

    static void install(Platform platform) {
        harness = host == null ? null : Harness.fromSystemProperty(platform, host);
    }

    static void tick() {
        if (harness != null) harness.tick();
    }
}
