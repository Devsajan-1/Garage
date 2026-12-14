package com.jantagarage.app

import android.annotation.SuppressLint
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Message
import android.webkit.CookieManager
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast

class MainActivity : Activity() {
    private lateinit var webView: WebView
    private val popupWebViews = mutableSetOf<WebView>()

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.cacheMode = WebSettings.LOAD_DEFAULT
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.javaScriptCanOpenWindowsAutomatically = false
            settings.setSupportMultipleWindows(true)
            CookieManager.getInstance().setAcceptCookie(true)
            webChromeClient = object : WebChromeClient() {
                override fun onCreateWindow(
                    view: WebView,
                    isDialog: Boolean,
                    isUserGesture: Boolean,
                    resultMsg: Message,
                ): Boolean {
                    val transport = resultMsg.obj as? WebView.WebViewTransport ?: return false
                    val popup = WebView(this@MainActivity).apply {
                        webViewClient = object : WebViewClient() {
                            override fun shouldOverrideUrlLoading(
                                view: WebView,
                                request: WebResourceRequest,
                            ): Boolean = handlePopupNavigation(view, request.url)

                            @Suppress("DEPRECATION")
                            override fun shouldOverrideUrlLoading(view: WebView, url: String): Boolean =
                                handlePopupNavigation(view, Uri.parse(url))
                        }
                    }
                    popupWebViews.add(popup)
                    transport.webView = popup
                    resultMsg.sendToTarget()
                    return true
                }

                override fun onCloseWindow(window: WebView) {
                    destroyPopup(window)
                }
            }
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(
                    view: WebView,
                    request: WebResourceRequest,
                ): Boolean = handleNavigation(request.url)

                @Suppress("DEPRECATION")
                override fun shouldOverrideUrlLoading(view: WebView, url: String): Boolean =
                    handleNavigation(Uri.parse(url))

                override fun onReceivedError(
                    view: WebView,
                    request: WebResourceRequest,
                    error: WebResourceError,
                ) {
                    if (request.isForMainFrame) showConnectionError()
                }
            }
        }
        setContentView(webView)

        val restored = savedInstanceState?.let { webView.restoreState(it) } != null
        if (!restored) {
            webView.loadUrl(START_URL)
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        webView.saveState(outState)
        super.onSaveInstanceState(outState)
    }

    override fun onDestroy() {
        popupWebViews.toList().forEach(::destroyPopup)
        super.onDestroy()
    }

    @Deprecated("Deprecated in Android 13; retained for backward compatibility")
    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) {
            webView.goBack()
        } else {
            super.onBackPressed()
        }
    }

    private fun handleNavigation(uri: Uri): Boolean {
        if (uri.scheme == "https" && uri.host?.let(WHATSAPP_HOSTS::contains) == true) {
            openWhatsApp(uri)
            return true
        }

        if (uri.scheme == "tel") {
            launchExternal(Intent(Intent.ACTION_DIAL, uri))
            return true
        }

        if (uri.scheme == "https" || uri.scheme == "http") return false

        Toast.makeText(this, "This link cannot be opened in the app.", Toast.LENGTH_SHORT).show()
        return true
    }

    private fun handlePopupNavigation(popup: WebView, uri: Uri): Boolean {
        if (uri.toString() == "about:blank") return false

        if (uri.scheme == "https" || uri.scheme == "http") {
            webView.loadUrl(uri.toString())
        } else {
            handleNavigation(uri)
        }
        popup.post { destroyPopup(popup) }
        return true
    }

    private fun destroyPopup(popup: WebView) {
        if (popupWebViews.remove(popup)) {
            popup.stopLoading()
            popup.destroy()
        }
    }

    private fun openWhatsApp(uri: Uri) {
        for (packageName in WHATSAPP_PACKAGES) {
            val intent = Intent(Intent.ACTION_VIEW, uri).setPackage(packageName)
            if (intent.resolveActivity(packageManager) != null) {
                startActivity(intent)
                return
            }
        }
        Toast.makeText(this, "Install WhatsApp to send your booking.", Toast.LENGTH_LONG).show()
    }

    private fun launchExternal(intent: Intent) {
        try {
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "No app is available to open this link.", Toast.LENGTH_SHORT).show()
        }
    }

    private fun showConnectionError() {
        val errorPage = """
            <!doctype html>
            <html><meta name="viewport" content="width=device-width, initial-scale=1">
            <body style="font:16px sans-serif;padding:32px;color:#1b1f27">
              <h2>Janta Garage is temporarily unavailable</h2>
              <p>Check your internet connection and try again.</p>
              <a href="$START_URL">Retry</a>
            </body></html>
        """.trimIndent()
        webView.loadDataWithBaseURL(null, errorPage, "text/html", "UTF-8", null)
    }

    companion object {
        private const val START_URL = "https://garage-um9n.onrender.com/"
        private val WHATSAPP_HOSTS = setOf("wa.me", "api.whatsapp.com")
        private val WHATSAPP_PACKAGES = listOf("com.whatsapp", "com.whatsapp.w4b")
    }
}