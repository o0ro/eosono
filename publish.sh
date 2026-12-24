#!/usr/bin/env bash
# Builds the Eosono release APK, adds it to this F-Droid repo, re-signs the index and pushes to GitHub Pages.
set -euo pipefail
APP=/home/claude/projects/alarm-app
REPO=$(cd "$(dirname "$0")" && pwd)
export ANDROID_HOME=/home/claude/android-sdk PATH=/home/claude/fdroid-venv/bin:$PATH

(cd "$APP" && ./gradlew -q assembleRelease)
APK="$APP/app/build/outputs/apk/release/app-release.apk"
CODE=$("$ANDROID_HOME/build-tools/37.0.0/aapt2" dump badging "$APK" | sed -nE "s/.*versionCode='([0-9]+)'.*/\1/p" | head -1)
DEST="$REPO/repo/de.o0ro.eosono_${CODE}.apk"
[ -e "$DEST" ] && { echo "versionCode $CODE is already published - bump appVersion first." >&2; exit 1; }
cp "$APK" "$DEST"

cd "$REPO"
fdroid update
git add -A
git commit -qm "Publish de.o0ro.eosono versionCode $CODE"
[ "${1:-}" = "--no-push" ] || git push
echo "Published versionCode $CODE"
