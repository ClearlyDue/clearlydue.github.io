#!/bin/bash
# ClearlyDue for Mac: installs (or updates) the app from the official release and opens it.
# A file downloaded with a browser is marked by macOS and stopped by Gatekeeper because the app is not yet
# notarised by Apple; a file downloaded with curl is not marked, so the app opens straight away.
# Usage, in Terminal:  curl -fsSL https://clearlydue.com/install/mac.sh | bash
set -euo pipefail
REL="${CLEARLYDUE_RELEASE_URL:-https://github.com/ClearlyDue/clearlydue.github.io/releases/latest/download}"
[ "$(uname -s)" = "Darwin" ] || { echo "This installer is for Mac. Other devices: https://clearlydue.com/download/"; exit 1; }
TMP="$(mktemp -d)"
cleanup() { hdiutil detach "$TMP/mnt" -quiet >/dev/null 2>&1 || true; rm -rf "$TMP"; }
trap cleanup EXIT
echo "Downloading ClearlyDue…"
curl -fL --progress-bar -o "$TMP/ClearlyDue-Mac.dmg" "$REL/ClearlyDue-Mac.dmg"
curl -fsSL -o "$TMP/SHA256SUMS.txt" "$REL/SHA256SUMS.txt"
WANT="$(grep -E '[ *]ClearlyDue-Mac\.dmg$' "$TMP/SHA256SUMS.txt" | awk '{print $1}')"
GOT="$(shasum -a 256 "$TMP/ClearlyDue-Mac.dmg" | awk '{print $1}')"
if [ -z "$WANT" ] || [ "$WANT" != "$GOT" ]; then echo "The download does not match the published checksum, so nothing was installed."; exit 1; fi
echo "Checksum verified."
hdiutil attach "$TMP/ClearlyDue-Mac.dmg" -nobrowse -readonly -mountpoint "$TMP/mnt" -quiet
DEST="/Applications"; [ -w "$DEST" ] || DEST="$HOME/Applications"; mkdir -p "$DEST"
osascript -e 'tell application "ClearlyDue" to quit' >/dev/null 2>&1 || true
rm -rf "$DEST/ClearlyDue.app"
ditto "$TMP/mnt/ClearlyDue.app" "$DEST/ClearlyDue.app"
xattr -dr com.apple.quarantine "$DEST/ClearlyDue.app" 2>/dev/null || true
echo "ClearlyDue is installed in $DEST. Your data is kept. Opening it…"
[ -n "${CLEARLYDUE_NO_OPEN:-}" ] || open "$DEST/ClearlyDue.app"
