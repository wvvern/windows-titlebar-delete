package wvv.windowstitlebardelete.core;

import wvv.windowstitlebardelete.core.win32.NativeWindow;

public final class FakeWindow implements NativeWindow {
    public static final int NORMAL = 0x16CF0000;

    public int style = NORMAL;
    public int writes;
    public boolean exists = true;
    public Error failure;

    @Override
    public boolean found() {
        if (failure != null) throw failure;
        return exists;
    }

    @Override
    public int style() {
        if (failure != null) throw failure;
        return style;
    }

    @Override
    public void setStyle(int value) {
        if (failure != null) throw failure;
        style = value;
        writes++;
    }
}
