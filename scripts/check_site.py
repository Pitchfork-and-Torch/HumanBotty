# Fail if the published folder is stale, links to something missing, or breaks its own rules.
# Run from repo root: py -3 scripts/check_site.py
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import emit_pages  # noqa: E402

ROOT = emit_pages.ROOT
CANON = emit_pages.CANON
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Page(HTMLParser):
    """Collects what the checks need from one HTML file."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.headings: list[int] = []
        self.inline_styles = 0
        self.inline_scripts = 0
        self.script_hosts: set[str] = set()
        self.images: list[dict] = []
        self.ld_blocks: list[str] = []
        self.canonical: str | None = None
        self.robots = ""
        self._in_ld = False
        self._stack: list[str] = []
        self.unclosed: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        if tag not in VOID:
            self._stack.append(tag)
        if "id" in a:
            self.ids.add(a["id"])
        if "style" in a:
            self.inline_styles += 1
        if tag == "style":
            self.inline_styles += 1
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag in ("a", "link") and "href" in a:
            self.links.append(a["href"])
            if tag == "link" and a.get("rel") == "canonical":
                self.canonical = a["href"]
        if tag in ("img", "script", "source") and a.get("src"):
            self.links.append(a["src"])
        if "srcset" in a:
            self.links.extend(part.strip().split()[0] for part in a["srcset"].split(",") if part.strip())
        if tag == "img":
            self.images.append(a)
        if tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content", "")
        if tag == "script":
            if a.get("type") == "application/ld+json":
                self._in_ld = True
                self.ld_blocks.append("")
            elif not a.get("src"):
                self.inline_scripts += 1
            else:
                host = urlsplit(a["src"]).netloc
                if host:
                    self.script_hosts.add(f"https://{host}")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self._stack and self._stack[-1] == tag:
            self._stack.pop()

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._in_ld = False
        if tag in VOID:
            return
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
        else:
            self.unclosed.append(tag)

    def handle_data(self, data: str) -> None:
        if self._in_ld:
            self.ld_blocks[-1] += data


def target_exists(path: str) -> bool:
    """Mirror the host: / is index.html, /name is name.html, anything else is a file."""
    if path == "/":
        return (ROOT / "index.html").is_file()
    rel = path.lstrip("/")
    return (ROOT / rel).is_file() or (ROOT / f"{rel}.html").is_file()


def check_page(name: str, problems: list[str]) -> Page:
    page = Page()
    page.feed((ROOT / name).read_text(encoding="utf-8"))
    page.close()

    def bad(message: str) -> None:
        problems.append(f"{name}: {message}")

    if page.unclosed or page._stack:
        bad(f"unbalanced tags {page.unclosed + page._stack}")
    if page.inline_styles:
        bad("inline style found (the Content-Security-Policy only allows stylesheets)")
    if page.inline_scripts:
        bad("inline script found (the Content-Security-Policy only allows script files)")
    if page.headings.count(1) != 1:
        bad(f"needs exactly one h1, found {page.headings.count(1)}")
    for before, after in zip(page.headings, page.headings[1:]):
        if after > before + 1:
            bad(f"heading level jumps from h{before} to h{after}")
    for img in page.images:
        if "alt" not in img:
            bad(f"img {img.get('src')} has no alt")
        if not (img.get("width") and img.get("height")):
            bad(f"img {img.get('src')} needs width and height to hold its space")
    for block in page.ld_blocks:
        try:
            json.loads(block)
        except ValueError as err:
            bad(f"structured data is not valid JSON: {err}")

    for link in page.links:
        parts = urlsplit(link)
        if parts.scheme in ("http", "https"):
            if parts.netloc == urlsplit(CANON).netloc and parts.path.endswith(".html"):
                bad(f"{link} should use the address without .html")
            continue
        if parts.scheme or link.startswith("//"):
            continue
        if not parts.path:
            if parts.fragment and parts.fragment not in page.ids:
                bad(f"#{parts.fragment} has no matching id")
            continue
        if not parts.path.startswith("/"):
            bad(f"{link} must be root-relative so it also works from the 404 page")
            continue
        if parts.path.endswith(".html"):
            bad(f"{link} should use the address without .html")
        if not target_exists(parts.path):
            bad(f"{link} points at a missing file")

    indexable = "noindex" not in page.robots
    if name == "404.html":
        if indexable or page.canonical:
            bad("the 404 page must be noindex with no canonical")
    else:
        want = f"{CANON}/" if name == "index.html" else f"{CANON}/{name[:-5]}"
        if page.canonical != want:
            bad(f"canonical is {page.canonical!r}, expected {want!r}")
    return page


def main() -> int:
    problems: list[str] = []

    for name, text in emit_pages.outputs().items():
        path = ROOT / name
        on_disk = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.exists() else None
        if on_disk != text:
            problems.append(f"{name}: stale. Run scripts/emit_pages.py")

    script_hosts: set[str] = set()
    indexable: set[str] = set()
    for path in sorted(ROOT.glob("*.html")):
        page = check_page(path.name, problems)
        script_hosts |= page.script_hosts
        if page.canonical:
            indexable.add(page.canonical)

    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    listed = set(re.findall(r"<loc>(.*?)</loc>", sitemap))
    for url in sorted(listed ^ indexable):
        problems.append(f"sitemap.xml: {url} is not both listed and a canonical page")

    headers = (ROOT / "_headers").read_text(encoding="utf-8")
    csp = re.search(r"Content-Security-Policy:(.*)", headers)
    script_src = re.search(r"script-src([^;]*)", csp.group(1)) if csp else None
    allowed = script_src.group(1).split() if script_src else []
    for host in sorted(script_hosts):
        if host not in allowed:
            problems.append(f"_headers: script-src does not allow {host}")
    style_src = re.search(r"style-src([^;]*)", csp.group(1)) if csp else None
    if not style_src or "'unsafe-inline'" in style_src.group(1):
        problems.append("_headers: style-src should stay free of 'unsafe-inline'")

    if problems:
        print("SITE GATE FAIL")
        for item in problems:
            print(" -", item)
        return 2
    print(f"SITE GATE OK ({len(indexable)} pages, links and headings checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
