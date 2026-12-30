#!/usr/bin/env python3
"""Lists every published APK as a build in metadata/de.o0ro.eosono.yml and sets CurrentVersion(Code) to the newest.

Why: fdroid update attaches metadata/de.o0ro.eosono/<locale>/changelogs/<versionCode>.txt to a version in index-v2
only if that versionCode is one of the app's Builds. Without Builds, current F-Droid clients (which read index-v2)
show no "What's new". CurrentVersionCode must be the newest, or newer versions would be marked as Beta.
Nothing is built from these entries: this repo only holds prebuilt APKs. Run by publish.sh before fdroid update.
"""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent
APP = "de.o0ro.eosono"
META = ROOT / "metadata" / f"{APP}.yml"


def version_name(code):
    return f"{code // 10000}.{code // 100 % 100}" + (f".{code % 100}" if code % 100 else "")


codes = sorted({int(p.stem.rsplit("_", 1)[1]) for d in ("repo", "archive") for p in (ROOT / d).glob(f"{APP}_*.apk")})
text = META.read_text(encoding="utf-8")
# Drop what this script wrote last time: everything from "Builds:" on.
text = re.split(r"(?m)^Builds:", text)[0].rstrip() + "\n"
text += "\nBuilds:\n" + "".join(f"  - versionName: '{version_name(c)}'\n    versionCode: {c}\n\n" for c in codes)
text += f"CurrentVersion: '{version_name(codes[-1])}'\nCurrentVersionCode: {codes[-1]}\n"
META.write_text(text, encoding="utf-8")
print(f"metadata: {len(codes)} builds, current {version_name(codes[-1])}")
