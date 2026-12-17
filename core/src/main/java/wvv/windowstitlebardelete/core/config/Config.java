package wvv.windowstitlebardelete.core.config;

public final class Config {
    public static final Config DEFAULTS = new Config(true, true);

    private final boolean hidden;
    private final boolean keepResizeBorder;

    public Config(boolean hidden, boolean keepResizeBorder) {
        this.hidden = hidden;
        this.keepResizeBorder = keepResizeBorder;
    }

    public boolean hidden() { return hidden; }

    public boolean keepResizeBorder() { return keepResizeBorder; }

    public Config withHidden(boolean value) {
        return new Config(value, keepResizeBorder);
    }
}
