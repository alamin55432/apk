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

# 2. Replace ALL Capacitor default splash.png files (port/land/all densities) with pure white
drawable_dir = os.path.join(RES_DIR, "drawable")
os.makedirs(drawable_dir, exist_ok=True)
shutil.copy("assets/splash.png", os.path.join(drawable_dir, "splash.png"))
for root, _, files in os.walk(RES_DIR):
    for fn in files:
        if fn.lower().startswith("splash") and fn.lower().endswith((".png", ".jpg", ".webp")):
            shutil.copy("assets/splash.png", os.path.join(root, fn))

# Remove default Capacitor vector foreground XML if present (so adaptive icons use our png)
for v24_file in [
    os.path.join(RES_DIR, "drawable-v24", "ic_launcher_foreground.xml"),
    os.path.join(RES_DIR, "drawable", "ic_launcher_background.xml"),
]:
    if os.path.exists(v24_file):
        os.remove(v24_file)

# Create a real transparent drawable XML for Android 12+ SplashScreen (prevents OS showing any logo)
with open(os.path.join(drawable_dir, "transparent_splash_icon.xml"), "w", encoding="utf-8") as f:
    f.write('''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">
    <solid android:color="@android:color/transparent" />
    <size android:width="1dp" android:height="1dp" />
</shape>
''')

