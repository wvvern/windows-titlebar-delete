package wvv.windowstitlebardelete.modern.harness;

import net.minecraft.client.Minecraft;
import wvv.windowstitlebardelete.core.dev.Harness;

public final class ModernHarnessHost implements Harness.Host {
    @Override
    public void setFullscreen(boolean on) {
        //? if >=26.3 {
        Minecraft.getInstance().options.fullscreen().set(on);
        //?} else {
        /*com.mojang.blaze3d.platform.Window window = Minecraft.getInstance().getWindow();
        if (window.isFullscreen() != on) window.toggleFullScreen();
        *///?}
    }

    @Override
    public void quit() {
        // Architectury dev runs leave non-daemon pools alive, so exit explicitly after the game thread finishes.
        Thread game = Thread.currentThread();
        Thread exit = new Thread(() -> {
            try {
                game.join();
            } catch (InterruptedException e) {
                return;
            }
            System.exit(0);
        }, "wtd-harness-exit");
        exit.setDaemon(true);
        exit.start();
        Minecraft.getInstance().stop();
    }
}
