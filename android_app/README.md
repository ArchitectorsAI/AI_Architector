# AI Architector — native Android WebView wrapper

This directory contains a complete, dependency-free native Android project for **AI Architector**.

- Language: Java
- Application ID: `com.aiarchitector.app`
- Minimum SDK: 21 (Android 5.0)
- Compile SDK: 35
- Target SDK: 35
- UI framework: Android platform views only (`android.app.Activity`); there are **no AndroidX or other runtime dependencies**
- Bundled entry point: `app/src/main/assets/www/index.html`

The wrapper enables JavaScript, DOM storage, file/content access and trusted file-origin access for a local HTTP API. It handles WebView history, the system Back action, screen rotation, process-state restoration, external links, HTML file inputs, and HTTP(S) downloads through `DownloadManager`. Generated Java/Python source is exported through a narrow native bridge into Android Downloads, because WebView `blob:` URLs cannot be passed to `DownloadManager`.

## Workspace features

- Three generation modes: Android/Java, Python and self-contained Web/JavaScript.
- Five Quick Presets: SaaS landing, percentage calculator, 2048, Telegram bot and Android Finance. Selecting a preset fills the prompt and mode; generation starts only after the user taps **Generate**.
- Web Live Preview in a sandboxed iframe with a restrictive Content Security Policy; the preview cannot access the parent page or the app's local storage.
- The last 10 requests/results are stored in browser `localStorage` and can be restored as previous sessions.
- Live line/character counters and a visible **Copied!** state.
- API credentials are kept only in `sessionStorage` for the current WebView session and are never written to project history or exported files.
- Light/dark themes, touch-friendly responsive layouts, and accessible controls.

## System requirements

- Android 5.0+ (API 21) with an up-to-date Android System WebView.
- Approximately 150 MB of free device storage.
- Internet access is only needed for a configured AI API or Ollama endpoint; deterministic offline templates work without it.
- The public APK is debug-signed and is intended for direct installation/testing, not Google Play distribution.

## Project layout

```text
android_app/
├─ app/
│  ├─ build.gradle
│  ├─ proguard-rules.pro
│  └─ src/main/
│     ├─ AndroidManifest.xml
│     ├─ assets/www/                 bundled web application
│     ├─ java/com/aiarchitector/app/ MainActivity.java
│     └─ res/                        strings, themes, splash, icons, layout
├─ build.gradle
├─ build_apk.bat                     standalone Windows APK builder
├─ gradle.properties
├─ settings.gradle
└─ README.md
```

## Web asset synchronization

The desktop web sources are expected in the repository root, directly above `android_app`:

```text
index.html
style.css
script.js
favicon.svg
site.webmanifest
```

Both build paths refresh `app/src/main/assets/www` before packaging:

- `build_apk.bat` copies every root file that exists and keeps the bundled fallback for a file that is not available yet.
- The Gradle `syncWebAssets` task copies available root files before `preBuild`.

A small fallback page is included so the Android project remains buildable before the desktop web files are created. It is replaced as soon as the corresponding root source is available.

## Build in Android Studio

### Prerequisites

1. Android Studio Ladybug or newer (an IDE with Android Gradle Plugin 8.6 support).
2. JDK 17. In Android Studio, open **Settings → Build, Execution, Deployment → Build Tools → Gradle → Gradle JDK** and select JDK 17.
3. Android SDK Platform 35 and Android SDK Build-Tools 35.x.
4. Internet access on the first Gradle sync so Android Gradle Plugin 8.6.1 can be downloaded. The app itself has no third-party/runtime libraries.

### Exact steps

1. Start Android Studio.
2. Choose **File → Open**.
3. Select this directory exactly:

   ```text
   C:\Users\User\Desktop\Site AI_Architector\android_app
   ```

   Do not open the repository root; `android_app` is the Gradle root project.
