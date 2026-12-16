package com.aiarchitector.app;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.pm.ActivityInfo;
import android.graphics.Bitmap;
import android.net.http.SslError;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.KeyEvent;
import android.view.View;
import android.webkit.ConsoleMessage;
import android.webkit.SslErrorHandler;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

public class MainActivity extends Activity {

    private static final String TAG = "AIArchitector";
    private static final String INDEX_URL = "file:///android_asset/www/index.html";

    private WebView webView;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);

        webView = findViewById(R.id.web_view);
        WebSettings settings = webView.getSettings();

        // === КРИТИЧНО ВАЖЛИВО ===
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(true);
        settings.setAllowUniversalAccessFromFileURLs(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setCacheMode(WebSettings.LOAD_DEFAULT);
        settings.setMediaPlaybackRequiresUserGesture(false);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            settings.setForceDark(WebSettings.FORCE_DARK_OFF);
        }

        webView.setBackgroundColor(0xFFF7F9FC);
        webView.setWebViewClient(new AppWebViewClient());
        webView.setWebChromeClient(new AppWebChromeClient());

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
        } else {
            webView.loadUrl(INDEX_URL);
        }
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
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) {
            webView.saveState(outState);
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
        super.onPause();
        if (webView != null) {
            webView.onPause();
            webView.pauseTimers();
        }
    }

    @Override
    protected void onDestroy() {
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

    // === WebViewClient ===
    private class AppWebViewClient extends WebViewClient {
        @Override
        public void onPageStarted(WebView view, String url, Bitmap favicon) {
            Log.d(TAG, "onPageStarted: " + url);
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            Log.d(TAG, "onPageFinished: " + url);
            // Ін'єкція для логування JS помилок
            view.evaluateJavascript(
                "(function() {" +
                "  window.onerror = function(msg, url, line, col, error) {" +
                "    AndroidLog.logError(msg + ' at ' + url + ':' + line + ':' + col);" +
                "    return true;" +
                "  };" +
                "  console.error = function() {" +
                "    var args = Array.from(arguments).map(String).join(' ');" +
                "    AndroidLog.logError('[console.error] ' + args);" +
                "  };" +
                "  console.log = function() {" +
                "    var args = Array.from(arguments).map(String).join(' ');" +
                "    AndroidLog.logInfo('[console.log] ' + args);" +
                "  };" +
                "})();", null);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            Log.e(TAG, "onReceivedError: " + error.getDescription());
            runOnUiThread(() -> Toast.makeText(MainActivity.this,
                "Помилка завантаження: " + error.getDescription(), Toast.LENGTH_LONG).show());
        }

        @Override
        public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
            Log.w(TAG, "SSL Error: " + error.getPrimaryError());
            handler.proceed(); // для локальних файлів
        }
    }

    // === WebChromeClient ===
    private class AppWebChromeClient extends WebChromeClient {
        @Override
        public boolean onConsoleMessage(ConsoleMessage cm) {
            String msg = cm.message() + " -- " + cm.sourceId() + ":" + cm.lineNumber();
            switch (cm.messageLevel()) {
                case ERROR: Log.e(TAG, "JS Error: " + msg); break;
                case WARNING: Log.w(TAG, "JS Warn: " + msg); break;
                default: Log.d(TAG, "JS Log: " + msg); break;
            }
            return true;
        }

        @Override
        public void onProgressChanged(WebView view, int newProgress) {
            // можна показати прогрес
        }
    }
}
