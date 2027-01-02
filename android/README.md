# Movie Night Android App

Thin Kotlin `WebView` wrapper around any self-hosted **Movie Night** server, with `WorkManager` background notification polling.

- **Package ID:** `com.banditsoft.movienight`
- **Minimum Android:** Android 8.0 (API 26)
- **Target Android:** Android 15 (API 35)

## Features

- **Any self-hosted server:** Enter your `https://` domain or LAN `http://` address; verified against `/api/health`. Supports user-installed homelab CA certificates.
- **Full PWA UI inside WebView:** Automatic version parity with your server, hardware back button support, external links opened in the system browser, `<input type="file">` uploads (backup/movie import, group logo upload), and `blob:` downloads saved to Android **Downloads** (JSON backup/movie export).
- **Android Background Notifications (`WorkManager`):**
  - Automatically syncs your signed-in JWT token from WebView `localStorage`.
  - Polls `GET /api/notifications?unread_only=true` every ~15 minutes while connected to a network.
  - Records a baseline high-water mark on first run so existing unread notifications don't flood your device.
  - Tapping a notification opens Movie Night directly to that item's link.
- **Easy access to App Settings:**
  - Inside Movie Night **Settings → Notifications**, tap **Open Android App Settings**.
  - Or long-press the **Movie Night** launcher icon → **Server & Notifications**.
  - Or tap **Change Server** on the offline error screen.

## Building an APK with GitHub Actions

The workflow at `.github/workflows/android-apk.yml` builds an installable APK automatically on:
- Pushes to `main` or `beta` touching `android/**`
- Any `v*` tag push (also attaches the APK to the GitHub Release)
- Manual runs via **GitHub Actions → Build Android APK → Run workflow**

### Immediate Sideloading (Zero Secrets Needed)
If you haven't configured release signing secrets yet, the workflow builds a debug-signed APK (`movienight-v...-debug.apk`) and uploads it as a downloadable workflow artifact that can be sideloaded immediately.

### Setting Up Persistent Release Signing (Recommended)
To allow seamless in-place APK upgrades (including auto-updates via [Obtainium](https://github.com/ImranR98/Obtainium)) without uninstalling between builds, generate a keystore once and add 4 repository secrets in GitHub:

1. Generate a keystore locally:
   ```bash
   keytool -genkey -v \
     -keystore movienight-release.keystore \
     -alias movienight \
     -keyalg RSA -keysize 2048 -validity 10000
   ```
2. Base64-encode the keystore:
   ```bash
   base64 -w 0 movienight-release.keystore
   ```
3. Add these **GitHub Actions Secrets** under **Settings → Secrets and variables → Actions**:
   - `ANDROID_KEYSTORE_BASE64` — base64 output from step 2
   - `ANDROID_KEYSTORE_PASSWORD` — keystore password
   - `ANDROID_KEY_ALIAS` — `movienight`
   - `ANDROID_KEY_PASSWORD` — key password

Keep `movienight-release.keystore` backed up safely outside the repository (do **not** commit it).

## Building Locally (Optional)

Open the `android/` directory in Android Studio (JDK 17 + Android SDK 35) and run **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
