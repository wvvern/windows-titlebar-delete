package wvv.windowstitlebardelete.core;

final class Styles {
    static final int WS_POPUP = 0x80000000;
    static final int WS_CAPTION = 0x00C00000;
    static final int WS_SYSMENU = 0x00080000;
    static final int WS_THICKFRAME = 0x00040000;
    static final int WS_MINIMIZEBOX = 0x00020000;
    static final int WS_MAXIMIZEBOX = 0x00010000;

    private static final int TITLEBAR = WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;

    private Styles() {}

    static int hidden(int style, boolean keepBorder) {
        if (isPopup(style)) return style;
        int bare = (style & ~TITLEBAR) | WS_MAXIMIZEBOX;
        return keepBorder ? bare | WS_THICKFRAME : bare & ~WS_THICKFRAME;
    }

    static int shown(int style) {
        return isPopup(style) ? style : style | TITLEBAR | WS_MAXIMIZEBOX | WS_THICKFRAME;
    }

    // Popup windows are fullscreen or managed by another borderless mod; leave them alone.
    private static boolean isPopup(int style) {
        return (style & WS_POPUP) != 0;
    }
}
