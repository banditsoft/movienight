package com.banditsoft.movienight

import android.annotation.SuppressLint
import android.content.ContentValues
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.util.Base64
import android.view.View
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import com.banditsoft.movienight.databinding.ActivityMainBinding
import java.io.File
import java.io.FileOutputStream

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var prefs: AppPrefs

    private var loadedServerUrl: String? = null
    private var filePathCallback: ValueCallback<Array<Uri>>? = null

    private val fileChooserLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val callback = filePathCallback
        filePathCallback = null
        if (callback == null) return@registerForActivityResult

        val uris = WebChromeClient.FileChooserParams.parseResult(result.resultCode, result.data)
        callback.onReceiveValue(uris)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        prefs = AppPrefs(this)

        ViewCompat.setOnApplyWindowInsetsListener(binding.rootContainer) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())
            view.updatePadding(left = bars.left, top = bars.top, right = bars.right, bottom = bars.bottom)
            insets
        }

        configureWebView()
        setupBackNavigation()

        binding.retryButton.setOnClickListener {
            hideErrorOverlay()
            val target = loadedServerUrl ?: prefs.serverUrl
            if (target != null) {
                binding.webView.reload()
            } else {
                openServerSetup()
            }
        }
        binding.changeServerButton.setOnClickListener { openServerSetup() }

        handleIntent(intent, isInitial = true)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent, isInitial = false)
    }

    override fun onResume() {
        super.onResume()
        val currentServer = prefs.serverUrl
        if (currentServer == null) {
            openServerSetup()
        } else if (loadedServerUrl != null && loadedServerUrl != currentServer) {
            loadServerUrl(currentServer, null)
        }
    }

    override fun onPause() {
        super.onPause()
        CookieManager.getInstance().flush()
    }

    override fun onDestroy() {
        binding.webView.removeJavascriptInterface(JS_BRIDGE_NAME)
        binding.webView.destroy()
        super.onDestroy()
    }

    private fun handleIntent(intent: Intent?, isInitial: Boolean) {
        if (intent?.action == ACTION_OPEN_SETTINGS) {
            openServerSetup()
            return
        }

        val serverUrl = prefs.serverUrl
        if (serverUrl.isNullOrBlank()) {
            openServerSetup()
            return
        }

        val targetPath = intent?.getStringExtra(EXTRA_TARGET_PATH)
        val forceReload = intent?.getBooleanExtra(EXTRA_RELOAD_SERVER, false) == true

        if (isInitial || forceReload || loadedServerUrl != serverUrl || !targetPath.isNullOrBlank()) {
            loadServerUrl(serverUrl, targetPath)
        }
    }

    private fun loadServerUrl(serverUrl: String, relativePath: String?) {
        loadedServerUrl = serverUrl
        hideErrorOverlay()

        val cleanPath = relativePath?.trim().orEmpty()
        val fullUrl = when {
            cleanPath.isEmpty() || cleanPath == "/" -> serverUrl
            cleanPath.startsWith("http://", ignoreCase = true) ||
                cleanPath.startsWith("https://", ignoreCase = true) -> {
                if (AppPrefs.isSameOrigin(cleanPath, serverUrl)) cleanPath else serverUrl
            }
            cleanPath.startsWith("/") -> "$serverUrl$cleanPath"
            else -> "$serverUrl/$cleanPath"
        }

        binding.webView.loadUrl(fullUrl)
    }

    private fun openServerSetup() {
        startActivity(Intent(this, ServerSetupActivity::class.java))
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun configureWebView() {
        val webView = binding.webView
        val settings = webView.settings
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.databaseEnabled = true
        settings.mediaPlaybackRequiresUserGesture = false
        settings.mixedContentMode = WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE
        settings.useWideViewPort = true
        settings.loadWithOverviewMode = true
        settings.userAgentString = "${settings.userAgentString} MovieNightAndroid/${BuildConfig.VERSION_NAME}"

        val cookieManager = CookieManager.getInstance()
        cookieManager.setAcceptCookie(true)
        cookieManager.setAcceptThirdPartyCookies(webView, true)

        webView.addJavascriptInterface(MovieNightJsBridge(), JS_BRIDGE_NAME)

        webView.webChromeClient = object : WebChromeClient() {
            override fun onProgressChanged(view: WebView?, newProgress: Int) {
                if (newProgress in 1..99) {
                    binding.loadingBar.visibility = View.VISIBLE
                    binding.loadingBar.progress = newProgress
                } else {
                    binding.loadingBar.visibility = View.GONE
                }
            }

            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                this@MainActivity.filePathCallback?.onReceiveValue(null)
                this@MainActivity.filePathCallback = filePathCallback

                return try {
                    val intent = fileChooserParams?.createIntent() ?: Intent(Intent.ACTION_GET_CONTENT).apply {
                        addCategory(Intent.CATEGORY_OPENABLE)
                        type = "*/*"
                    }
                    fileChooserLauncher.launch(intent)
                    true
                } catch (_: Exception) {
                    this@MainActivity.filePathCallback = null
                    Toast.makeText(this@MainActivity, "Unable to open file picker", Toast.LENGTH_SHORT).show()
                    false
                }
            }
        }

        webView.webViewClient = object : WebViewClient() {
            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                super.onPageStarted(view, url, favicon)
                binding.loadingBar.visibility = View.VISIBLE
            }

            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                binding.loadingBar.visibility = View.GONE
                if (AppPrefs.isSameOrigin(url, prefs.serverUrl)) {
                    injectBridgeHooks(view)
                }
            }

            override fun shouldOverrideUrlLoading(view: WebView?, request: WebResourceRequest?): Boolean {
                val targetUri = request?.url ?: return false
                val targetStr = targetUri.toString()
                val scheme = targetUri.scheme?.lowercase()

                if (scheme == "http" || scheme == "https") {
                    if (AppPrefs.isSameOrigin(targetStr, prefs.serverUrl)) {
                        return false
                    }
                }

                // Open external links (TMDB, mailto:, etc.) in system browser / handler
                return try {
                    startActivity(Intent(Intent.ACTION_VIEW, targetUri))
                    true
                } catch (_: Exception) {
                    false
                }
            }

            override fun onReceivedError(
                view: WebView?,
                request: WebResourceRequest?,
                error: WebResourceError?
            ) {
                if (request?.isForMainFrame == true) {
                    val desc = error?.description?.toString()?.takeIf { it.isNotBlank() }
                        ?: "Could not reach ${prefs.serverUrl ?: "server"}"
                    showErrorOverlay(desc)
                }
            }
        }
    }

    private fun setupBackNavigation() {
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (binding.webView.canGoBack()) {
                    binding.webView.goBack()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })
    }

    private fun injectBridgeHooks(webView: WebView?) {
        if (webView == null) return
        // Sync auth token from localStorage and intercept blob: downloads (JSON backups)
        val js = """
            (function() {
              try {
                if (window.MovieNightAndroid) {
                  var currentToken = window.localStorage.getItem('movienight_token');
                  window.MovieNightAndroid.onTokenChanged(currentToken || '');
                }
                if (window.__mnAndroidHooked) return;
                window.__mnAndroidHooked = true;

                var origSetItem = Storage.prototype.setItem;
                Storage.prototype.setItem = function(key, value) {
                  origSetItem.apply(this, arguments);
                  if (key === 'movienight_token' && window.MovieNightAndroid) {
                    window.MovieNightAndroid.onTokenChanged(value || '');
                  }
                };

                var origRemoveItem = Storage.prototype.removeItem;
                Storage.prototype.removeItem = function(key) {
                  origRemoveItem.apply(this, arguments);
                  if (key === 'movienight_token' && window.MovieNightAndroid) {
                    window.MovieNightAndroid.onTokenChanged('');
                  }
                };

                var origClear = Storage.prototype.clear;
                Storage.prototype.clear = function() {
                  origClear.apply(this, arguments);
                  if (window.MovieNightAndroid) {
                    window.MovieNightAndroid.onTokenChanged('');
                  }
                };

                var blobMap = Object.create(null);
                var origCreateObjUrl = URL.createObjectURL.bind(URL);
                URL.createObjectURL = function(obj) {
                  var url = origCreateObjUrl(obj);
                  if (obj instanceof Blob) {
                    blobMap[url] = obj;
                  }
                  return url;
                };

                var origRevokeObjUrl = URL.revokeObjectURL.bind(URL);
                URL.revokeObjectURL = function(url) {
                  setTimeout(function() {
                    delete blobMap[url];
                    origRevokeObjUrl(url);
                  }, 5000);
                };

                var origClick = HTMLAnchorElement.prototype.click;
                HTMLAnchorElement.prototype.click = function() {
                  if (this.href && this.href.indexOf('blob:') === 0 && this.download && window.MovieNightAndroid) {
                    var blob = blobMap[this.href];
                    if (blob) {
                      var filename = this.download || 'download.json';
                      var mime = blob.type || 'application/octet-stream';
                      var reader = new FileReader();
                      reader.onloadend = function() {
                        var res = typeof reader.result === 'string' ? reader.result : '';
                        var comma = res.indexOf(',');
                        var b64 = comma >= 0 ? res.slice(comma + 1) : res;
                        window.MovieNightAndroid.saveDownloadedFile(filename, mime, b64);
                      };
                      reader.readAsDataURL(blob);
                      return;
                    }
                  }
                  return origClick.apply(this, arguments);
                };
              } catch (e) {}
            })();
        """.trimIndent()
        webView.evaluateJavascript(js, null)
    }

    private fun showErrorOverlay(detail: String) {
        binding.errorDetailText.text = detail
        binding.errorOverlay.visibility = View.VISIBLE
    }

    private fun hideErrorOverlay() {
        binding.errorOverlay.visibility = View.GONE
    }

    inner class MovieNightJsBridge {
        @JavascriptInterface
        fun onTokenChanged(token: String?) {
            runOnUiThread {
                if (!AppPrefs.isSameOrigin(binding.webView.url, prefs.serverUrl)) return@runOnUiThread
                val clean = token?.trim()?.takeIf { it.isNotEmpty() }
                if (clean != prefs.authToken) {
                    prefs.authToken = clean
                    NotificationScheduler.syncSchedule(this@MainActivity)
                }
            }
        }

        @JavascriptInterface
        fun openAppSettings() {
            runOnUiThread {
                if (!AppPrefs.isSameOrigin(binding.webView.url, prefs.serverUrl)) return@runOnUiThread
                openServerSetup()
            }
        }

        @JavascriptInterface
        fun isNotificationsEnabled(): Boolean {
            return prefs.notificationsEnabled
        }

        @JavascriptInterface
        fun getServerUrl(): String {
            return prefs.serverUrl.orEmpty()
        }

        @JavascriptInterface
        fun saveDownloadedFile(filename: String, mimeType: String, base64Data: String) {
            runOnUiThread {
                if (!AppPrefs.isSameOrigin(binding.webView.url, prefs.serverUrl)) return@runOnUiThread
                try {
                    val safeName = filename.replace(Regex("[^a-zA-Z0-9._-]"), "_")
                        .ifBlank { "movienight-export.json" }
                    val bytes = Base64.decode(base64Data, Base64.DEFAULT)

                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                        val values = ContentValues().apply {
                            put(MediaStore.Downloads.DISPLAY_NAME, safeName)
                            put(MediaStore.Downloads.MIME_TYPE, mimeType.ifBlank { "application/json" })
                            put(MediaStore.Downloads.IS_PENDING, 1)
                        }
                        val uri = contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                            ?: throw IllegalStateException("Could not create download entry")
                        contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
                        values.clear()
                        values.put(MediaStore.Downloads.IS_PENDING, 0)
                        contentResolver.update(uri, values, null, null)
                    } else {
                        val dir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: filesDir
                        if (!dir.exists()) dir.mkdirs()
                        val outFile = File(dir, safeName)
                        FileOutputStream(outFile).use { it.write(bytes) }
                    }

                    Toast.makeText(
                        this@MainActivity,
                        "Saved $safeName to Downloads",
                        Toast.LENGTH_LONG
                    ).show()
                } catch (e: Exception) {
                    Toast.makeText(
                        this@MainActivity,
                        "Download failed: ${e.localizedMessage ?: "unknown error"}",
                        Toast.LENGTH_LONG
                    ).show()
                }
            }
        }
    }

    companion object {
        const val JS_BRIDGE_NAME = "MovieNightAndroid"
        const val ACTION_OPEN_SETTINGS = "com.banditsoft.movienight.ACTION_OPEN_SETTINGS"
        const val EXTRA_TARGET_PATH = "extra_target_path"
        const val EXTRA_RELOAD_SERVER = "extra_reload_server"
    }
}
