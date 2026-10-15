package com.indiavlog.tracker;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.net.URI;

public class MainActivity extends Activity {
    private static final int FILE_REQUEST = 41;
    private EditText address;
    private TextView status;
    private WebView web;
    private ValueCallback<Uri[]> fileCallback;
    private String currentOrigin = "";

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(15, 15, 15));
        address = new EditText(this);
        address.setSingleLine(true);
        address.setTextColor(Color.WHITE);
        address.setHintTextColor(Color.LTGRAY);
        address.setHint("Laptop address, for example 10.77.0.1");
        address.setText(getPreferences(0).getString("address", "192.168.1.34"));
        root.addView(address);
        LinearLayout buttons = new LinearLayout(this);
        Button home = new Button(this); home.setText("Home Wi-Fi");
        home.setOnClickListener(v -> { address.setText("192.168.1.34"); connect(); });
        buttons.addView(home, new LinearLayout.LayoutParams(0, -2, 1));
        Button away = new Button(this); away.setText("Away / VPN");
        away.setOnClickListener(v -> { address.setText("10.77.0.1"); connect(); });
        buttons.addView(away, new LinearLayout.LayoutParams(0, -2, 1));
        Button go = new Button(this); go.setText("Connect"); go.setOnClickListener(v -> connect());
        buttons.addView(go, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(buttons);
        status = new TextView(this); status.setTextColor(Color.WHITE);
        status.setPadding(12, 4, 12, 4);
        status.setText("Start the laptop app, then connect. Away from home, enable WireGuard first.");
        root.addView(status);
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowFileAccessFromFileURLs(false);
        web.getSettings().setAllowUniversalAccessFromFileURLs(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !request.getUrl().toString().startsWith(currentOrigin + "/");
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest request, android.webkit.WebResourceError error) {
                if (request.isForMainFrame()) status.setText("Cannot reach laptop. Check its app, Wi-Fi or WireGuard, and the address.");
            }
            @Override public void onPageFinished(WebView view, String url) {
                if (url.startsWith(currentOrigin + "/")) status.setText("Connected to laptop");
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = callback;
                try {
                    Intent intent = params.createIntent();
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    startActivityForResult(intent, FILE_REQUEST);
                    return true;
                } catch (Exception e) {
                    fileCallback = null;
                    return false;
                }
            }
        });
        root.addView(web, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
    }

    private void connect() {
        String host = address.getText().toString().trim();
        if (host.startsWith("http://")) host = host.substring(7);
        if (host.endsWith(":5001")) host = host.substring(0, host.length() - 5);
        if (!privateAddress(host)) {
            status.setText("Enter a private laptop or WireGuard IPv4 address.");
            return;
        }
        getPreferences(0).edit().putString("address", host).apply();
        currentOrigin = "http://" + host + ":5001";
        status.setText("Connecting...");
        web.loadUrl(currentOrigin + "/");
    }

    private boolean privateAddress(String host) {
        String[] parts = host.split("\\.");
        if (parts.length != 4) return false;
        int[] n = new int[4];
        try { for (int i = 0; i < 4; i++) { n[i] = Integer.parseInt(parts[i]); if (n[i] < 0 || n[i] > 255) return false; } }
        catch (NumberFormatException e) { return false; }
        return n[0] == 10 || (n[0] == 192 && n[1] == 168) || (n[0] == 172 && n[1] >= 16 && n[1] <= 31);
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != FILE_REQUEST || fileCallback == null) return;
        Uri[] files = null;
        if (result == RESULT_OK && data != null) {
            if (data.getClipData() != null) {
                int count = data.getClipData().getItemCount();
                files = new Uri[count];
                for (int i = 0; i < count; i++) files[i] = data.getClipData().getItemAt(i).getUri();
            } else if (data.getData() != null) files = new Uri[] { data.getData() };
        }
        fileCallback.onReceiveValue(files);
        fileCallback = null;
    }

    @Override public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }

    @Override protected void onDestroy() {
        if (fileCallback != null) fileCallback.onReceiveValue(null);
        web.destroy();
        super.onDestroy();
    }
}
