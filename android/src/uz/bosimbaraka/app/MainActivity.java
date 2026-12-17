package uz.bosimbaraka.app;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ContentValues;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.FrameLayout;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;

/**
 * Bosim Baraka — Android ilova.
 * Serverdagi mobil interfeysni (/app/) WebView ichida ochadi va unga
 * telefon imkoniyatlarini beradi: rasm tanlash/suratga olish, qo'ng'iroq, ulashish, "orqaga" tugmasi.
 *
 * Eslatma: yordamchi klasslar ataylab "static" — JDK 21 ichki klasslarga qo'shadigan
 * MethodParameters atributini build-tools 34 dagi d8 qayta ishlay olmaydi.
 */
public class MainActivity extends Activity {

    static final String PREFS = "bosim";
    static final String KEY_SERVER = "server";
    static final int REQ_FILE = 101;
    static final String SETUP_URL = "file:///android_asset/setup.html";
    static final String ERROR_URL = "file:///android_asset/error.html";

    /** To'lov sahifalari ilova ichida ochiladi (to'lovdan keyin ilovaga qaytish uchun). */
    static final String[] PAY_HOSTS = {"checkout.paycom.uz", "test.paycom.uz", "payme.uz", "my.click.uz", "click.uz"};

    WebView web;
    View statusBg;
    ValueCallback<Uri[]> fileCallback;
    Uri cameraUri;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.parseColor("#15452B"));

        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#F4F3EA"));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);

        // Android 15+ (targetSdk 35/36) ilovani majburan butun ekranga yoyadi —
        // status bar, navigatsiya paneli va klaviatura uchun joy qoldiramiz.
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.WHITE);
        statusBg = new View(this);
        statusBg.setBackgroundColor(Color.parseColor("#15452B"));
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        root.addView(statusBg, new FrameLayout.LayoutParams(-1, 0, Gravity.TOP));
        if (Build.VERSION.SDK_INT >= 30) {
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                android.graphics.Insets ime = insets.getInsets(WindowInsets.Type.ime());
                FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) web.getLayoutParams();
                lp.setMargins(bars.left, bars.top, bars.right, Math.max(bars.bottom, ime.bottom));
                web.setLayoutParams(lp);
                FrameLayout.LayoutParams sp = (FrameLayout.LayoutParams) statusBg.getLayoutParams();
                sp.height = bars.top;
                statusBg.setLayoutParams(sp);
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(root);
        WebView.setWebContentsDebuggingEnabled(!Config.RELEASE);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setSupportZoom(false);
        s.setMediaPlaybackRequiresUserGesture(false); // yuklanishdagi "baa" ovozi uchun
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);
        // Brauzerga o'xshamaydigan User-Agent: bepul ngrok'ning "ogohlantirish" sahifasi chiqmasligi uchun
        s.setUserAgentString("BosimBarakaApp/" + Config.VERSION + " (Android " + Build.VERSION.RELEASE + "; WebView)");

        web.addJavascriptInterface(new Bridge(this), "BosimNative");
        web.setWebViewClient(new Client(this));
        web.setWebChromeClient(new Chrome(this));

        if (state != null) web.restoreState(state);
        else openStart();

        // Android 13+ (targetSdk 36 da majburiy): tizimning "orqaga" ishorasi onBackPressed'ni chaqirmaydi —
        // o'z callback'imizni ro'yxatdan o'tkazamiz, aks holda "orqaga" ilovani yopib yuboradi.
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }
    }

    /** Avval sahifaning o'zi (ochiq oyna, ekran), keyin WebView tarixi, oxirida ilovadan chiqish. */
    void handleBack() {
        web.evaluateJavascript("(window.BosimApp && BosimApp.onBack) ? BosimApp.onBack() : false", value -> {
            if ("true".equals(value)) return;
            if (web.canGoBack()) web.goBack();
            else finish();
        });
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    // ---------------- server manzili ----------------

    SharedPreferences prefs() { return getSharedPreferences(PREFS, MODE_PRIVATE); }

    String savedServer() { return prefs().getString(KEY_SERVER, null); }

    /** Ilova ochiladigan server: release'da — doimiy domen, test'da — saqlangan yoki sozlash sahifasi. */
    String server() {
        if (Config.RELEASE) return Config.DEFAULT_SERVER;   // do'kon versiyasi doim o'z domeniga ulanadi
        return savedServer();
    }

    void openStart() {
        String srv = server();
        if (srv == null) web.loadUrl(SETUP_URL);
        else loadApp(srv);
    }

    /** ngrok ogohlantirish sahifasini chetlab o'tadigan sarlavha bilan ochadi. */
    void loadApp(String srv) {
        java.util.Map<String, String> h = new java.util.HashMap<>();
        h.put("ngrok-skip-browser-warning", "1");
        web.loadUrl(srv + "/app/", h);
    }

    static String normalize(String url) {
        if (url == null) return "";
        url = url.trim();
        if (url.isEmpty()) return "";
        if (!url.startsWith("http://") && !url.startsWith("https://")) url = "http://" + url;
        while (url.endsWith("/")) url = url.substring(0, url.length() - 1);
        if (url.endsWith("/app")) url = url.substring(0, url.length() - 4);
        return url;
    }

    boolean isOurs(Uri uri) {
        String srv = server();
        if (srv == null) return false;
        Uri s = Uri.parse(srv);
        String path = uri.getPath() == null ? "" : uri.getPath();
        return eq(s.getHost(), uri.getHost()) && s.getPort() == uri.getPort()
                && (path.startsWith("/app") || path.startsWith("/api") || path.startsWith("/assets") || path.startsWith("/uploads")
                    || path.startsWith("/pay") || path.startsWith("/oferta") || path.startsWith("/privacy")
                    || path.startsWith("/support") || path.startsWith("/delete-account"));
    }

    static boolean isPayHost(Uri uri) {
        String h = uri.getHost() == null ? "" : uri.getHost().toLowerCase();
        for (String p : PAY_HOSTS) if (h.equals(p) || h.endsWith("." + p)) return true;
        return false;
    }

    static boolean eq(String a, String b) { return a == null ? b == null : a.equalsIgnoreCase(b); }

    static String quote(String s) {
        return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", " ") + "\"";
    }

    void start(Intent i) {
        try { startActivity(i); } catch (ActivityNotFoundException ignored) { }
    }

    /** JavaScript'dan chaqiriladigan funksiyalar: window.BosimNative.* */
    static final class Bridge {
        private final MainActivity a;

        Bridge(MainActivity a) { this.a = a; }

        @JavascriptInterface public String getServer() {
            String s = a.server();
            return s != null ? s : Config.DEFAULT_SERVER;
        }

        @JavascriptInterface public boolean isRelease() { return Config.RELEASE; }

        /** Havolani tashqi ilovada ochish (masalan Telegram). */
        @JavascriptInterface public void openExternal(String url) {
            if (url == null) return;
            Uri u = Uri.parse(url);
            String sc = u.getScheme() == null ? "" : u.getScheme().toLowerCase();
            if (!sc.equals("https") && !sc.equals("http") && !sc.equals("tg")) return;
            a.runOnUiThread(() -> a.start(new Intent(Intent.ACTION_VIEW, u)));
        }

        @JavascriptInterface public String getVersion() { return Config.VERSION; }

        // Server sozlash faqat sinov versiyasida. Do'kon versiyasida o'chirilgan: ilova ichida ochilgan
        // begona sahifa (masalan to'lov sahifasi) ilovani boshqa serverga burib yubora olmasin.
        @JavascriptInterface public void setServer(String url) {
            if (Config.RELEASE) return;
            final String n = normalize(url);
            if (n.isEmpty()) return;
            a.prefs().edit().putString(KEY_SERVER, n).apply();
            a.runOnUiThread(() -> {
                a.web.clearHistory();
                a.loadApp(n);
            });
        }

        @JavascriptInterface public void openSetup() {
            if (Config.RELEASE) return;
            a.runOnUiThread(() -> a.web.loadUrl(SETUP_URL));
        }

        @JavascriptInterface public void retry() { a.runOnUiThread(() -> a.openStart()); }

        /** Server ishlayotganini fonda tekshiradi, natijani window.onServerTest(ok, xabar) ga qaytaradi. */
        @JavascriptInterface public void testServer(String url) {
            final String n = normalize(url);
            new Thread(() -> {
                boolean ok = false;
                String msg;
                try {
                    HttpURLConnection c = (HttpURLConnection) new URL(n + "/api/meta").openConnection();
                    c.setConnectTimeout(8000);
                    c.setReadTimeout(8000);
                    c.setRequestProperty("ngrok-skip-browser-warning", "1");
                    c.setRequestProperty("User-Agent", "BosimBarakaApp/" + Config.VERSION);
                    int code = c.getResponseCode();
                    StringBuilder sb = new StringBuilder();
                    if (code == 200) {
                        InputStream in = c.getInputStream();
                        byte[] buf = new byte[2048];
                        int r;
                        while ((r = in.read(buf)) > 0 && sb.length() < 8000) sb.append(new String(buf, 0, r, "UTF-8"));
                        in.close();
                    }
                    c.disconnect();
                    ok = code == 200 && sb.indexOf("\"regions\"") >= 0;
                    msg = ok ? "Server topildi" : ("Bu Bosim Baraka serveri emas (javob: " + code + ")");
                } catch (Exception e) {
                    msg = "Ulanib bo'lmadi: " + e.getClass().getSimpleName();
                }
                final String js = "window.onServerTest && window.onServerTest(" + ok + "," + quote(msg) + ")";
                a.runOnUiThread(() -> a.web.evaluateJavascript(js, null));
            }).start();
        }

        @JavascriptInterface public void share(String text, String url) {
            Intent i = new Intent(Intent.ACTION_SEND);
            i.setType("text/plain");
            i.putExtra(Intent.EXTRA_TEXT, text + "\n" + url);
            a.start(Intent.createChooser(i, "Ulashish"));
        }
    }

    // ---------------- navigatsiya ----------------

    static final class Client extends WebViewClient {
        private final MainActivity a;

        Client(MainActivity a) { this.a = a; }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            Uri uri = req.getUrl();
            String scheme = uri.getScheme() == null ? "" : uri.getScheme();
            if (scheme.equals("tel")) { a.start(new Intent(Intent.ACTION_DIAL, uri)); return true; }
            if (scheme.equals("mailto") || scheme.equals("sms") || scheme.equals("whatsapp") || scheme.equals("tg")) {
                a.start(new Intent(Intent.ACTION_VIEW, uri)); return true;
            }
            if (scheme.equals("intent")) {        // to'lov ilovalari (Payme, Click) havolalari
                // Android 11+ da resolveActivity boshqa ilovalarni "ko'rmaydi" (package visibility),
                // shuning uchun to'g'ridan-to'g'ri ochishga urinamiz, bo'lmasa zaxira havolaga o'tamiz.
                Intent i;
                try { i = Intent.parseUri(uri.toString(), Intent.URI_INTENT_SCHEME); } catch (Exception e) { return true; }
                i.addCategory(Intent.CATEGORY_BROWSABLE);
                i.setComponent(null);
                i.setSelector(null);
                try { a.startActivity(i); return true; } catch (Exception ignored) { }
                String fb = i.getStringExtra("browser_fallback_url");
                if (fb != null && (fb.startsWith("https://") || fb.startsWith("http://"))) view.loadUrl(fb);
                return true;
            }
            if (!scheme.equals("http") && !scheme.equals("https") && !scheme.equals("file")) {
                a.start(new Intent(Intent.ACTION_VIEW, uri)); return true;
            }
            if (scheme.equals("file")) return false;
            if (a.isOurs(uri) || isPayHost(uri)) return false;
            // sayt, admin panel va boshqa havolalar — tashqi brauzerda
            a.start(new Intent(Intent.ACTION_VIEW, uri));
            return true;
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError err) {
            if (req.isForMainFrame() && !req.getUrl().toString().startsWith("file:")) {
                String msg = err.getDescription() == null ? "" : err.getDescription().toString();
                view.loadUrl(ERROR_URL + "?msg=" + Uri.encode(msg) + "&srv=" + Uri.encode(String.valueOf(a.server()))
                        + (Config.RELEASE ? "&release=1" : ""));
            }
        }
    }

    // ---------------- rasm tanlash / suratga olish ----------------

    static final class Chrome extends WebChromeClient {
        private final MainActivity a;

        Chrome(MainActivity a) { this.a = a; }

        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
            if (a.fileCallback != null) a.fileCallback.onReceiveValue(null);
            a.fileCallback = callback;

            Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
            pick.addCategory(Intent.CATEGORY_OPENABLE);
            pick.setType("image/*");
            pick.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);

            List<Intent> extra = new ArrayList<>();
            a.cameraUri = null;
            if (Build.VERSION.SDK_INT >= 29) {
                try {
                    ContentValues v = new ContentValues();
                    v.put(MediaStore.Images.Media.DISPLAY_NAME, "bosim_" + System.currentTimeMillis() + ".jpg");
                    v.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
                    v.put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/BosimBaraka");
                    a.cameraUri = a.getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
                    if (a.cameraUri != null) {
                        Intent cam = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
                        cam.putExtra(MediaStore.EXTRA_OUTPUT, a.cameraUri);
                        cam.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
                        extra.add(cam);
                    }
                } catch (Exception ignored) { a.cameraUri = null; }
            }

            Intent chooser = Intent.createChooser(pick, "Rasm tanlang");
            if (!extra.isEmpty()) chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS, extra.toArray(new Intent[0]));
            try {
                a.startActivityForResult(chooser, REQ_FILE);
            } catch (ActivityNotFoundException e) {
                a.fileCallback.onReceiveValue(null);
                a.fileCallback = null;
                return true;   // callback allaqachon chaqirildi
            }
            return true;
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ_FILE || fileCallback == null) return;
        Uri[] result = null;
        if (resultCode == RESULT_OK) {
            if (data != null && data.getClipData() != null) {
                ClipData cd = data.getClipData();
                result = new Uri[cd.getItemCount()];
                for (int i = 0; i < cd.getItemCount(); i++) result[i] = cd.getItemAt(i).getUri();
            } else if (data != null && data.getData() != null) {
                result = new Uri[]{data.getData()};
            } else if (cameraUri != null) {
                result = new Uri[]{cameraUri};
                cameraUri = null;
            }
        }
        if (cameraUri != null) { // kamera ishlatilmadi — bo'sh yozuvni o'chiramiz
            try { getContentResolver().delete(cameraUri, null, null); } catch (Exception ignored) { }
            cameraUri = null;
        }
        fileCallback.onReceiveValue(result);
        fileCallback = null;
    }

    // ---------------- "orqaga" tugmasi ----------------

    @Override
    public void onBackPressed() {   // Android 12 va eskiroq
        handleBack();
    }
}
