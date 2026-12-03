# ClearlyDue apps

Native apps for [ClearlyDue](https://clearlydue.com), built automatically from one shared web app (`web/`, copied from the website build).
They live on the `apps` branch of the website repository; the website itself is on `main` (GitHub Pages).
Every app has the same features as [clearlydue.com/app](https://clearlydue.com/app/); data stays on the device.

| Folder | Platform | Technology | Output |
|---|---|---|---|
| `desktop/` | macOS, Windows, Linux | Electron + electron-builder | `ClearlyDue-Mac.dmg` (universal), `ClearlyDue-Windows-Setup.exe`, `ClearlyDue-Linux.AppImage` |
| `android/` | Android 7.0+ | Java WebView app, Gradle | `ClearlyDue-Android.apk`, `ClearlyDue-Android.aab` (Google Play) |
| `ios/` | iPhone, iPad (iOS 15+) | Swift WKWebView app, XcodeGen | Simulator build + unsigned `.ipa` (needs an Apple Developer account to distribute) |

## How it works
- Each app serves the bundled `web/` folder from a private origin (`app://clearlydue` on desktop and iOS, `https://appassets.androidplatform.net` on Android), so the web app's local storage is the app's database.
- The page talks to the app through `window.ClearlyDueNative` (`save`, `share`, `print`, `open`) for PDF receipts, backups, CSV exports, printing and WhatsApp / email links. On Android the bridge object is `window.ClearlyDueAndroid`.
- Links to other clearlydue.com pages (privacy, terms) open in the browser.

## Build pipeline
`.github/workflows/build.yml` runs on every push to the `apps` branch:
1. Desktop: end-to-end test of the Electron app on Linux (sign-up, sample students, PDF receipt, print, invite link, backup, restart), then builds for Linux, macOS (ad-hoc signed universal app) and Windows.
2. Android: signed release APK and App Bundle, then an emulator test (API 34).
3. iOS: simulator build and launch test, plus an unsigned device build.
4. Publishes all files to the release `v<VERSION>`; the website links to `https://github.com/ClearlyDue/clearlydue.github.io/releases/latest/download/<file>`.

### Android signing
- Fully automatic once the repository has two Actions secrets: `CD_KEYSTORE_B64` (the release keystore, base64) and `CD_KEYSTORE_PASSWORD`. The keystore is never committed.
- Until then the pipeline builds an unsigned APK, pushes it to the `android-unsigned` branch, and publishes the signed copy in `android/signed/` (made with `python3 tools/apksign.py sign …`) only if it matches the current build exactly. CI checks it with Google's `apksigner` and installs it on an emulator.
- Keep the keystore and its password safe (password manager plus an offline copy): every future Android update must be signed with the same key.

## Updating the web app
From the website repository: `node build.js && tools/sync_apps.sh <path-to-this-repo>`, then commit and push.

## Store releases (after the company is registered)
- Google Play: upload `ClearlyDue-Android.aab` (Play App Signing).
- App Store: Apple Developer Program account, set the team in `ios/project.yml`, archive in Xcode.
- macOS notarisation and Windows code signing: add the certificates as secrets and enable signing in `desktop/package.json`.

© 2026 ClearlyDue. All rights reserved.