4. If Android Studio asks which SDK to use, select an SDK containing Platform 35 and Build-Tools 35.x.
5. Optionally create `android_app/local.properties` with an SDK path. For the existing local SDK, the escaped Windows value is:

   ```properties
   sdk.dir=C\:\\Users\\User\\Desktop\\Site AI_Architector\\AI_Architector\\build_system\\sdk
   ```

   The current bundled SDK may not contain API 35. Android Studio can install Platform 35 with **Tools → SDK Manager → SDK Platforms**. The standalone batch builder below can compile against the bundled API 37.0 platform while retaining target SDK 35.
6. Wait for **Gradle Sync** to finish. If Gradle reports a missing API 35, install it with SDK Manager and sync again.
7. Put the latest `index.html`, `style.css`, `script.js`, `favicon.svg`, and `site.webmanifest` in the repository root before building.
8. Select the `app` run configuration, connect an API 21+ device/emulator, and click **Run**. The app opens `assets/www/index.html` in its native WebView.

The Gradle debug APK is produced at:

```text
android_app\app\build\outputs\apk\debug\app-debug.apk
```

## CLI builds and installation

### One-click standalone build (no Gradle required)

Requirements:

- Windows PowerShell (used only to locate the newest SDK tools) and Command Prompt.
- A JDK 17 or newer on `PATH`, or a valid `JAVA_HOME` containing `javac.exe`, `java.exe`, `jar.exe`, and `keytool.exe`.
- An Android SDK. The script first checks:

  ```text
  ..\AI_Architector\build_system\sdk
  ```

  It then falls back to `ANDROID_SDK_ROOT`, then `ANDROID_HOME`.

Run from Command Prompt:

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector\android_app"
build_apk.bat
```

To inspect tool discovery without building or deleting anything:

```bat
build_apk.bat --check
```

The builder performs this sequence:

1. Removes stale manual-build artifacts and the previous published APK.
2. Copies available root web files into `app\src\main\assets\www`.
3. Compiles resources with `aapt2` and links the manifest/resources/assets with `aapt2`.
4. Compiles Java with `javac`, packages classes with `jar`, and creates `classes.dex` with `d8`.
5. Adds `classes.dex` with `aapt`, aligns with `zipalign`, and signs with `apksigner`.
6. Generates `android_app\keystore\debug.keystore` with `keytool` if the debug keystore does not exist.
7. Verifies package metadata, bundled `assets/www/index.html`, ZIP alignment, and the APK signature.
8. Publishes the verified APK to:

   ```text
   C:\Users\User\Desktop\Site AI_Architector\downloads\AI_Architector.apk
   ```

Install it with an ADB executable from the selected SDK:

```bat
"C:\path\to\platform-tools\adb.exe" install -r "C:\Users\User\Desktop\Site AI_Architector\downloads\AI_Architector.apk"
```

This is a **debug-signed** APK suitable for local installation/testing. Configure a private release keystore before publishing to an application store.

### Manual installation on Android

1. Download `downloads/AI_Architector.apk` in the device browser or copy it to the phone.
2. Open the APK and, if Android asks, allow **Install unknown apps** for the app used to open the file (for example Chrome or Files).
3. Confirm the installation and, if desired, disable the unknown-sources permission for that app again afterwards.

The permission is granted to the specific app that opens the APK and is not a global Android setting. Android 5.0+ is supported. The published APK is debug-signed, so its signature differs from a Google Play release build.

### Gradle CLI build

With Gradle 8.7+ and JDK 17 installed:

```bat
cd /d "C:\Users\User\Desktop\Site AI_Architector\android_app"
gradle.bat --no-daemon clean :app:assembleDebug
```

Install the generated APK:

```bat
adb install -r "C:\Users\User\Desktop\Site AI_Architector\android_app\app\build\outputs\apk\debug\app-debug.apk"
```

Run it on a connected device:

```bat
adb shell am start -n com.aiarchitector.app/.MainActivity
```

## Runtime behavior

### Navigation and external links

- WebView history is used by the Android Back gesture/button. The app exits only when no WebView history remains.
- `file:///android_asset/www/...` navigation stays in the app.
- Loopback HTTP navigation stays in the WebView for local API workflows.
- Other `http`, `https`, `mailto`, `tel`, `geo`, and `market` links are opened with an Android `ACTION_VIEW` Intent. If no app can handle the URI, the wrapper shows a localized error.
- SSL errors are cancelled rather than accepted.

