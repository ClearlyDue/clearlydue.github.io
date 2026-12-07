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

## Mac: first launch and notarisation
- Until the app is notarised by Apple, macOS stops a downloaded copy once. On macOS 15 and later: System Settings → Privacy & Security → Open Anyway. If it says "is damaged": `xattr -dr com.apple.quarantine /Applications/ClearlyDue.app`.
- `tools/install-mac.sh` (published as https://clearlydue.com/install/mac.sh) installs the latest release with `curl`, checks the SHA-256 checksum and opens the app without these warnings. CI tests it on every build.
- CI installs the packaged app from the disk image and runs the end-to-end test on an Intel Mac and on an Apple silicon Mac.
- Notarisation is automatic once these Actions secrets exist (Apple Developer Program, about 99 USD a year, possible as an individual): `MAC_CERT_P12_B64` (Developer ID Application certificate, .p12 in base64), `MAC_CERT_PASSWORD`, `APPLE_ID`, `APPLE_APP_SPECIFIC_PASSWORD`, `APPLE_TEAM_ID`.

## Store releases (after the company is registered)
- Google Play: upload `ClearlyDue-Android.aab` (Play App Signing).
- App Store: Apple Developer Program account, set the team in `ios/project.yml`, archive in Xcode.
- macOS notarisation and Windows code signing: add the certificates as secrets and enable signing in `desktop/package.json`.

© 2026 ClearlyDue. All rights reserved.
