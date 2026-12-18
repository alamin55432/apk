#!/usr/bin/env python3
import os
import shutil
from PIL import Image

RES_DIR = "android/app/src/main/res"
JAVA_DIR = "android/app/src/main/java/com/boithokkhana/app"
MANIFEST_PATH = "android/app/src/main/AndroidManifest.xml"
os.makedirs(JAVA_DIR, exist_ok=True)

# 1. Copy emerald-white "বৈ" launcher icons into all mipmap densities
sizes = {
    "mipmap-mdpi": (48, 108),
    "mipmap-hdpi": (72, 162),
    "mipmap-xhdpi": (96, 216),
    "mipmap-xxhdpi": (144, 324),
    "mipmap-xxxhdpi": (192, 432),
}
icon_sq = Image.open("assets/icon-512.png").convert("RGBA")
icon_rd = Image.open("assets/icon-round-512.png").convert("RGBA")
icon_fg = Image.open("assets/icon-fg-512.png").convert("RGBA")

for folder, (base_sz, fg_sz) in sizes.items():
    d = os.path.join(RES_DIR, folder)
    os.makedirs(d, exist_ok=True)
    icon_sq.resize((base_sz, base_sz), Image.LANCZOS).save(os.path.join(d, "ic_launcher.png"))
    icon_rd.resize((base_sz, base_sz), Image.LANCZOS).save(os.path.join(d, "ic_launcher_round.png"))
    icon_fg.resize((fg_sz, fg_sz), Image.LANCZOS).save(os.path.join(d, "ic_launcher_foreground.png"))

# 2. Pure white splash screen drawable
drawable_dir = os.path.join(RES_DIR, "drawable")
os.makedirs(drawable_dir, exist_ok=True)
shutil.copy("assets/splash.png", os.path.join(drawable_dir, "splash.png"))

