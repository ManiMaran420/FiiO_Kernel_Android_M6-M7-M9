package org.dot.m6.launcher;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.AudioManager;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Native home: no service, polling timer, network access, or playback engine. */
public final class HomeActivity extends Activity {
    private static final int BG = Color.rgb(12, 14, 17), PANEL = Color.rgb(28, 33, 38);
    private static final int ACCENT = Color.rgb(155, 232, 199), INK = Color.rgb(239, 244, 241);
    private LinearLayout root, body;
    private TextView memory;
    private int page = 0;
    private List<ResolveInfo> apps = new ArrayList<>();
    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }
    private GradientDrawable shape(int color, int radius) {
        GradientDrawable d = new GradientDrawable(); d.setColor(color); d.setCornerRadius(dp(radius)); return d;
    }
    private TextView text(String value, int size, int color) {
        TextView t = new TextView(this); t.setText(value); t.setTextSize(size); t.setTextColor(color); return t;
    }
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(BG); getWindow().setNavigationBarColor(BG);
        root = new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(13), dp(12), dp(13), dp(10)); root.setBackgroundColor(BG);
        LinearLayout header = new LinearLayout(this); header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = text("D O T", 28, ACCENT); title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        header.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        memory = text("", 12, INK); header.addView(memory); root.addView(header);
        body = new LinearLayout(this); body.setOrientation(LinearLayout.VERTICAL);
        root.addView(body, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout nav = new LinearLayout(this);
        String[] names = {"Home", "Apps", "Device"};
        for (int i=0; i<names.length; i++) {
            final int destination = i; Button b = button(names[i]); b.setOnClickListener(v -> show(destination));
            nav.addView(b, new LinearLayout.LayoutParams(0, dp(48), 1));
        }
        root.addView(nav); setContentView(root);
        if (state != null) page = state.getInt("page",0);
    }
    @Override protected void onSaveInstanceState(Bundle state) {
        state.putInt("page",page); super.onSaveInstanceState(state);
    }
    @Override protected void onResume() {
        super.onResume();
        ActivityManager m = (ActivityManager)getSystemService(ACTIVITY_SERVICE);
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo(); m.getMemoryInfo(info);
        memory.setText((info.availMem / 1048576) + " MB free");
        Intent query = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        apps = new ArrayList<>(getPackageManager().queryIntentActivities(query,0));
        apps.removeIf(a -> getPackageName().equals(a.activityInfo.packageName));
        apps.sort(Comparator.comparing(a -> a.loadLabel(getPackageManager()).toString(), String.CASE_INSENSITIVE_ORDER));
        show(page);
    }
    private Button button(String name) {
        Button b = new Button(this); b.setText(name); b.setAllCaps(false);
        b.setTextColor(INK); b.setTextSize(15); b.setBackground(shape(PANEL, 8)); return b;
    }
    private void action(String name, Runnable callback) {
        Button b = button(name); LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1,dp(48));
        params.topMargin=dp(8); body.addView(b,params); b.setOnClickListener(v -> callback.run());
    }
    private void open(Intent intent) {
        try {startActivity(intent);} catch (android.content.ActivityNotFoundException | SecurityException ex) {
            Toast.makeText(this,"App unavailable",Toast.LENGTH_SHORT).show();
        }
    }
    private void launch(ResolveInfo app) {
        Intent i = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        i.setComponent(new ComponentName(app.activityInfo.packageName,app.activityInfo.name)); open(i);
    }
    private void show(int destination) {
        page = destination; body.removeAllViews();
        if (page == 1) {
            body.addView(text("Applications",22,INK));
            ListView list = new ListView(this); list.setDividerHeight(dp(1));
            list.setAdapter(new BaseAdapter(){
                public int getCount(){ return apps.size(); }
                public Object getItem(int i){return apps.get(i);}
                public long getItemId(int i){return i;}
                public View getView(int i, View convert, android.view.ViewGroup parent){
                    TextView t = convert instanceof TextView ? (TextView)convert : text("",17,INK);
                    t.setPadding(dp(12),dp(10),dp(8),dp(10)); t.setGravity(Gravity.CENTER_VERTICAL);
                    t.setMinHeight(dp(48)); t.setText(apps.get(i).loadLabel(getPackageManager())); return t;
                }
            });
            list.setOnItemClickListener((p,v,i,id) -> launch(apps.get(i)));
            body.addView(list,new LinearLayout.LayoutParams(-1,0,1));
        } else if (page == 2) {
            body.addView(text("Device",22,INK));
            ActivityManager m = (ActivityManager)getSystemService(ACTIVITY_SERVICE);
            ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo(); m.getMemoryInfo(info);
            body.addView(text("Android " + android.os.Build.VERSION.RELEASE + "\n" +
                    (info.totalMem/1048576) + " MB usable RAM\n" + (info.availMem/1048576) + " MB available\n" +
                    (m.isLowRamDevice() ? "Low-RAM mode active" : "Standard memory mode"),16,INK));
            action("Android settings", () -> open(new Intent(Settings.ACTION_SETTINGS)));
            action("Wi-Fi", () -> open(new Intent(Settings.ACTION_WIFI_SETTINGS)));
            action("Bluetooth", () -> open(new Intent(Settings.ACTION_BLUETOOTH_SETTINGS)));
            action("Storage", () -> open(new Intent(Settings.ACTION_INTERNAL_STORAGE_SETTINGS)));
        } else {
            body.addView(text("Music",23,INK));
            boolean found = false;
            for (ResolveInfo app : apps) {
                String label = app.loadLabel(getPackageManager()).toString();
                if (label.toLowerCase(java.util.Locale.ROOT).contains("fiio") && label.toLowerCase(java.util.Locale.ROOT).contains("music")) {
                    action(label, () -> launch(app)); found=true; break;
                }
            }
            if (!found) action("Browse music apps", () -> show(1));
            TextView volume = text("Media volume",14,ACCENT);
            LinearLayout.LayoutParams vl = new LinearLayout.LayoutParams(-1,-2); vl.topMargin=dp(18); body.addView(volume,vl);
            AudioManager audio = (AudioManager)getSystemService(AUDIO_SERVICE);
            SeekBar slider = new SeekBar(this); slider.setMax(audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
            slider.setProgress(audio.getStreamVolume(AudioManager.STREAM_MUSIC));
            slider.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                public void onProgressChanged(SeekBar s,int progress,boolean user) {
                    if (user) audio.setStreamVolume(AudioManager.STREAM_MUSIC,progress,0);
                }
                public void onStartTrackingTouch(SeekBar s) {}
                public void onStopTrackingTouch(SeekBar s) {}
            });
            body.addView(slider);
            action("All applications", () -> show(1));
            action("Settings", () -> open(new Intent(Settings.ACTION_SETTINGS)));
        }
    }
    @Override public void onBackPressed(){ if (page != 0) show(0); }
}
