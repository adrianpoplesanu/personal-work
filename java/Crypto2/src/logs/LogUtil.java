package logs;

public class LogUtil {
    public static void log(String message) {
        System.out.println("[ LOG ] " + message);
    }

    public static void log(String title, String message) {
        System.out.println("[ " + title + " ] " + message);
    }
}
