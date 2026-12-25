#!/usr/bin/env python3
"""Builds index.html and CHANGELOG.md from page.template.html and the F-Droid changelogs.

The changelogs live in metadata/de.o0ro.eosono/<locale>/changelogs/<versionCode>.txt (en-US and de-DE),
one bullet per line starting with "• ". Only versions whose APK is in repo/ or archive/ are listed.
Run by publish.sh after the new APK is copied in; needs the qrcode module (it is in the fdroid venv).
"""
import datetime, html, io, pathlib, re, subprocess
import qrcode, qrcode.image.svg

ROOT = pathlib.Path(__file__).resolve().parent
APP = "de.o0ro.eosono"
FINGERPRINT = "0AC406ACC15BB3922CAD91813BCBFA674A0B5F47CC581FACBF22C879D22927B2"
REPO_LINK = f"https://o0ro.github.io/eosono/repo?fingerprint={FINGERPRINT}"
LOCALES = {"en": "en-US", "de": "de-DE"}


def version_name(code):
    major, minor, patch = code // 10000, code // 100 % 100, code % 100
    return f"{major}.{minor}" + (f".{patch}" if patch else "")


def published_codes():
    codes = set()
    for folder in ("repo", "archive"):
        for apk in (ROOT / folder).glob(f"{APP}_*.apk"):
            codes.add(int(apk.stem.rsplit("_", 1)[1]))
    return sorted(codes, reverse=True)


def release_dates():
    """versionCode -> date of the commit that published it; the first repo commit published the first version."""
    log = subprocess.run(["git", "-C", str(ROOT), "log", "--reverse", "--format=%cs %s"],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    dates = {}
    for line in log:
        day, subject = line.split(" ", 1)
        m = re.search(r"versionCode (\d+)", subject) or re.search(r"with (\d+)\.(\d+)", subject)
        if m and len(m.groups()) == 1:
            dates.setdefault(int(m.group(1)), day)
        elif m:
            dates.setdefault(int(m.group(1)) * 10000 + int(m.group(2)) * 100, day)
    return dates


def changelog(locale, code):
    f = ROOT / "metadata" / APP / locale / "changelogs" / f"{code}.txt"
    if not f.exists():
        return []
    return [l.lstrip("•").strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]


def qr_svg():
    img = qrcode.make(REPO_LINK, image_factory=qrcode.image.svg.SvgPathImage, border=2, box_size=10)
    buf = io.BytesIO(); img.save(buf)
    svg = buf.getvalue().decode()
    svg = re.sub(r"^<\?xml[^>]*>\s*", "", svg)
    return re.sub(r' width="[^"]*" height="[^"]*"', "", svg, count=1).strip()


def main():
    codes = published_codes()
    dates = release_dates()
    today = datetime.date.today().isoformat()

    items, md = [], ["# Changelog", "", "Eosono, newest first. Also shown in F-Droid and on https://o0ro.github.io/eosono/.", ""]
    for code in codes:
        day = dates.get(code, today)
        items.append(f'      <li><h3>{version_name(code)}<small>{day}</small></h3>')
        for short, locale in LOCALES.items():
            lines = changelog(locale, code)
            if lines:
                items.append(f'        <ul lang="{short}">' + "".join(f"<li>{html.escape(l)}</li>" for l in lines) + "</ul>")
        items.append("      </li>")
        md += [f"## {version_name(code)} ({day})", ""] + [f"- {l}" for l in changelog("en-US", code)] + [""]

    page = (ROOT / "page.template.html").read_text(encoding="utf-8")
    for key, value in {"LATEST": version_name(codes[0]), "QR": qr_svg(), "REPO_LINK": REPO_LINK,
                       "FINGERPRINT": FINGERPRINT, "CHANGELOG": "\n".join(items)}.items():
        page = page.replace("{{" + key + "}}", value)
    assert "{{" not in page, "unfilled placeholder in page.template.html"
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    (ROOT / "CHANGELOG.md").write_text("\n".join(md), encoding="utf-8")
    print(f"index.html and CHANGELOG.md built for {version_name(codes[0])}")


if __name__ == "__main__":
    main()
