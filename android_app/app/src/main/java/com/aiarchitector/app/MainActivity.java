package com.aiarchitector.app;

import android.Manifest;
import android.annotation.TargetApi;
import android.app.Activity;
import android.app.DownloadManager;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.SslErrorHandler;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.Locale;

/**
 * Native, dependency-free host for the AI Architector web application.
 *
 * The primary document is bundled in assets/www/index.html. JavaScript is enabled
 * because the bundled application is trusted application code. File-origin
 * universal access is enabled only to support a local HTTP API; cleartext traffic
 * is restricted by the network security configuration to loopback/emulator hosts
 * on Android 7 and newer.
 */
public class MainActivity extends Activity {
    private static final String INDEX_URL = "file:///android_asset/www/index.html";
    private static final String ASSET_PREFIX = "file:///android_asset/www/";
    private static final int REQUEST_FILE_CHOOSER = 4101;
    private static final int REQUEST_LEGACY_STORAGE = 4102;

    private WebView webView;
    private ProgressBar progressBar;
    private View errorView;
    private TextView errorMessage;
    private volatile boolean bundledDocumentReady;

    private ValueCallback<Uri[]> fileChooserCallback;
    private String pendingDownloadUrl;
    private String pendingDownloadUserAgent;
    private String pendingDownloadDisposition;
    private String pendingDownloadMimeType;
    private long pendingDownloadLength;

    @TargetApi(Build.VERSION_CODES.TIRAMISU)
    private android.window.OnBackInvokedCallback backInvokedCallback;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        webView = findViewById(R.id.web_view);
        progressBar = findViewById(R.id.loading_progress);
        errorView = findViewById(R.id.error_view);
        errorMessage = findViewById(R.id.error_message);
        Button retryButton = findViewById(R.id.retry_button);

