#!/usr/bin/env bash
# Emulator smoke test: install the APK, open ClearlyDue, check the app rendered with its native bridge, take a screenshot.
set -u
APK="${1:-app/build/outputs/apk/release/app-release.apk}"
adb wait-for-device
adb install -r "$APK" || exit 1
adb logcat -c
adb shell am start -W -n com.clearlydue.app/.MainActivity
for i in $(seq 1 30); do
  sleep 2
  if adb logcat -d -s ClearlyDue:I | grep -q "CD_SMOKE"; then break; fi
done
adb logcat -d -s ClearlyDue:* > logcat.txt || true
cat logcat.txt
adb exec-out screencap -p > smoke-android.png || true
grep -q 'CD_SMOKE "native signup"' logcat.txt
