package wvv.windowstitlebardelete.core.win32;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

class JnaWindowTest {
    @Test
    void findsNoWindowInATestProcess() {
        assumeTrue(System.getProperty("os.name", "").startsWith("Windows"), "only on Windows");
        assertFalse(new JnaWindow().found());
    }
}
