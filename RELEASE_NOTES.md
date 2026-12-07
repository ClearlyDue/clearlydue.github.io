ClearlyDue for phones and computers: the same app as [clearlydue.com/app](https://clearlydue.com/app/), with every feature. Free during early access.

**Downloads**
- **Android**: `ClearlyDue-Android.apk`. Open the file on your phone; Android may ask you to allow installs from your browser first.
- **Mac** (Apple silicon and Intel, macOS 11+): `ClearlyDue-Mac.dmg`. Drag the app to Applications and open it once. macOS 15 and later no longer offer right-click → Open: choose **System Settings → Privacy & Security → Open Anyway** and enter your Mac password. If macOS says the app "is damaged", run `xattr -dr com.apple.quarantine /Applications/ClearlyDue.app` in Terminal. Easiest: install with one command in Terminal, `curl -fsSL https://clearlydue.com/install/mac.sh | bash` (downloads this file, checks its checksum and opens the app).
- **Windows** 10/11: `ClearlyDue-Windows-Setup.exe`. If SmartScreen appears, choose More info → Run anyway.
- **Linux**: `ClearlyDue-Linux.AppImage` (make it executable, then open it).
- **iPhone and iPad**: open clearlydue.com/app in Safari → Share → Add to Home Screen. App Store version to follow.

**What's new in 2.1.1**
- Mac: corrected first-launch instructions, a Terminal installer, and an automatic launch test of the packaged app on Intel and Apple silicon Macs before every release.
- Phones: Summary (year totals and CSV export) can now be reached from the bottom bar.
- Signing up with a different email no longer replaces the data kept on the device without asking.
- Dates follow your local day (evening payments in the Americas were dated the next day).
- Receipts of two payments made on the same day list the right months; copying works where the clipboard is blocked; undoing a payment never reuses a receipt number already issued.

Store versions (Google Play, App Store, Microsoft Store) and signed/notarised desktop builds will follow once the company is registered. `SHA256SUMS.txt` lists checksums for every file. `ClearlyDue-iOS-unsigned.ipa` and `ClearlyDue-iOS-Simulator.zip` are for testing and store submission only.

Your data stays on each device. Move it with Settings → Download a backup / Restore a backup.
