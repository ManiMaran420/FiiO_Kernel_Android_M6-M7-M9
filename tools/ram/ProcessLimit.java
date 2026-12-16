package org.dot.m6.tools;
import java.lang.reflect.Method;

// Android 7 only. Uses the framework's own cached-process policy, not force-stop.
public final class ProcessLimit {
    public static void main(String[] args) throws Exception {
        Class<?> nativeClass = Class.forName("android.app.ActivityManagerNative");
        Object am = nativeClass.getMethod("getDefault").invoke(null);
        Class<?> iface = Class.forName("android.app.IActivityManager");
        Method get = iface.getMethod("getProcessLimit");
        int before = ((Integer)get.invoke(am)).intValue();
        if (args.length == 1 && args[0].equals("get")) {
            System.out.println("DOT_PROCESS_LIMIT=" + before);
            return;
        }
        if (args.length != 2 || !args[0].equals("set"))
            throw new IllegalArgumentException("Use get or set -1|2|4");
        int limit = Integer.parseInt(args[1]);
        if (limit != -1 && limit != 2 && limit != 4)
            throw new IllegalArgumentException("Use standard (-1), 2 or 4 cached processes");
        iface.getMethod("setProcessLimit", int.class).invoke(am, limit);
        int after = ((Integer)get.invoke(am)).intValue();
        if (after != limit) throw new IllegalStateException("Framework did not accept limit: "+after);
        System.out.println("DOT_PREVIOUS_LIMIT="+before);
        System.out.println("DOT_PROCESS_LIMIT="+after);
    }
}
