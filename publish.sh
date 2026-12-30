#!/usr/bin/env bash
# Builds the Eosono release APK, adds it to this F-Droid repo, re-signs the index and pushes to GitHub Pages.
set -euo pipefail
APP=/home/claude/projects/eosono
REPO=$(cd "$(dirname "$0")" && pwd)
export ANDROID_HOME=/home/claude/android-sdk PATH=/home/claude/fdroid-venv/bin:$PATH

# The machine has 4 GB RAM shared with other sessions and no swap: build without daemons, with little heap and
# serial GC, and mark the build as the first thing to kill if memory still runs out, so it fails instead of the container.
(cd "$APP" && { ./gradlew --stop >/dev/null 2>&1 || true; }
  echo 1000 > /proc/self/oom_score_adj 2>/dev/null || true
  GRADLE_OPTS="-Xmx128m" nice -n 15 ./gradlew -q assembleRelease --no-daemon --max-workers=1 \
    "-Dorg.gradle.jvmargs=-Xmx900m -XX:MaxMetaspaceSize=450m -XX:+UseSerialGC -Dfile.encoding=UTF-8" \
    -Pkotlin.compiler.execution.strategy=in-process)
APK="$APP/app/build/outputs/apk/release/app-release.apk"
CODE=$("$ANDROID_HOME/build-tools/37.0.0/aapt2" dump badging "$APK" | sed -nE "s/.*versionCode='([0-9]+)'.*/\1/p" | head -1)
DEST="$REPO/repo/de.o0ro.eosono_${CODE}.apk"
[ -e "$DEST" ] && { echo "versionCode $CODE is already published - bump appVersion first." >&2; exit 1; }
cp "$APK" "$DEST"
for L in en-US de-DE; do
  [ -e "$REPO/metadata/de.o0ro.eosono/$L/changelogs/$CODE.txt" ] || echo "Note: no $L changelog for $CODE (metadata/de.o0ro.eosono/$L/changelogs/$CODE.txt)." >&2
done

cd "$REPO"
python3 make_page.py   # index.html + CHANGELOG.md from the changelogs in metadata/
python3 sync_builds.py  # Builds + CurrentVersionCode in the metadata, so each version gets its changelog in index-v2
fdroid update
git add -A
git commit -qm "Publish de.o0ro.eosono versionCode $CODE"
[ "${1:-}" = "--no-push" ] || git push
echo "Published versionCode $CODE"