        configureWebView();
        retryButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                reloadApplication();
            }
        });

        if (savedInstanceState != null) {
            restorePendingDownload(savedInstanceState);
            if (webView.restoreState(savedInstanceState) == null) {
                webView.loadUrl(INDEX_URL);
            }
        } else {
            webView.loadUrl(INDEX_URL);
        }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerModernBackCallback();
        }
    }

    private void configureWebView() {
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);

        // Required so the trusted file:// document can use fetch/XHR against a
        // local HTTP API. Remote cleartext HTTP is still blocked by the network
        // security configuration on Android 7+.
        settings.setAllowFileAccessFromFileURLs(true);
        settings.setAllowUniversalAccessFromFileURLs(true);

        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setLoadsImagesAutomatically(true);
        settings.setUseWideViewPort(true);
        settings.setLoadWithOverviewMode(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            settings.setSafeBrowsingEnabled(true);
        }

        CookieManager cookieManager = CookieManager.getInstance();
        cookieManager.setAcceptCookie(true);
        cookieManager.setAcceptThirdPartyCookies(webView, false);

        // The bundled application is trusted local content. This small bridge
        // lets it export generated source files without relying on blob URLs,
        // which Android DownloadManager cannot open.
        webView.addJavascriptInterface(new TextDownloadBridge(), "AIArchitectorAndroid");

        webView.setBackgroundColor(0xFFF7F9FC);
        webView.setWebViewClient(new AppWebViewClient());
        webView.setWebChromeClient(new AppWebChromeClient());
        webView.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition,
                                        String mimeType, long contentLength) {
                beginDownload(url, userAgent, contentDisposition, mimeType, contentLength);
            }
        });
    }

    private final class AppWebChromeClient extends WebChromeClient {
        @Override
        public void onProgressChanged(WebView view, int newProgress) {
            progressBar.setProgress(newProgress);
            progressBar.setVisibility(newProgress >= 100 ? View.GONE : View.VISIBLE);
        }

        @Override
        public boolean onShowFileChooser(WebView webView,
                                         ValueCallback<Uri[]> filePathCallback,
                                         FileChooserParams fileChooserParams) {
            if (fileChooserCallback != null) {
                fileChooserCallback.onReceiveValue(null);
            }
            fileChooserCallback = filePathCallback;

            Intent chooser = new Intent(Intent.ACTION_GET_CONTENT);
            chooser.addCategory(Intent.CATEGORY_OPENABLE);
            chooser.setType("*/*");
            chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            try {
                startActivityForResult(chooser, REQUEST_FILE_CHOOSER);
                return true;
            } catch (RuntimeException exception) {
                fileChooserCallback = null;
                showToast(getString(R.string.file_chooser_error));
                return false;
            }
        }

        @Override
        public void onPermissionRequest(PermissionRequest request) {
            // The wrapper does not request camera, microphone or geolocation
            // permissions. Deny by default instead of exposing device sensors.
            request.deny();
        }
    }

    private final class AppWebViewClient extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            return handleUrl(request.getUrl(), request.isForMainFrame());
        }

        @SuppressWarnings("deprecation")
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, String url) {
            return handleUrl(Uri.parse(url), true);
        }

        @Override
        public void onPageStarted(WebView view, String url, Bitmap favicon) {
            super.onPageStarted(view, url, favicon);
            bundledDocumentReady = false;
            hideError();
            progressBar.setProgress(5);
            progressBar.setVisibility(View.VISIBLE);
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            super.onPageFinished(view, url);
            bundledDocumentReady = url != null && url.startsWith(INDEX_URL);
            progressBar.setProgress(100);
            progressBar.setVisibility(View.GONE);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            super.onReceivedError(view, request, error);
            if (request.isForMainFrame()) {
                showLoadError();
            }
        }

        @SuppressWarnings("deprecation")
        @Override
        public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
            super.onReceivedError(view, errorCode, description, failingUrl);
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M) {
                showLoadError();
            }
        }

        @Override
        public void onReceivedSslError(WebView view, SslErrorHandler handler,
                                       android.net.http.SslError error) {
            handler.cancel();
            showLoadError();
        }
    }

    private boolean handleUrl(Uri uri, boolean mainFrame) {
        if (uri == null) {
            return true;
        }

        String scheme = uri.getScheme();
        if ("file".equalsIgnoreCase(scheme)) {
            String url = uri.toString();
            return !url.startsWith(ASSET_PREFIX);
        }

        if (("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme))
                && isLocalHttpHost(uri.getHost())) {
            // Loopback and emulator-host API documents stay in the WebView.
            return false;
        }

        if (!mainFrame) {
            // Do not let an external iframe unexpectedly replace the app UI.
            return true;
        }

        if (isExternalScheme(scheme)) {
            launchExternalIntent(uri);
        } else {
            showToast(getString(R.string.unsupported_link));
        }
        return true;
    }

    private static boolean isExternalScheme(String scheme) {
        if (scheme == null) {
            return false;
        }
        return "http".equalsIgnoreCase(scheme)
                || "https".equalsIgnoreCase(scheme)
                || "mailto".equalsIgnoreCase(scheme)
                || "tel".equalsIgnoreCase(scheme)
                || "geo".equalsIgnoreCase(scheme)
                || "market".equalsIgnoreCase(scheme);
    }

    private static boolean isLocalHttpHost(String host) {
        if (host == null) {
            return false;
        }
        String normalized = host.toLowerCase(Locale.US);
        return "localhost".equals(normalized)
                || "127.0.0.1".equals(normalized)
                || "::1".equals(normalized)
                || "[::1]".equals(normalized)
                || "10.0.2.2".equals(normalized);
    }

    private void launchExternalIntent(Uri uri) {
        Intent intent = new Intent(Intent.ACTION_VIEW, uri);
        try {
            startActivity(intent);
        } catch (RuntimeException exception) {
            showToast(getString(R.string.external_link_error));
        }
    }

    private void beginDownload(String url, String userAgent, String contentDisposition,
                               String mimeType, long contentLength) {
        pendingDownloadUrl = url;
        pendingDownloadUserAgent = userAgent;
        pendingDownloadDisposition = contentDisposition;
        pendingDownloadMimeType = mimeType;
        pendingDownloadLength = contentLength;

        if (Build.VERSION.SDK_INT <= Build.VERSION_CODES.P
                && !hasLegacyStoragePermission()) {
            requestPermissions(new String[]{Manifest.permission.WRITE_EXTERNAL_STORAGE},
                    REQUEST_LEGACY_STORAGE);
            return;
        }
        startPendingDownload();
    }

    private boolean hasLegacyStoragePermission() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.M) {
            return true;
        }
        return checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE)
                == PackageManager.PERMISSION_GRANTED;
    }

    private void startPendingDownload() {
        String url = pendingDownloadUrl;
        if (url == null || url.length() == 0) {
            return;
        }

        if (url.regionMatches(true, 0, "blob:", 0, 5)
                || url.regionMatches(true, 0, "data:", 0, 5)) {
            showToast(getString(R.string.download_blob_unsupported));
            clearPendingDownload();
            return;
        }

        Uri uri;
        try {
            uri = Uri.parse(url);
        } catch (RuntimeException exception) {
            showToast(getString(R.string.download_failed));
            clearPendingDownload();
            return;
        }

        String scheme = uri.getScheme();
        if (!("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme))
                || uri.getHost() == null || uri.getUserInfo() != null) {
            showToast(getString(R.string.download_invalid_url));
            clearPendingDownload();
            return;
        }

        String fileName = safeDownloadName(
                URLUtil.guessFileName(url, pendingDownloadDisposition, pendingDownloadMimeType));
        fileName = uniqueDownloadName(fileName);

        try {
            DownloadManager.Request request = new DownloadManager.Request(uri);
            request.setTitle(fileName);
            request.setDescription(getString(R.string.download_description));
            if (pendingDownloadMimeType != null && pendingDownloadMimeType.length() > 0) {
                request.setMimeType(pendingDownloadMimeType);
            }
            request.setNotificationVisibility(
                    DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            request.setAllowedOverMetered(true);
            request.setAllowedOverRoaming(false);
            request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName);

            String safeUserAgent = sanitizeHeader(pendingDownloadUserAgent);
            if (safeUserAgent.length() > 0) {
                request.addRequestHeader("User-Agent", safeUserAgent);
            }
            String cookies = CookieManager.getInstance().getCookie(url);
            String safeCookies = sanitizeHeader(cookies);
            if (safeCookies.length() > 0) {
                request.addRequestHeader("Cookie", safeCookies);
            }

            DownloadManager manager = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
            if (manager == null) {
                throw new IllegalStateException("DownloadManager is unavailable");
            }
            manager.enqueue(request);
            showToast(getString(R.string.download_started));
        } catch (RuntimeException exception) {
            showToast(getString(R.string.download_failed));
        } finally {
            clearPendingDownload();
        }
    }

    private static String safeDownloadName(String candidate) {
        String name = candidate == null ? "" : candidate.trim();
        name = name.replaceAll("[\\\\/:*?\"<>|\\p{Cntrl}]", "_");
        while (name.startsWith(".")) {
            name = name.substring(1);
        }
        if (name.length() == 0) {
            name = "download";
        }
        if (name.length() > 120) {
            name = name.substring(name.length() - 120);
        }
        return name;
    }

    private static String uniqueDownloadName(String fileName) {
        try {
            File downloads = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
            File destination = new File(downloads, fileName);
            if (!destination.exists()) {
                return fileName;
            }

            int dot = fileName.lastIndexOf('.');
            String base = dot > 0 ? fileName.substring(0, dot) : fileName;
            String extension = dot > 0 ? fileName.substring(dot) : "";
            return base + "_" + System.currentTimeMillis() + extension;
        } catch (RuntimeException exception) {
            return fileName;
        }
    }

    private static String sanitizeHeader(String value) {
        if (value == null) {
            return "";
        }
        return value.replace("\r", "").replace("\n", "").trim();
    }

    private void clearPendingDownload() {
        pendingDownloadUrl = null;
        pendingDownloadUserAgent = null;
        pendingDownloadDisposition = null;
        pendingDownloadMimeType = null;
        pendingDownloadLength = 0L;
    }

    private void restorePendingDownload(Bundle state) {
        pendingDownloadUrl = state.getString("pending.download.url");
        pendingDownloadUserAgent = state.getString("pending.download.userAgent");
        pendingDownloadDisposition = state.getString("pending.download.disposition");
        pendingDownloadMimeType = state.getString("pending.download.mimeType");
        pendingDownloadLength = state.getLong("pending.download.length", 0L);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != REQUEST_LEGACY_STORAGE) {
            return;
        }
        if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            startPendingDownload();
        } else {
            showToast(getString(R.string.download_permission_denied));
            clearPendingDownload();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQUEST_FILE_CHOOSER || fileChooserCallback == null) {
            return;
        }
        Uri[] result = null;
        if (resultCode == RESULT_OK && data != null) {
            result = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
        }
        fileChooserCallback.onReceiveValue(result);
        fileChooserCallback = null;
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        if (webView != null) {
            webView.saveState(outState);
        }
        outState.putString("pending.download.url", pendingDownloadUrl);
        outState.putString("pending.download.userAgent", pendingDownloadUserAgent);
        outState.putString("pending.download.disposition", pendingDownloadDisposition);
        outState.putString("pending.download.mimeType", pendingDownloadMimeType);
        outState.putLong("pending.download.length", pendingDownloadLength);
        super.onSaveInstanceState(outState);
    }

    @Override
    public void onConfigurationChanged(android.content.res.Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        if (webView != null) {
            webView.requestLayout();
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) {
            webView.onResume();
            webView.resumeTimers();
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
            webView.pauseTimers();
        }
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        bundledDocumentReady = false;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && backInvokedCallback != null) {
            getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback(backInvokedCallback);
            backInvokedCallback = null;
        }
        if (fileChooserCallback != null) {
            fileChooserCallback.onReceiveValue(null);
            fileChooserCallback = null;
        }
        if (webView != null) {
            webView.setDownloadListener(null);
            webView.setWebChromeClient(null);
            webView.setWebViewClient(new WebViewClient());
            webView.stopLoading();
            webView.clearHistory();
            webView.removeAllViews();
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (!navigateBack()) {
            super.onBackPressed();
        }
    }

    private boolean navigateBack() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
            return true;
        }
        return false;
    }

    @TargetApi(Build.VERSION_CODES.TIRAMISU)
    private void registerModernBackCallback() {
        backInvokedCallback = new android.window.OnBackInvokedCallback() {
            @Override
            public void onBackInvoked() {
                if (!navigateBack()) {
                    finish();
                }
            }
        };
        getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT,
                backInvokedCallback);
    }

    private void reloadApplication() {
        hideError();
        progressBar.setVisibility(View.VISIBLE);
        if (webView != null) {
            webView.loadUrl(INDEX_URL);
        }
    }

    private void showLoadError() {
        progressBar.setVisibility(View.GONE);
        errorMessage.setText(R.string.load_error);
        errorView.setVisibility(View.VISIBLE);
        if (webView != null) {
            webView.setVisibility(View.INVISIBLE);
        }
    }

    private void hideError() {
        errorView.setVisibility(View.GONE);
        if (webView != null) {
            webView.setVisibility(View.VISIBLE);
        }
    }

    /**
     * Trusted bridge used only by the bundled AI Architector document.
     * Generated source is saved as a UTF-8 text file in Android Downloads.
     */
    private final class TextDownloadBridge {
        private static final int MAX_TEXT_BYTES = 5 * 1024 * 1024;

        @JavascriptInterface
        public String saveTextFile(String requestedName, String content) {
            if (!bundledDocumentReady) {
                return "ERROR:The bundled application is not active";
            }
            if (content == null) {
                return "ERROR:Missing content";
            }
            byte[] bytes;
            try {
                bytes = content.getBytes("UTF-8");
            } catch (java.io.UnsupportedEncodingException exception) {
                return "ERROR:UTF-8 is unavailable";
            }
            if (bytes.length > MAX_TEXT_BYTES) {
                return "ERROR:Generated file is too large";
            }

            String fileName = safeDownloadName(requestedName);
            if (fileName.length() == 0) {
                fileName = "generated-code.txt";
            }

            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    return Api29Downloads.save(MainActivity.this, fileName, bytes);
                }

                File directory = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                if (directory == null) {
                    directory = new File(getFilesDir(), "downloads");
                }
                if (!directory.exists() && !directory.mkdirs()) {
                    return "ERROR:Could not create the download folder";
                }
                File target = new File(directory, uniqueFileName(directory, fileName));
                FileOutputStream output = new FileOutputStream(target);
                try {
                    output.write(bytes);
                    output.flush();
                } finally {
                    output.close();
                }
                return target.getAbsolutePath();
            } catch (Exception exception) {
                return "ERROR:" + String.valueOf(exception.getMessage());
            }
        }
    }

    /** API 29+ implementation isolated so Android 5-9 never verifies against
     * MediaStore.Downloads while loading the main activity. */
    @TargetApi(Build.VERSION_CODES.Q)
    private static final class Api29Downloads {
        private Api29Downloads() {
        }

        static String save(MainActivity activity, String fileName, byte[] bytes) throws Exception {
            ContentValues values = new ContentValues();
            values.put(MediaStore.Downloads.DISPLAY_NAME, fileName);
            values.put(MediaStore.Downloads.MIME_TYPE, "text/plain; charset=utf-8");
            values.put(MediaStore.Downloads.RELATIVE_PATH,
                    Environment.DIRECTORY_DOWNLOADS + "/AI Architector");
            values.put(MediaStore.Downloads.IS_PENDING, 1);

            Uri uri = activity.getContentResolver().insert(
                    MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
            if (uri == null) {
                return "ERROR:Could not create the download";
            }

            try {
                OutputStream output = activity.getContentResolver().openOutputStream(uri);
                if (output == null) {
                    activity.getContentResolver().delete(uri, null, null);
                    return "ERROR:Could not open the download";
                }
                try {
                    output.write(bytes);
                    output.flush();
                } finally {
                    output.close();
                }
            } catch (Exception exception) {
                activity.getContentResolver().delete(uri, null, null);
                throw exception;
            }

            ContentValues ready = new ContentValues();
            ready.put(MediaStore.Downloads.IS_PENDING, 0);
            activity.getContentResolver().update(uri, ready, null, null);
            return uri.toString();
        }
    }

    private static String uniqueFileName(File directory, String fileName) {
        File candidate = new File(directory, fileName);
        if (!candidate.exists()) {
            return fileName;
        }
        int dot = fileName.lastIndexOf('.');
        String base = dot > 0 ? fileName.substring(0, dot) : fileName;
        String extension = dot > 0 ? fileName.substring(dot) : "";
        return base + "_" + System.currentTimeMillis() + extension;
    }

    private void showToast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show();
    }
}
