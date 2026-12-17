package wvv.windowstitlebardelete.modern;

import wvv.windowstitlebardelete.core.DevMode;
import wvv.windowstitlebardelete.modern.harness.ModernHarnessHost;

final class DevHooks {
    private DevHooks() {}

    static void register() {
        DevMode.register(new ModernHarnessHost());
    }
}