# 2b. Copy custom sweet bird notification chime into res/raw/
raw_dir = os.path.join(RES_DIR, "raw")
os.makedirs(raw_dir, exist_ok=True)
if os.path.exists("assets/bird_chime.wav"):
    shutil.copy("assets/bird_chime.wav", os.path.join(raw_dir, "bird_chime.wav"))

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
        <item name="windowSplashScreenAnimatedIcon">@drawable/transparent_splash_icon</item>
        <item name="android:windowSplashScreenAnimatedIcon">@drawable/transparent_splash_icon</item>
        <item name="android:windowBackground">#FFFFFF</item>
        <item name="android:statusBarColor">#FFFFFF</item>
        <item name="android:windowLightStatusBar">true</item>
        <item name="postSplashScreenTheme">@style/AppTheme.NoActionBar</item>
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
    "android.permission.RECORD_AUDIO",
    "android.permission.MODIFY_AUDIO_SETTINGS",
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
        <activity
            android:name=".InAppBrowserActivity"
            android:exported="false"
            android:theme="@style/AppTheme.NoActionBar"
            android:configChanges="orientation|keyboardHidden|keyboard|screenSize|locale|smallestScreenSize|screenLayout|uiMode" />

        <service
            android:name=".MediaPlaybackService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="mediaPlayback"
            android:stopWithTask="false" />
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
import android.graphics.BitmapFactory;
import android.graphics.Color;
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
                .setSubText("বৈঠকখানা মিডিয়া")
                .setSmallIcon(R.mipmap.ic_launcher)
                .setLargeIcon(BitmapFactory.decodeResource(getResources(), R.mipmap.ic_launcher))
                .setColor(Color.parseColor("#059669"))
                .setShowWhen(false)
                .setContentIntent(contentPi)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setCategory(Notification.CATEGORY_TRANSPORT)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .addAction(android.R.drawable.ic_media_pause, "বিরতি", stopPi)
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
    public void onTaskRemoved(Intent rootIntent) {
        // Keep media playing in background / lock screen even when app task is closed
        super.onTaskRemoved(rootIntent);
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
"""
with open(os.path.join(JAVA_DIR, "MediaPlaybackService.java"), "w", encoding="utf-8") as f:
    f.write(service_java)


# 5b. Write InAppBrowserActivity.java (opens external links inside APK with white top bar)
inapp_java = """package com.boithokkhana.app;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

public class InAppBrowserActivity extends Activity {
    private WebView webView;
    private TextView titleView;
    private ProgressBar progressBar;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        String url = getIntent().getStringExtra("url");
        String initialTitle = getIntent().getStringExtra("title");
        if (url == null || url.trim().isEmpty()) {
            finish();
            return;
        }

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.WHITE);

        // Top Bar
        LinearLayout topBar = new LinearLayout(this);
        topBar.setOrientation(LinearLayout.HORIZONTAL);
        topBar.setGravity(Gravity.CENTER_VERTICAL);
        topBar.setBackgroundColor(Color.WHITE);
        int padH = dp(12);
        int padV = dp(10);
        topBar.setPadding(padH, padV, padH, padV);
        topBar.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView backBtn = new TextView(this);
        backBtn.setText("←");
        backBtn.setTextColor(Color.parseColor("#111827"));
        backBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        backBtn.setTypeface(null, Typeface.BOLD);
        backBtn.setPadding(dp(4), dp(2), dp(12), dp(2));
        backBtn.setOnClickListener(v -> onBackPressed());
        topBar.addView(backBtn);

        titleView = new TextView(this);
        titleView.setText((initialTitle != null && !initialTitle.trim().isEmpty()) ? initialTitle : "লোড হচ্ছে...");
        titleView.setTextColor(Color.parseColor("#111827"));
        titleView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        titleView.setTypeface(null, Typeface.BOLD);
        titleView.setSingleLine(true);
        titleView.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams titleLp = new LinearLayout.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        titleView.setLayoutParams(titleLp);
        topBar.addView(titleView);

        TextView closeBtn = new TextView(this);
        closeBtn.setText("✕");
        closeBtn.setTextColor(Color.parseColor("#059669"));
        closeBtn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        closeBtn.setTypeface(null, Typeface.BOLD);
        closeBtn.setPadding(dp(12), dp(2), dp(4), dp(2));
        closeBtn.setOnClickListener(v -> finish());
        topBar.addView(closeBtn);

        root.addView(topBar);

        // Divider
        View divider = new View(this);
        divider.setBackgroundColor(Color.parseColor("#E5E7EB"));
        divider.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(1)));
        root.addView(divider);

        // Thin emerald progress bar
        progressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progressBar.setMax(100);
        progressBar.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(3)));
        progressBar.getProgressDrawable().setColorFilter(
                Color.parseColor("#059669"), android.graphics.PorterDuff.Mode.SRC_IN);
        root.addView(progressBar);

        // WebView
        webView = new WebView(this);
        webView.setBackgroundColor(Color.WHITE);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setLoadWithOverviewMode(true);
        ws.setUseWideViewPort(true);
        ws.setBuiltInZoomControls(true);
        ws.setDisplayZoomControls(false);
        ws.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme() != null ? uri.getScheme().toLowerCase() : "";
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    return false; // stay inside this in-app WebView
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {}
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String loadedUrl) {
                String t = view.getTitle();
                if (t != null && !t.trim().isEmpty()) {
                    titleView.setText(t);
                }
                progressBar.setVisibility(View.GONE);
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView view, int newProgress) {
                if (newProgress < 100) {
                    progressBar.setVisibility(View.VISIBLE);
                    progressBar.setProgress(newProgress);
                } else {
                    progressBar.setVisibility(View.GONE);
                }
            }
        });

        LinearLayout.LayoutParams wvLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f);
        webView.setLayoutParams(wvLp);
        root.addView(webView);

        setContentView(root);
        webView.loadUrl(url);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.destroy();
        }
        super.onDestroy();
    }

    private int dp(int v) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }
}
"""
with open(os.path.join(JAVA_DIR, "InAppBrowserActivity.java"), "w", encoding="utf-8") as f:
    f.write(inapp_java)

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
import android.graphics.BitmapFactory;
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
    public static final String NOTIF_CHANNEL_ID = "boithokkhana_alerts_v2";
    private android.speech.tts.TextToSpeech tts;
    private boolean ttsReady = false;
    private int alertCounter = 2000;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().getDecorView().setBackgroundColor(Color.WHITE);
        createAlertChannel();
        initNativeTts();
        requestNotifPermission();

        if (getBridge() != null && getBridge().getWebView() != null) {
            WebView wv = getBridge().getWebView();
            wv.setBackgroundColor(Color.WHITE);
            WebSettings ws = wv.getSettings();
            ws.setDomStorageEnabled(true);
            ws.setDatabaseEnabled(true);
            ws.setMediaPlaybackRequiresUserGesture(false);
                        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
            wv.setWebChromeClient(new android.webkit.WebChromeClient() {
                @Override
                public void onPermissionRequest(final android.webkit.PermissionRequest request) {
                    runOnUiThread(() -> {
                        try {
                            if (ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.RECORD_AUDIO)
                                    != PackageManager.PERMISSION_GRANTED) {
                                ActivityCompat.requestPermissions(MainActivity.this,
                                        new String[]{Manifest.permission.RECORD_AUDIO}, 102);
                            }
                            request.grant(request.getResources());
                        } catch (Exception ignored) {
                            try { request.deny(); } catch (Exception ignored2) {}
                        }
                    });
                }
            });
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

    private void requestMicPermission() {
        try {
            if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
                    != PackageManager.PERMISSION_GRANTED) {
                ActivityCompat.requestPermissions(this,
                        new String[]{Manifest.permission.RECORD_AUDIO}, 102);
            }
        } catch (Exception ignored) {}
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

    private void initNativeTts() {
        try {
            tts = new android.speech.tts.TextToSpeech(this, status -> {
                if (status == android.speech.tts.TextToSpeech.SUCCESS) {
                    ttsReady = true;
                }
            });
        } catch (Exception ignored) {}
    }

    @Override
    public void onDestroy() {
        try {
            if (tts != null) {
                tts.stop();
                tts.shutdown();
            }
        } catch (Exception ignored) {}
        super.onDestroy();
    }

    private void createAlertChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                    NOTIF_CHANNEL_ID, "বৈঠকখানা বিজ্ঞপ্তি", NotificationManager.IMPORTANCE_HIGH);
            ch.setDescription("নতুন পোস্ট, মেসেজ ও গুরুত্বপূর্ণ আপডেট");
            ch.enableVibration(true);
            ch.setVibrationPattern(new long[]{0, 110, 70, 90});
            ch.enableLights(true);
            ch.setLightColor(Color.parseColor("#059669"));
            ch.setShowBadge(true);
            try {
                android.net.Uri soundUri = android.net.Uri.parse(
                        "android.resource://" + getPackageName() + "/" + R.raw.bird_chime);
                android.media.AudioAttributes aa = new android.media.AudioAttributes.Builder()
                        .setUsage(android.media.AudioAttributes.USAGE_NOTIFICATION)
                        .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build();
                ch.setSound(soundUri, aa);
            } catch (Exception ignored) {}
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
                    String nTitle = (title != null && !title.trim().isEmpty()) ? title : "বৈঠকখানা";
                    String nBody = (body != null && !body.trim().isEmpty()) ? body : "নতুন বিজ্ঞপ্তি";
                    b.setContentTitle(nTitle)
                            .setContentText(nBody)
                            .setSubText("বৈঠকখানা")
                            .setStyle(new Notification.BigTextStyle().bigText(nBody))
                            .setSmallIcon(R.mipmap.ic_launcher)
                            .setLargeIcon(BitmapFactory.decodeResource(getResources(), R.mipmap.ic_launcher))
                            .setColor(Color.parseColor("#059669"))
                            .setShowWhen(true)
                            .setWhen(System.currentTimeMillis())
                            .setAutoCancel(true)
                            .setCategory(Notification.CATEGORY_MESSAGE)
                            .setVisibility(Notification.VISIBILITY_PUBLIC)
                            .setDefaults(Notification.DEFAULT_LIGHTS | Notification.DEFAULT_VIBRATE)
                            .setSound(android.net.Uri.parse("android.resource://" + getPackageName() + "/" + R.raw.bird_chime))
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
        public void openInApp(String url, String title) {
            runOnUiThread(() -> {
                try {
                    if (url == null || url.trim().isEmpty()) return;
                    Intent i = new Intent(MainActivity.this, InAppBrowserActivity.class);
                    i.putExtra("url", url.trim());
                    i.putExtra("title", title != null ? title : "");
                    startActivity(i);
                } catch (Exception ignored) {}
            });
        }

        @JavascriptInterface
        public void speakText(String text, String lang) {
            runOnUiThread(() -> {
                try {
                    if (!ttsReady || tts == null || text == null || text.trim().isEmpty()) return;
                    java.util.Locale loc = (lang != null && lang.toLowerCase().startsWith("ar"))
                            ? new java.util.Locale("ar", "SA")
                            : new java.util.Locale("bn", "BD");
                    tts.setLanguage(loc);
                    tts.setSpeechRate(lang != null && lang.toLowerCase().startsWith("ar") ? 0.85f : 0.95f);
                    tts.speak(text.trim(), android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "bk_fc_" + System.currentTimeMillis());
                } catch (Exception ignored) {}
            });
        }

        @JavascriptInterface
        public void stopSpeech() {
            runOnUiThread(() -> {
                try {
                    if (tts != null) tts.stop();
                } catch (Exception ignored) {}
            });
        }

        @JavascriptInterface
        public String fetchTextNative(String targetUrl) {
            // CORS-free direct HTTP fetch for Bangladeshi news portals & bangla-kobita.com
            if (targetUrl == null || !targetUrl.startsWith("http")) return "";
            java.net.HttpURLConnection conn = null;
            try {
                java.net.URL url = new java.net.URL(targetUrl);
                conn = (java.net.HttpURLConnection) url.openConnection();
                conn.setInstanceFollowRedirects(true);
                conn.setConnectTimeout(7000);
                conn.setReadTimeout(9000);
                conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36");
                int code = conn.getResponseCode();
                if (code >= 200 && code < 400) {
                    java.io.BufferedReader br = new java.io.BufferedReader(
                            new java.io.InputStreamReader(conn.getInputStream(), "UTF-8"));
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = br.readLine()) != null && sb.length() < 400000) {
                        sb.append(line).append("\n");
                    }
                    br.close();
                    return sb.toString();
                }
            } catch (Exception ignored) {
            } finally {
                if (conn != null) conn.disconnect();
            }
            return "";
        }

        @JavascriptInterface
        public String downloadPdfBase64(String targetUrl) {
            // CORS-free direct PDF download (handles Google Drive redirects & confirms %PDF header)
            if (targetUrl == null || !targetUrl.startsWith("http")) return "";
            String curUrl = targetUrl;
            for (int hop = 0; hop < 4; hop++) {
                java.net.HttpURLConnection conn = null;
                try {
                    java.net.URL url = new java.net.URL(curUrl);
                    conn = (java.net.HttpURLConnection) url.openConnection();
                    conn.setInstanceFollowRedirects(true);
                    conn.setConnectTimeout(10000);
                    conn.setReadTimeout(20000);
                    conn.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36");
                    int code = conn.getResponseCode();
                    if (code >= 300 && code < 400) {
                        String loc = conn.getHeaderField("Location");
                        if (loc != null && loc.startsWith("http")) { curUrl = loc; continue; }
                    }
                    if (code >= 200 && code < 300) {
                        java.io.InputStream is = conn.getInputStream();
                        java.io.ByteArrayOutputStream bos = new java.io.ByteArrayOutputStream();
                        byte[] buf = new byte[8192];
                        int n;
                        int total = 0;
                        while ((n = is.read(buf)) != -1 && total < 20 * 1024 * 1024) {
                            bos.write(buf, 0, n);
                            total += n;
                        }
                        is.close();
                        byte[] data = bos.toByteArray();
                        if (data.length > 500 && data[0] == 0x25 && data[1] == 0x50 && data[2] == 0x44 && data[3] == 0x46) {
                            return android.util.Base64.encodeToString(data, android.util.Base64.NO_WRAP);
                        }
                    }
                    break;
                } catch (Exception ignored) {
                    break;
                } finally {
                    if (conn != null) conn.disconnect();
                }
            }
            return "";
        }

        @JavascriptInterface
        public void requestMicPermission() {
            runOnUiThread(() -> MainActivity.this.requestMicPermission());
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
