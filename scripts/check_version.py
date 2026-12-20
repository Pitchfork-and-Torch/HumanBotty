# Fail if advertised version drifts from VERSION.
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
if not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
    print("BAD VERSION file:", VERSION)
    sys.exit(2)

public_version = (ROOT / "public" / "VERSION").read_text(encoding="utf-8").strip()
if public_version != VERSION:
    print("VERSION GATE FAIL")
    print(f" - public/VERSION {public_version!r} != VERSION {VERSION!r}")
    sys.exit(2)

needles = [
    (ROOT / "README.md", f"version-{VERSION}-"),
    (ROOT / "README.md", "](VERSION)"),
    (ROOT / "public" / "llms.txt", f"Version: {VERSION}"),
    (ROOT / "public" / "index.html", f"Live {VERSION}<"),
    (ROOT / "public" / "index.html", f"Guide {VERSION}<"),
    (ROOT / "public" / "index.html", f"og.jpg?v={VERSION}"),
    (ROOT / "public" / "index.html", f'href="/apple-touch-icon.png?v={VERSION}" sizes="180x180"'),
    (ROOT / "scripts" / "emit_pages.py", 'apple-touch-icon.png?v={VERSION}" sizes="180x180"'),
    (ROOT / "software" / "package.xml", f"<version>{VERSION}</version>"),
    (ROOT / "software" / "setup.py", f'version="{VERSION}"'),
    (ROOT / "software" / "humanbotty_sense_head" / "__init__.py", f'__version__ = "{VERSION}"'),
]

stale: list[str] = []
for path, needle in needles:
    text = path.read_text(encoding="utf-8")
    if needle not in text:
        stale.append(f"MISSING {needle!r} in {path.relative_to(ROOT)}")

readme = (ROOT / "README.md").read_text(encoding="utf-8")
if "releases/latest" in readme:
    stale.append("README version badge still points at a forge release URL")

page_needles = (
    f'href="/apple-touch-icon.png?v={VERSION}" sizes="180x180"',
    f'href="/icon-512.png?v={VERSION}" sizes="512x512"',
    'name="twitter:site" content="@suddenlyjon"',
    'name="twitter:creator" content="@suddenlyjon"',
    'property="og:image:alt"',
    'name="twitter:image:alt"',
    'class="skip" href="#main"',
    '<main class="main" id="main"',
)
for path in sorted((ROOT / "public").glob("*.html")):
    text = path.read_text(encoding="utf-8")
    for needle in page_needles:
        if needle not in text:
            stale.append(f"MISSING {needle!r} in {path.relative_to(ROOT)}")

emit_src = (ROOT / "scripts" / "emit_pages.py").read_text(encoding="utf-8")
lastmod = re.search(r'^LASTMOD = "(\d{4}-\d{2}-\d{2})"$', emit_src, re.M)
sitemap = (ROOT / "public" / "sitemap.xml").read_text(encoding="utf-8")
lastmods = re.findall(r"<lastmod>(.*?)</lastmod>", sitemap)
if not lastmod:
    stale.append("scripts/emit_pages.py has no LASTMOD date")
elif not lastmods or any(item != lastmod.group(1) for item in lastmods):
    stale.append(f"sitemap lastmod not all {lastmod.group(1)}: {lastmods}")

safety_html = (ROOT / "public" / "safety.html").read_text(encoding="utf-8")
safety_needles = (
    'id="safety-marks"',
    'id="safety-progress"',
    'id="safety-clear"',
    'src="/js/safety-marks.js?v=',
    "does not certify the build",
)
for needle in safety_needles:
    if needle not in safety_html:
        stale.append(f"MISSING {needle!r} in public/safety.html")
for mark in ("estop", "grounds", "caps", "stops", "edges", "strain", "indicator"):
    needle = f'data-mark="{mark}"'
    if needle not in safety_html:
        stale.append(f"MISSING {needle!r} in public/safety.html")
marks_js = (ROOT / "public" / "js" / "safety-marks.js").read_text(encoding="utf-8")
if "humanbotty.jonbailey.xyz:safety-v1" not in marks_js or "does not certify the build" not in marks_js:
    stale.append("safety-marks.js missing the on-device reminder contract")
if "do not certify the build" not in (ROOT / "public" / "llms.txt").read_text(encoding="utf-8"):
    stale.append("llms.txt missing the on-device reminder sentence")

if stale:
    print("VERSION GATE FAIL")
    for item in stale:
        print(" -", item)
    sys.exit(2)

print("VERSION GATE OK", VERSION)
sys.exit(0)
