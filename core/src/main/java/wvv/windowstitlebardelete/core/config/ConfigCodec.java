package wvv.windowstitlebardelete.core.config;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class ConfigCodec {
    private static final String HIDDEN = "hidden";
    private static final String KEEP_RESIZE_BORDER = "keepResizeBorder";
    private static final Pattern HIDDEN_VALUE = value(HIDDEN);
    private static final Pattern KEEP_RESIZE_BORDER_VALUE = value(KEEP_RESIZE_BORDER);

    private ConfigCodec() {}

    public static String encode(Config config) {
        return "{\n  \"" + HIDDEN + "\": " + config.hidden()
                + ",\n  \"" + KEEP_RESIZE_BORDER + "\": " + config.keepResizeBorder() + "\n}\n";
    }

    public static Config decode(String text) {
        Config defaults = Config.DEFAULTS;
        return new Config(bool(HIDDEN_VALUE, text, defaults.hidden()), bool(KEEP_RESIZE_BORDER_VALUE, text, defaults.keepResizeBorder()));
    }

    private static Pattern value(String key) {
        return Pattern.compile('"' + key + "\"(?:\\s*:\\s*(true|false)\\b)?");
    }

    private static boolean bool(Pattern value, String text, boolean fallback) {
        Matcher matcher = value.matcher(text);
        if (!matcher.find()) return fallback;
        if (matcher.group(1) == null) throw new IllegalArgumentException(matcher.group() + " must be true or false");
        return Boolean.parseBoolean(matcher.group(1));
    }
}
