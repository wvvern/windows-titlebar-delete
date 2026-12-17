package wvv.windowstitlebardelete.core;

import java.io.File;

public interface Platform {
    String describe();

    File configDir();

    void info(String message);

    void warn(String message, Throwable error);

    boolean isFullscreen();
}