# 3. Simple white background & emerald icon background
values_dir = os.path.join(RES_DIR, "values")
os.makedirs(values_dir, exist_ok=True)
with open(os.path.join(values_dir, "ic_launcher_background.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#059669</color>
</resources>
""")

with open(os.path.join(values_dir, "colors.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="colorPrimary">#059669</color>
    <color name="colorPrimaryDark">#FFFFFF</color>
    <color name="colorAccent">#059669</color>
    <color name="windowBackground">#FFFFFF</color>
</resources>
""")

with open(os.path.join(values_dir, "styles.xml"), "w", encoding="utf-8") as f:
    f.write("""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="AppTheme" parent="Theme.AppCompat.Light.DarkActionBar">
        <item name="colorPrimary">@color/colorPrimary</item>
        <item name="colorPrimaryDark">@color/colorPrimaryDark</item>
        <item name="colorAccent">@color/colorAccent</item>
        <item name="android:windowBackground">@color/windowBackground</item>
        <item name="android:windowLightStatusBar">true</item>
    </style>

    <style name="AppTheme.NoActionBar" parent="Theme.AppCompat.Light.NoActionBar">
        <item name="windowActionBar">false</item>
        <item name="windowNoTitle">true</item>
        <item name="android:background">#FFFFFF</item>
        <item name="android:windowBackground">#FFFFFF</item>
        <item name="android:statusBarColor">#FFFFFF</item>
        <item name="android:windowLightStatusBar">true</item>
    </style>

    <style name="AppTheme.NoActionBarLaunch" parent="Theme.SplashScreen">
        <item name="android:background">@drawable/splash</item>
        <item name="windowSplashScreenBackground">#FFFFFF</item>
        <item name="android:statusBarColor">#FFFFFF</item>
        <item name="android:windowLightStatusBar">true</item>
    </style>
</resources>
""")

# 4. Patch AndroidManifest.xml safely
with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
    manifest = f.read()

perms = [
    "android.permission.INTERNET",
    "android.permission.ACCESS_NETWORK_STATE",
    "android.permission.POST_NOTIFICATIONS",
    "android.permission.VIBRATE",
    "android.permission.WAKE_LOCK",
    "android.permission.FOREGROUND_SERVICE",
    "android.permission.FOREGROUND_SERVICE_MEDIA_PLAYBACK",
    "android.permission.RECEIVE_BOOT_COMPLETED",
]
perm_xml = ""
for p in perms:
    if p not in manifest:
        perm_xml += f'    <uses-permission android:name="{p}" />\n'
if perm_xml:
    manifest = manifest.replace("</manifest>", perm_xml + "</manifest>", 1)

if "android:usesCleartextTraffic" not in manifest:
    manifest = manifest.replace("<application", '<application\n        android:usesCleartextTraffic="true"', 1)

service_xml = """
        <service
            android:name=".MediaPlaybackService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="mediaPlayback" />
"""
if "MediaPlaybackService" not in manifest:
    manifest = manifest.replace("</application>", service_xml + "    </application>", 1)

with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
    f.write(manifest)

# 5. Write MediaPlaybackService.java
service_java = """package com.boithokkhana.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.session.MediaSession;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

public class MediaPlaybackService extends Service {
    public static final String CHANNEL_ID = "boithokkhana_media_channel";
    public static final int NOTIF_ID = 1001;
    public static final String ACTION_START = "com.boithokkhana.app.ACTION_START_MEDIA";
    public static final String ACTION_STOP = "com.boithokkhana.app.ACTION_STOP_MEDIA";

    private PowerManager.WakeLock wakeLock;
    private MediaSession mediaSession;

    @Override
    public void onCreate() {
        super.onCreate();
        createChannel();
        PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
        if (pm != null) {
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "boithokkhana:mediaLock");
            wakeLock.setReferenceCounted(false);
        }
        mediaSession = new MediaSession(this, "BoithokkhanaMedia");
        mediaSession.setActive(true);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            releaseWake();
            stopForeground(true);
            stopSelf();
            return START_NOT_STICKY;
        }

        String title = (intent != null && intent.getStringExtra("title") != null)
                ? intent.getStringExtra("title") : "বৈঠকখানা";
        String subtitle = (intent != null && intent.getStringExtra("subtitle") != null)
                ? intent.getStringExtra("subtitle") : "মিডিয়া চলছে";

        if (wakeLock != null && !wakeLock.isHeld()) {
            wakeLock.acquire(4L * 60L * 60L * 1000L);
        }

        Intent openIntent = new Intent(this, MainActivity.class);
        openIntent.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent contentPi = PendingIntent.getActivity(
                this, 0, openIntent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Intent stopIntent = new Intent(this, MediaPlaybackService.class);
        stopIntent.setAction(ACTION_STOP);
        PendingIntent stopPi = PendingIntent.getService(
                this, 1, stopIntent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder builder = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Notification.Builder(this, CHANNEL_ID)
                : new Notification.Builder(this);

        builder.setContentTitle(title)
                .setContentText(subtitle)
                .setSmallIcon(R.mipmap.ic_launcher)
                .setContentIntent(contentPi)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .addAction(android.R.drawable.ic_media_pause, "বন্ধ করুন", stopPi)
                .setStyle(new Notification.MediaStyle()
                        .setMediaSession(mediaSession.getSessionToken())
                        .setShowActionsInCompactView(0));

        Notification notification = builder.build();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIF_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        } else {
            startForeground(NOTIF_ID, notification);
        }
        return START_STICKY;
    }

    private void createChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                    CHANNEL_ID, "বৈঠকখানা মিডিয়া প্লেয়ার", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("ব্যাকগ্রাউন্ড ও লক স্ক্রিনে মিডিয়া কন্ট্রোল");
            ch.setShowBadge(false);
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.createNotificationChannel(ch);
        }
    }

    private void releaseWake() {
        try {
            if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
        } catch (Exception ignored) {}
    }

    @Override
    public void onDestroy() {
        releaseWake();
        if (mediaSession != null) {
            mediaSession.setActive(false);
            mediaSession.release();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
"""
with open(os.path.join(JAVA_DIR, "MediaPlaybackService.java"), "w", encoding="utf-8") as f:
    f.write(service_java)

# 6. Write MainActivity.java
main_java = """package com.boithokkhana.app;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    public static final String NOTIF_CHANNEL_ID = "boithokkhana_alerts";
    private int alertCounter = 2000;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().getDecorView().setBackgroundColor(Color.WHITE);
        createAlertChannel();
        requestNotifPermission();

        if (getBridge() != null && getBridge().getWebView() != null) {
            WebView wv = getBridge().getWebView();
            wv.setBackgroundColor(Color.WHITE);
            WebSettings ws = wv.getSettings();
            ws.setDomStorageEnabled(true);
            ws.setDatabaseEnabled(true);
            ws.setMediaPlaybackRequiresUserGesture(false);
            ws.setCacheMode(WebSettings.LOAD_DEFAULT);
            wv.addJavascriptInterface(new AndroidAppBridge(), "AndroidApp");
        }
    }

    @Override
    public void onPause() {
        super.onPause();
        if (getBridge() != null && getBridge().getWebView() != null) {
            getBridge().getWebView().resumeTimers();
        }
    }

    @Override
    public void onStop() {
        super.onStop();
        if (getBridge() != null && getBridge().getWebView() != null) {
            getBridge().getWebView().resumeTimers();
        }
    }

    private void requestNotifPermission() {
        if (Build.VERSION.SDK_INT >= 33) {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                    != PackageManager.PERMISSION_GRANTED) {
                ActivityCompat.requestPermissions(this,
                        new String[]{Manifest.permission.POST_NOTIFICATIONS}, 101);
            }
        }
    }

    private void createAlertChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                    NOTIF_CHANNEL_ID, "বৈঠকখানা বিজ্ঞপ্তি", NotificationManager.IMPORTANCE_HIGH);
            ch.setDescription("নতুন পোস্ট, মেসেজ ও গুরুত্বপূর্ণ আপডেট");
            ch.enableVibration(true);
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.createNotificationChannel(ch);
        }
    }

    public class AndroidAppBridge {
        @JavascriptInterface
        public void showNotification(String title, String body) {
            runOnUiThread(() -> {
                try {
                    Intent openIntent = new Intent(MainActivity.this, MainActivity.class);
                    openIntent.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                    PendingIntent pi = PendingIntent.getActivity(
                            MainActivity.this, 0, openIntent,
                            PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

                    Notification.Builder b = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                            ? new Notification.Builder(MainActivity.this, NOTIF_CHANNEL_ID)
                            : new Notification.Builder(MainActivity.this);
                    b.setContentTitle(title != null ? title : "বৈঠকখানা")
                            .setContentText(body != null ? body : "নতুন বিজ্ঞপ্তি")
                            .setSmallIcon(R.mipmap.ic_launcher)
                            .setAutoCancel(true)
                            .setContentIntent(pi)
                            .setPriority(Notification.PRIORITY_HIGH);

                    NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
                    if (nm != null) nm.notify(alertCounter++, b.build());
                } catch (Exception ignored) {}
            });
        }

        @JavascriptInterface
        public void startMediaSession(String title, String subtitle, boolean isPlaying) {
            runOnUiThread(() -> {
                try {
                    Intent svc = new Intent(MainActivity.this, MediaPlaybackService.class);
                    svc.setAction(MediaPlaybackService.ACTION_START);
                    svc.putExtra("title", title != null ? title : "বৈঠকখানা");
                    svc.putExtra("subtitle", subtitle != null ? subtitle : "চলছে");
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                        startForegroundService(svc);
                    } else {
                        startService(svc);
                    }
                } catch (Exception ignored) {}
            });
        }

        @JavascriptInterface
        public void stopMediaSession() {
            runOnUiThread(() -> {
                try {
                    Intent svc = new Intent(MainActivity.this, MediaPlaybackService.class);
                    svc.setAction(MediaPlaybackService.ACTION_STOP);
                    startService(svc);
                } catch (Exception ignored) {}
            });
        }
    }
}
"""
with open(os.path.join(JAVA_DIR, "MainActivity.java"), "w", encoding="utf-8") as f:
    f.write(main_java)

print("SUCCESS: setup_android.py completed cleanly!")
