package wvv.windowstitlebardelete.modern;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;
import wvv.windowstitlebardelete.core.Titlebar;

import java.io.File;
import java.util.Arrays;

public final class ModernHooks {
    private static KeyMapping key;

    private ModernHooks() {}

    public static void bootstrap(String loader, File configDir) {
        DevHooks.register();
        Titlebar.init(new ModernPlatform(loader, configDir));
    }

    public static void tick() {
        while (key().consumeClick()) Titlebar.toggle();
        Titlebar.tick();
    }

    public static KeyMapping[] withKey(KeyMapping[] keys) {
        if (Arrays.asList(keys).contains(key())) return keys;
        KeyMapping[] all = Arrays.copyOf(keys, keys.length + 1);
        all[keys.length] = key();
        return all;
    }

    private static KeyMapping key() {
        if (key == null) {
            int f12 = InputConstants.getKey("key.keyboard.f12").getValue();
            //? if >=1.21.9 {
            key = new KeyMapping(Titlebar.KEY_NAME, f12, KeyMapping.Category.MISC);
            //?} else {
            /*key = new KeyMapping(Titlebar.KEY_NAME, f12, "key.categories.misc");
            *///?}
        }
        return key;
    }
}
