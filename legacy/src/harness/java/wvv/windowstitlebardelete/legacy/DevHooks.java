package wvv.windowstitlebardelete.legacy;

import wvv.windowstitlebardelete.core.DevMode;

final class DevHooks {
    private DevHooks() {}

    static void register() {
        DevMode.register(new LegacyHarnessHost());
    }
}
