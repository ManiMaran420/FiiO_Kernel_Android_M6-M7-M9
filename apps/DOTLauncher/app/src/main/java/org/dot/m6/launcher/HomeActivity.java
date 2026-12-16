package org.dot.m6.launcher;
import android.app.Activity;
import android.app.ActivityManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.provider.Settings;
import android.widget.*;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public final class HomeActivity extends Activity {
    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }
    @Override protected void onResume() {
        super.onResume();
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(18), dp(20), dp(18), dp(20));
        root.setBackgroundColor(Color.rgb(14, 16, 18));
        scroll.addView(root);
        setContentView(scroll);
        TextView title = new TextView(this);
        title.setText("D O T"); title.setTextSize(32); title.setTextColor(Color.WHITE);
        root.addView(title);
        ActivityManager manager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        manager.getMemoryInfo(info);
        TextView memory = new TextView(this);
        memory.setText((info.availMem / (1024 * 1024)) + " MB available");
        memory.setTextColor(Color.rgb(169, 196, 181));
        root.addView(memory);
        button(root, "Settings", new Intent(Settings.ACTION_SETTINGS));
        Intent query = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> apps = new ArrayList<>(getPackageManager().queryIntentActivities(query, 0));
        apps.sort(Comparator.comparing(x -> x.loadLabel(getPackageManager()).toString(), String.CASE_INSENSITIVE_ORDER));
        for (ResolveInfo app : apps) {
            if (getPackageName().equals(app.activityInfo.packageName)) continue;
            Intent launch = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
            launch.setComponent(new ComponentName(app.activityInfo.packageName, app.activityInfo.name));
            button(root, app.loadLabel(getPackageManager()).toString(), launch);
        }
    }
    private void button(LinearLayout root, String text, Intent intent) {
        Button b = new Button(this); b.setAllCaps(false); b.setText(text);
        b.setOnClickListener(v -> {
            try { startActivity(intent); }
            catch (android.content.ActivityNotFoundException | SecurityException ex) {
                Toast.makeText(this, "App unavailable", Toast.LENGTH_SHORT).show();
            }
        });
        root.addView(b, new LinearLayout.LayoutParams(-1, dp(52)));
    }
}
