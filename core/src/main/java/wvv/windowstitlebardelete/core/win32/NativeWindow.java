package wvv.windowstitlebardelete.core.win32;

public interface NativeWindow {
    NativeWindow NONE = new NativeWindow() {
        @Override
        public boolean found() { return false; }

        @Override
        public int style() { throw new IllegalStateException("no window"); }

        @Override
        public void setStyle(int style) { throw new IllegalStateException("no window"); }
    };

    boolean found();

    int style();

    void setStyle(int style);
}