### Rotation and lifecycle

- Orientation, screen-size, keyboard, and smallest-screen configuration changes are handled by the Activity while the same WebView remains alive, preserving the live page and JavaScript state.
- `onSaveInstanceState` also saves the WebView back-forward list and a pending legacy-storage download, allowing restoration after process recreation.
- `onPause`/`onResume` pause and resume WebView timers; `onDestroy` removes callbacks, cancels a pending file chooser, stops loading, detaches the WebView and destroys it to avoid Activity leaks.

### Downloads and generated source export

HTTP(S) download links are passed to the system `DownloadManager` and saved in the public **Downloads** collection.

The generated-code button uses the trusted `AIArchitectorAndroid.saveTextFile(...)` JavaScript bridge instead of a `blob:` URL:

- Android 10/API 29 and newer write UTF-8 text through `MediaStore.Downloads` into `Downloads/AI Architector`;
- Android 5–9 write into the app-specific external Downloads directory;
- the bridge is accepted only while the bundled `assets/www/index.html` document is active;
- filenames are sanitized and exports are limited to 5 MiB.

Safety measures for HTTP(S) downloads include:

- Only `http` and `https` URLs are accepted; `file`, `content`, `data`, and `blob` URLs are rejected by `DownloadManager`.
- URLs containing embedded user information are rejected.
- The suggested filename is sanitized and cannot contain path separators or traversal segments.
- Only the WebView's existing `User-Agent` and cookies for the target URL are forwarded.
- Roaming downloads are disabled, and the system download notification is shown.
- Android 9/API 28 and older request `WRITE_EXTERNAL_STORAGE` at runtime. The manifest limits that legacy permission to API 28; scoped storage is used on newer Android versions.

### File inputs and local storage

HTML `<input type="file">` elements open Android's system document picker and return the selected content URI. JavaScript and DOM storage are enabled, while third-party cookies and unsolicited WebView permission requests are denied by default.

## Local HTTP API and CORS notes

The bundled page has the `file://android_asset` origin. For a local development API, the wrapper deliberately enables:

```java
setAllowFileAccessFromFileURLs(true);
setAllowUniversalAccessFromFileURLs(true);
```

The second setting allows `fetch()`/XHR from the trusted bundled page to a local HTTP API even though the page and API have different origins. Keep the bundled web code trusted; universal file-origin access should not be enabled for arbitrary remote content.

On Android 7/API 24 and newer, `res/xml/network_security_config.xml` denies cleartext traffic globally but permits HTTP only for:

- `localhost`
- `127.0.0.1`
- `10.0.2.2` (the Android emulator alias for the development machine)

HTTPS APIs work normally. A server may still receive `Origin: null` from the `file://` document and apply its own CORS policy. If a local server rejects that origin, allow `Origin: null` (or omit an Origin restriction for trusted local endpoints), handle the `OPTIONS` preflight request, and expose any non-simple response headers required by the client.

### Reaching a development API

- **Android emulator:** use `http://10.0.2.2:<port>` to reach a server running on the development machine.
- **Physical device over USB:** forward the device's loopback port to the host, then use `http://localhost:<port>`:

  ```bat
  adb reverse tcp:8000 tcp:8000
  ```

- **Physical device over Wi-Fi:** prefer HTTPS. Plain HTTP to a LAN address is blocked by the network security policy on Android 7+.
- The device's own `localhost` always means the phone/emulator, not the development computer.

The app does not start a local server itself; it only allows the bundled web application to call one.
