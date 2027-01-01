# Keep WebView JavaScript interface methods if minification is enabled in the future
-keepclassmembers class com.banditsoft.movienight.MainActivity$MovieNightJsBridge {
    @android.webkit.JavascriptInterface <methods>;
}
