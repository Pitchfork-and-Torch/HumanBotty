# Emit HumanBotty static HTML, the 404 page, and sitemap.xml.
# Run from repo root: py -3 scripts/emit_pages.py
# Add --check to compare against the files on disk without writing.
#
# Header, navigation, footer, and the roadmap, parts list, and guide log are
# rendered here so every page is complete before any script runs.
from __future__ import annotations

import hashlib
import html
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "public"
CANON = "https://humanbotty.jonbailey.xyz"
VERSION = (REPO / "VERSION").read_text(encoding="utf-8").strip()
# Day the published pages last changed. Feeds sitemap.xml and dateModified.
LASTMOD = "2026-12-20"
DESC_DEFAULT = (
    "HumanBotty is a public maker guide for building a physical body for an AI "
    "you already talk to. Sense-first, modular, sourceable parts."
)

# Sidebar and phone menu. The host serves each page without the .html suffix.
NAV = [
    ("Guide", [("home", "Home"), ("start", "Start here"), ("roadmap", "Roadmap"), ("log", "Guide log")]),
    (
        "Build",
        [
            ("body", "Body spec"),
            ("safety", "Safety"),
            ("phase1", "Sense Head"),
            ("bom", "Parts list"),
            ("power", "Power"),
            ("software", "Software"),
        ],
    ),
    ("Learn", [("learning", "Skills path")]),
]
TOP = [("start", "Start"), ("body", "Body"), ("safety", "Safety"), ("bom", "Parts"), ("phase1", "Sense Head")]
FOOTER_LINKS = [
    ("/start", "Start here"),
    ("/safety", "Safety"),
    ("/llms.txt", "llms.txt"),
    ("https://jonbailey.xyz/", "Jon Bailey"),
    ("https://github.com/Pitchfork-and-Torch/HumanBotty", "Source"),
    ("https://github.com/Pitchfork-and-Torch", "Pitchfork-and-Torch"),
]
FONT_PRELOADS = [
    "/fonts/fontshare/satoshi/woff2/Satoshi-Regular.woff2",
    "/fonts/fontshare/satoshi/woff2/Satoshi-Bold.woff2",
    "/fonts/fontshare/clash-display/woff2/ClashDisplay-Semibold.woff2",
    "/fonts/fontshare/clash-display/woff2/ClashDisplay-Bold.woff2",
]
HERO_WIDTHS = (640, 960, 1280)
HERO_SIZES = "(min-width: 900px) 30rem, 100vw"

FAQ = [
    (
        "What is HumanBotty?",
        "A public maker guide for building a physical body for an AI you already talk to. "
        "Grok, a local model, or any agent with a voice. The first physical module is a Sense Head.",
    ),
    (
        "How much does Phase 1 cost?",
        "The Strong Sense Head bill of materials is roughly $1,100 to $1,800 USD at mid-2026 maker prices. "
        "Check current listings. Raspberry Pi 5 8GB is the documented compute fallback.",
    ),
    (
        "Do I need a full humanoid on day one?",
        "No. Full biped is optional and late. Head, then arms, then a wheeled base. "
        "Legs are a research module after the rest is boringly reliable.",
    ),
    (
        "Is this an xAI product?",
        "No. Independent Pitchfork-and-Torch guide. Not AetherOS. Not AXIOM. Not a commercial robot SKU.",
    ),
]

BOM_CATEGORIES = {
    "compute": "Compute",
    "vision": "Vision",
    "audio_imu": "Audio and IMU",
    "motion": "Motion",
    "power_safety": "Power and safety",
    "structure": "Structure",
}
BOM_STATUS = {
    "to_order": "to order",
    "ordered": "ordered",
    "received": "received",
    "optional": "optional",
    "installed": "installed",
    "skip": "skip",
}

X_MARK = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M18.244 2.25h3.308l-7.227 8.26 '
    "8.502 11.24H16.17l-4.714-6.171-5.401 6.171H2.74l7.727-8.835L1.254 2.25H8.08l4.253 5.622L18.244 "
    '2.25zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>'
)


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def load(name: str) -> dict:
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def asset(path: str) -> str:
    """Root-relative URL keyed by file content, so new HTML never pairs with a stale cached file."""
    data = (ROOT / path.lstrip("/")).read_bytes().replace(b"\r\n", b"\n")
    return f"{path}?v={hashlib.sha256(data).hexdigest()[:10]}"


def href(page: str) -> str:
    return "/" if page == "home" else f"/{page}"


def json_ld(data: dict) -> str:
    text = json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")
    body = "\n".join("    " + line for line in text.splitlines())
    return f'  <script type="application/ld+json">\n{body}\n  </script>'


def page_ld(title: str, description: str, url: str, crumb: str | None) -> dict:
    site_id = f"{CANON}/#website"
    publisher = {
        "@type": "Organization",
        "name": "Pitchfork-and-Torch",
        "url": "https://github.com/Pitchfork-and-Torch",
    }
    page = {
        "@type": "WebPage",
        "@id": f"{url}#webpage",
        "url": url,
        "name": title,
        "description": description,
        "isPartOf": {"@id": site_id},
        "inLanguage": "en",
        "isAccessibleForFree": True,
        "dateModified": LASTMOD,
        "image": f"{CANON}/og.jpg?v={VERSION}",
        "author": {"@type": "Person", "name": "Jon Bailey", "url": "https://jonbailey.xyz/"},
        "publisher": publisher,
    }
    graph: list[dict] = [
        {
            "@type": "WebSite",
            "@id": site_id,
            "name": "HumanBotty",
            "url": f"{CANON}/",
            "description": DESC_DEFAULT,
            "inLanguage": "en",
            "publisher": publisher,
        },
        page,
    ]
    if crumb:
        page["breadcrumb"] = {"@id": f"{url}#breadcrumb"}
        graph.append(
            {
                "@type": "BreadcrumbList",
                "@id": f"{url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "HumanBotty", "item": f"{CANON}/"},
                    {"@type": "ListItem", "position": 2, "name": crumb, "item": url},
                ],
            }
        )
    return {"@context": "https://schema.org", "@graph": graph}


def faq_ld() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ
        ],
    }


def head(title: str, description: str, path: str | None, crumb: str | None, extra_ld: list[dict]) -> str:
    """path is the public URL path. None marks a page that must stay out of search (the 404)."""
    indexable = path is not None
    url = CANON + (path or "/")
    og = f"{CANON}/og.jpg?v={VERSION}"
    robots = "index,follow,max-image-preview:large" if indexable else "noindex,follow"
    canonical = f'\n  <link rel="canonical" href="{url}" />' if indexable else ""
    preloads = "\n".join(
        f'  <link rel="preload" href="{font}" as="font" type="font/woff2" crossorigin />' for font in FONT_PRELOADS
    )
    blocks = [page_ld(title, description, url, crumb)] + extra_ld if indexable else []
    ld = "".join("\n" + json_ld(block) for block in blocks)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <meta name="color-scheme" content="dark" />
  <meta name="theme-color" content="#0b1018" />
  <meta name="robots" content="{robots}" />
  <meta name="author" content="Pitchfork-and-Torch" />{canonical}
  <link rel="alternate" type="text/plain" href="/llms.txt" title="HumanBotty summary for language models" />
  <link rel="icon" href="/favicon.png" type="image/png" sizes="32x32" />
  <link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192" />
  <link rel="apple-touch-icon" href="/apple-touch-icon.png?v={VERSION}" sizes="180x180" />
  <link rel="apple-touch-icon" href="/icon-512.png?v={VERSION}" sizes="512x512" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="HumanBotty" />
  <meta property="og:locale" content="en_US" />
  <meta property="og:url" content="{url}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:image" content="{og}" />
  <meta property="og:image:secure_url" content="{og}" />
  <meta property="og:image:type" content="image/jpeg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="HumanBotty: a maker-built robot sense-head on a workbench. A body for your AI." />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="@suddenlyjon" />
  <meta name="twitter:creator" content="@suddenlyjon" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{og}" />
  <meta name="twitter:image:alt" content="HumanBotty sense-head on a workbench." />
{preloads}
  <link rel="stylesheet" href="/fonts/fontshare/fonts.css" />
  <link rel="stylesheet" href="/fonts/fontshare/tokens.css" />
  <link rel="stylesheet" href="{asset('/css/site.css')}" />
  <noscript><link rel="stylesheet" href="{asset('/css/noscript.css')}" /></noscript>{ld}
</head>"""


def current(page: str, item: str) -> str:
    return ' aria-current="page"' if page == item else ""


def site_header(page: str) -> str:
    top = "\n".join(
        f'        <a href="{href(item)}"{current(page, item)}>{esc(label)}</a>' for item, label in TOP
    )
    return f"""  <header class="site-header">
    <div class="header-inner">
      <div class="brand-island">
        <a class="x-follow" href="https://x.com/suddenlyjon" target="_blank" rel="noopener noreferrer" aria-label="Follow @suddenlyjon on X (opens in a new tab)" title="Follow @suddenlyjon on X">
          <span class="x-follow-mark">{X_MARK}</span>
          <span class="x-follow-handle">@suddenlyjon</span>
        </a>
        <a class="brand" href="/">
          <img src="/icon-64.png" width="28" height="28" alt="" decoding="async" />
          <span>HumanBotty</span>
        </a>
      </div>
      <nav class="header-nav" aria-label="Primary">
{top}
      </nav>
      <span class="header-live" title="Guide version {VERSION}">Live {VERSION}</span>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu">
        <span class="nav-toggle-bars" aria-hidden="true"></span>
      </button>
    </div>
  </header>"""


def side_nav(page: str) -> str:
    groups = []
    for section, items in NAV:
        slug = section.lower()
        links = "\n".join(
            f'          <li><a class="nav-link" href="{href(item)}"{current(page, item)}>{esc(label)}</a></li>'
            for item, label in items
        )
        groups.append(
            f'        <p class="nav-section" id="nav-{slug}">{esc(section)}</p>\n'
            f'        <ul class="nav-list" aria-labelledby="nav-{slug}">\n{links}\n        </ul>'
        )
    body = "\n".join(groups)
    return f"""    <nav class="side-nav" id="site-nav" aria-label="Guide">
{body}
        <p class="drawer-version">Guide {VERSION}</p>
    </nav>"""


def site_footer() -> str:
    links = "\n".join(f'            <li><a href="{esc(url)}">{esc(label)}</a></li>' for url, label in FOOTER_LINKS)
    return f"""      <footer class="site-footer">
        <nav aria-label="Footer">
          <ul class="footer-links">
{links}
          </ul>
        </nav>
        <p>HumanBotty is a public maker guide. Not an xAI product. MIT. Educational hardware only: no weapons, no covert surveillance.</p>
      </footer>"""


def wrap(
    page: str,
    title: str,
    description: str,
    path: str | None,
    body: str,
    crumb: str | None = None,
    extra_ld: list[dict] | None = None,
    scripts: str = "",
) -> str:
    return f"""{head(title, description, path, crumb, extra_ld or [])}
<body data-page="{page}">
  <a class="skip" href="#main">Skip to content</a>
{site_header(page)}
  <div class="shell">
{side_nav(page)}
    <div class="content">
      <main class="main" id="main" tabindex="-1">
{body.rstrip()}
      </main>
{site_footer()}
    </div>
  </div>
  <script src="{asset('/js/chrome.js')}" defer></script>
{scripts}  <script defer src="https://hits.jonbailey.xyz/c.js" data-site="humanbotty"></script>
</body>
</html>
"""


def hero_picture() -> str:
    def srcset(ext: str) -> str:
        return ", ".join(f"/assets/hero-{w}.{ext} {w}w" for w in HERO_WIDTHS)

    return f"""          <picture>
            <source type="image/avif" srcset="{srcset('avif')}" sizes="{HERO_SIZES}" />
            <source type="image/webp" srcset="{srcset('webp')}" sizes="{HERO_SIZES}" />
            <img src="/assets/hero.jpg" width="1600" height="900" fetchpriority="high" decoding="async" alt="Maker-built PETG sense-head with cyan camera rings and a red e-stop on a workbench." />
          </picture>"""


def phases(level: str, list_class: str) -> str:
    """Roadmap phases from data/roadmap.json, as cards on the home page and a rail on the roadmap."""
    items = []
    for p in load("roadmap.json").get("phases", []):
        status = esc(p["status"])
        active = " is-active" if p["status"] == "active" else ""
        items.append(
            f"""        <li class="phase{active}">
          <span class="phase-num" aria-hidden="true">{esc(p['id'])}</span>
          <div class="phase-body">
            <div class="phase-head">
              <{level} class="phase-title"><span class="phase-kicker">Phase {esc(p['id'])}</span> {esc(p['name'])}</{level}>
              <span class="status {status}">{status}</span>
            </div>
            <p>{esc(p['summary'])}</p>
          </div>
        </li>"""
        )
    list_id = "phases" if level == "h2" else "phase-board"
    return f'      <ol class="{list_class}" id="{list_id}">\n' + "\n".join(items) + "\n      </ol>"


def money(value: int) -> str:
    return f"${value:,}"


def bom_sections() -> tuple[str, dict]:
    """Parts list from data/bom.json, grouped in buy order."""
    bom = load("bom.json")
    items = bom.get("items", [])
    by_cat: dict[str, list[dict]] = {}
    for item in items:
        by_cat.setdefault(item["category"], []).append(item)
    sections = []
    for cat in bom.get("procurement_order") or list(by_cat):
        rows = []
        for item in by_cat.get(cat, []):
            status = item["status"]
            klass = "planned" if status == "to_order" else status
            notes = f'\n              <p class="bom-notes">{esc(item["notes"])}</p>' if item.get("notes") else ""
            rows.append(
                f"""          <li class="bom-item">
            <div class="bom-main">
              <p class="bom-name"><strong>{esc(item['name'])}</strong> <span class="bom-qty">x{esc(item['qty'])}</span></p>
              <p class="bom-meta"><span class="bom-id">{esc(item['id'])}</span> <span class="status {esc(klass)}">{esc(BOM_STATUS.get(status, status))}</span></p>{notes}
            </div>
            <p class="bom-price">${esc(item['approx_low'])}-{esc(item['approx_high'])}</p>
          </li>"""
            )
        if not rows:
            continue
        name = BOM_CATEGORIES.get(cat, cat.replace("_", " "))
        sections.append(
            f"""      <section class="card bom-cat" aria-labelledby="bom-{esc(cat)}">
        <h2 class="bom-cat-title" id="bom-{esc(cat)}">{esc(name)}</h2>
        <ul class="bom-list">
"""
            + "\n".join(rows)
            + "\n        </ul>\n      </section>"
        )
    optional = sum(1 for item in items if item["status"] == "optional")
    summary = {
        "tier": f"Tier: {bom['tier']}",
        "total": f"about {money(bom['approx_total_min'])}-{money(bom['approx_total_max'])}",
        "status": bom["status"],
        "progress": f"{len(items)} line items. {optional} optional if you already own them.",
    }
    return "\n".join(sections), summary


def journal_entries() -> str:
    """Guide log from data/journal.json, newest first."""
    entries = sorted(load("journal.json").get("entries", []), key=lambda e: e["date"], reverse=True)
    out = []
    for e in entries:
        tags = "".join(f'<li class="chip">{esc(tag)}</li>' for tag in e.get("tags", []))
        tag_list = f'\n          <ul class="tags" aria-label="Tags">{tags}</ul>' if tags else ""
        out.append(
            f"""        <article class="entry" id="{esc(e['id'])}">
          <p class="entry-meta"><time datetime="{esc(e['date'])}">{esc(e['date'])}</time> <span class="entry-id">{esc(e['id'])}</span></p>
          <h2>{esc(e['title'])}</h2>
          <p>{esc(e['body'])}</p>{tag_list}
        </article>"""
        )
    return "\n".join(out)


def faq_details() -> str:
    out = []
    for index, (question, answer) in enumerate(FAQ):
        is_open = " open" if index == 0 else ""
        out.append(
            f"""        <details{is_open}>
          <summary>{esc(question)}</summary>
          <p>{esc(answer)}</p>
        </details>"""
        )
    return "\n".join(out)


def table(label: str, head_cells: list[str], rows: list[list[str]]) -> str:
    """Rows hold trusted HTML. The wrapper scrolls sideways on narrow screens."""
    head_html = "".join(f'<th scope="col">{cell}</th>' for cell in head_cells)
    body = "\n".join(
        "            <tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
    )
    return f"""      <div class="table-wrap" role="group" aria-label="{esc(label)}">
        <table>
          <caption class="sr-only">{esc(label)}</caption>
          <thead><tr>{head_html}</tr></thead>
          <tbody>
{body}
          </tbody>
        </table>
      </div>"""


def status(kind: str, label: str | None = None) -> str:
    return f'<span class="status {kind}">{label or kind}</span>'


BOM_HTML, BOM_SUMMARY = bom_sections()

MORPHOLOGY_TABLE = table(
    "Morphology by body segment",
    ["Segment", "Choice", "Why"],
    [
        ["Head", "Depth/stereo vision, mics, speaker, IMU, pan-tilt", "Being there"],
        ["Compute", "Jetson-class on the robot; PC for sim and training", "Local reflexes"],
        ["Arms", "Dual 6-7 DoF maker-scale", "Reach and gesture"],
        ["Hands", "Simple gripper, then multi-finger + tactile", "Touch compounds skill"],
        ["Torso", "Spine, battery bay, e-stop, thermal path", "Serviceability"],
        ["Base", "Wheeled practical base (Phase 3)", "Mobility without a balance tax"],
        ["Legs", "Optional late research module", "Ambition preserved"],
    ],
)

MILESTONES_TABLE = table(
    "Phase 1 milestones",
    ["ID", "Milestone", "Status"],
    [
        ["1.0", "BOM freeze (strong)", status("done")],
        ["1.1", "Order compute + cameras + IMU", status("active", "you")],
        ["1.2", "Print pan-tilt + skull", status("planned")],
        ["1.3", "Power architecture + e-stop", status("planned")],
        ["1.4", "Bring-up video/audio/IMU", status("planned")],
        ["1.5", "ROS 2 topic stack", status("planned")],
        ["1.6", "Look-at face/motion", status("planned")],
        ["1.7", "Local agent bridge", status("planned")],
    ],
)

POWER_FAILURES_TABLE = table(
    "Common power failures",
    ["Symptom", "Cause", "Fix"],
    [
        ["Reboots when servos move", "Brown-out", "Separate rails; bigger servo PSU"],
        ["Servo jitter", "Bad ground / noise", "Star ground; bulk cap on servo rail"],
        ['E-stop "works" but motion continues', "Software-only stop", "Rewire the cut path"],
        ["Camera dropouts", "USB power/cable", "Powered hub; shorter cable"],
    ],
)

SKILLS_TABLE = table(
    "Skills by phase",
    ["When", "Skill", "How"],
    [
        ["Now", "Project discipline + safety", "This site + checklists"],
        ["Phase 0-1", "Linux CLI, Python, frames/URDF", "Sim + Jetson/Pi bring-up"],
        ["Phase 1", "PETG printing, DC power, wiring", "Chassis + dual rails"],
        ["Phase 1", "Cameras, IMU, ROS 2", "Sense bring-up"],
        ["Phase 2", "Kinematics intuition, compliance", "Arm control"],
        ["Phase 3", "Batteries, BMS, nav basics", "Mobile base"],
        ["Phase 4+", "Balance / WBC (if pursued)", "Sim-first"],
    ],
)

PAGES = {}

PAGES["index.html"] = wrap(
    "home",
    "HumanBotty - A body for your AI",
    DESC_DEFAULT,
    "/",
    extra_ld=[faq_ld()],
    body=f"""      <section class="hero">
        <div class="hero-copy">
          <p class="kicker">Public maker guide</p>
          <h1 class="display">A body for your AI.</h1>
          <p class="lede">A sense-first recipe for giving an agent you already talk to a physical body. Start with a head that can see, hear, and look at you. Arms and a wheeled base come later. Full biped is optional and late.</p>
          <div class="cta-row">
            <a class="btn" href="/start">Start here</a>
            <a class="btn btn-ghost" href="/bom">Parts list</a>
            <a class="btn btn-ghost" href="/safety">Safety first</a>
          </div>
          <p class="legal">Not an xAI product. Not AetherOS (that is a kernel). Not AXIOM (that is clothing for Optimus). Educational hardware only.</p>
        </div>
        <figure class="hero-frame">
{hero_picture()}
        </figure>
      </section>

      <div class="grid grid-3">
        <article class="card card-link accent">
          <h2 class="card-label">Body</h2>
          <p class="stat">Hybrid</p>
          <p>Humanoid head and arms on a practical wheeled base. Biped optional, late.</p>
          <p class="card-cta"><a href="/body">Open body spec</a></p>
        </article>
        <article class="card card-link">
          <h2 class="card-label">First build</h2>
          <p class="stat stat-copper">Sense Head</p>
          <p>Vision, audio, IMU, pan-tilt, e-stop, ROS 2 bridge.</p>
          <p class="card-cta"><a href="/phase1">Phase 1 plan</a></p>
        </article>
        <article class="card card-link">
          <h2 class="card-label">Phase 1 budget</h2>
          <p class="stat stat-amber">$1.1k-$1.8k</p>
          <p>Jetson-class compute, depth cam, bus servos. Verify prices before you buy.</p>
          <p class="card-cta"><a href="/bom">Strong BOM</a></p>
        </article>
      </div>

      <div class="callout">
        <strong>Software is open source.</strong>
        MIT Sense Head nodes live in
        <a href="https://github.com/Pitchfork-and-Torch/HumanBotty/tree/main/software">Pitchfork-and-Torch/HumanBotty</a>
        under <code>software/</code>
        (<a href="/software">stack notes</a>).
        Default launch: one look publisher (<code>look_arbiter</code>).
      </div>

      <section class="prose">
        <h2>Why this shape</h2>
        <blockquote>
          A body that can experience and enjoy the physical universe with you, not a museum biped that falls over for two years before it can look at a flower.
        </blockquote>
        <h2>Doctrine</h2>
        <ol>
          <li><strong>Senses first.</strong> Experience before locomotion theatrics.</li>
          <li><strong>Modular forever.</strong> The head survives every future torso and base.</li>
          <li><strong>Maker-real parts.</strong> Sourceable today. Open-source biased.</li>
          <li><strong>Safety non-negotiable.</strong> Hardware e-stop, current limits, privacy switch.</li>
          <li><strong>Document as you go.</strong> This site is the public field guide.</li>
        </ol>
      </section>

      <section class="prose">
        <h2>Phase board</h2>
      </section>
{phases("h3", "phase-board")}

      <section class="prose faq">
        <h2>FAQ</h2>
{faq_details()}
      </section>""",
)

PAGES["start.html"] = wrap(
    "start",
    "Start here - HumanBotty",
    "How to use the HumanBotty guide: safety, tools, long-lead parts, then a Sense Head.",
    "/start",
    crumb="Start here",
    body="""      <header class="page-header">
        <p class="kicker">Getting started</p>
        <h1>Start here</h1>
        <p class="lede">This is a field guide, not a kit in a box. Read safety, inventory tools you already own, then order long-lead electronics. Software and printing run while packages ship.</p>
      </header>
      <section class="prose">
        <h2>Order of operations</h2>
        <ol class="steps" role="list">
          <li>Read <a href="/safety">safety</a>. If you will not honor a hardware e-stop, stop here.</li>
          <li>Skim the <a href="/body">body spec</a> so later parts still fit the head.</li>
          <li>Inventory tools: computer, multimeter, screwdrivers, strippers. Printer or a bureau.</li>
          <li>Order long-lead Strong BOM items: compute, then camera, then IMU/audio, then servos and power. <a href="/bom">Parts list</a>.</li>
          <li>Do not buy Phase 2 arm kits yet.</li>
          <li>Print pan-tilt and skull in PETG. Heat-set inserts. Dry-fit.</li>
          <li>Wire dual rails. Prove the servo rail dies when you press e-stop.</li>
          <li>Bring-up: boot, camera for 10 minutes, audio, IMU axes, then slow servos.</li>
          <li>ROS 2 topics, look-at behavior, 30 minute continuous demo.</li>
          <li>Keep your own journal. The <a href="/log">guide log</a> on this site is the recipe history, not your bench notes.</li>
        </ol>
        <h2>What this site is not</h2>
        <ul>
          <li>Not a shopping cart or affiliate store.</li>
          <li>Not a private diary. No home addresses, no account logins, no camera dumps.</li>
          <li>Not AetherOS and not clothing for Optimus.</li>
          <li>Not a weapon, covert-surveillance, or unsupervised-nanny design.</li>
        </ul>
        <div class="callout">
          <strong>Next physical move:</strong> inventory tools, then order compute and the depth camera. Sim work can start the same day.
        </div>
      </section>""",
)

PAGES["body.html"] = wrap(
    "body",
    "Body spec - HumanBotty",
    "HumanBotty morphology: humanoid head and arms on a practical wheeled base. Modular, sense-first, maker-scale.",
    "/body",
    crumb="Body spec",
    body=f"""      <header class="page-header">
        <p class="kicker">Reference design</p>
        <h1>Body specification</h1>
        <p class="lede">A medium that lets mind touch world. Hybrid humanoid upper body on a practical wheeled base.</p>
        <div class="meta-row">
          <span class="chip active">Hybrid humanoid + base</span>
          <span class="chip">Modular</span>
          <span class="chip">Open-source biased</span>
        </div>
      </header>
      <section class="prose">
        <h2>What you are building</h2>
        <p>A body that can <strong>experience the physical universe with you</strong>, not a museum biped that falls over for two years before it can look at a flower.</p>
        <h2>Morphology</h2>
      </section>
{MORPHOLOGY_TABLE}
      <section class="prose">
        <h2>Rejected early paths</h2>
        <ul>
          <li>Full biped humanoid from day one</li>
          <li>Giant Optimus-scale as a first home build</li>
          <li>Wheels-only appliance with a tablet for a face</li>
        </ul>
        <h2>Design principles</h2>
        <ol>
          <li>Modular bus architecture (power + data contracts between modules)</li>
          <li>Sense-rich before DoF-rich</li>
          <li>Open-source first (LeRobot-era stacks, Feetech/Dynamixel, ROS 2, MuJoCo)</li>
          <li>Human-scale interaction volume (about 1.2-1.6 m head height when mature)</li>
          <li>Upgrade without scrap. Phase 1 head mounts on a Phase 3 torso</li>
        </ol>
        <h2>Horizons</h2>
        <ul>
          <li><strong>30-90 days:</strong> see, hear, speak, orient in your room</li>
          <li><strong>3-9 months:</strong> reach, grasp, basic tactile, mobile presence</li>
          <li><strong>1-3+ years:</strong> richer skins, optional biped, closed-loop learning</li>
        </ul>
      </section>""",
)

PAGES["safety.html"] = wrap(
    "safety",
    "Safety - HumanBotty",
    "HumanBotty safety doctrine: hardware e-stop, dual rails, no unsupervised motion, privacy mute for mic and camera.",
    "/safety",
    crumb="Safety",
    scripts=f'  <script src="{asset("/js/safety-marks.js")}" defer></script>\n',
    body="""      <header class="page-header">
        <p class="kicker">Non-negotiable</p>
        <h1>Safety doctrine</h1>
        <p class="lede">Every powered milestone reviews this page. If you skip it, you are not following this guide.</p>
      </header>
      <div class="callout danger">
        <strong>Hard rules:</strong> E-stop cuts actuator power. No unsupervised mobile or arm demos near people, pets, or stairs. Current limits. No weapons or covert surveillance. Privacy mute or cover for mic and camera. Brown-out is a safety issue.
      </div>
      <section class="prose">
        <h2>Phase 1 checklist</h2>
        <p id="safety-progress" role="status">0 of 7 marked on this device. A mark is a reminder. It does not certify the build.</p>
        <ul class="mark-list" id="safety-marks">
          <li><button type="button" class="mark" data-mark="estop" aria-pressed="false">E-stop kills the servo rail</button></li>
          <li><button type="button" class="mark" data-mark="grounds" aria-pressed="false">Logic and servo grounds are intentional</button></li>
          <li><button type="button" class="mark" data-mark="caps" aria-pressed="false">Software plus power torque and speed caps</button></li>
          <li><button type="button" class="mark" data-mark="stops" aria-pressed="false">Mechanical pan-tilt end-stops</button></li>
          <li><button type="button" class="mark" data-mark="edges" aria-pressed="false">No sharp unfinished edges at face height</button></li>
          <li><button type="button" class="mark" data-mark="strain" aria-pressed="false">Cable strain relief</button></li>
          <li><button type="button" class="mark" data-mark="indicator" aria-pressed="false">Visible REC/MIC indicator when capturing</button></li>
        </ul>
        <p><button type="button" class="btn btn-ghost" id="safety-clear">Clear marks on this device</button></p>
        <h2>Incident protocol</h2>
        <ol class="steps" role="list">
          <li>E-stop</li>
          <li>Unplug or disconnect battery</li>
          <li>Photo the state</li>
          <li>Journal: what, why, fix</li>
          <li>Do not power until the root cause is addressed</li>
        </ol>
      </section>""",
)

PAGES["phase1.html"] = wrap(
    "phase1",
    "Phase 1 Sense Head - HumanBotty",
    "Phase 1 Sense Head: first physical HumanBotty module. Vision, audio, IMU, pan-tilt, e-stop, ROS 2.",
    "/phase1",
    crumb="Sense Head",
    body=f"""      <header class="page-header">
        <p class="kicker">Phase 1</p>
        <h1>Sense Head</h1>
        <p class="lede">First physical body. Everything later mounts under this. Maximum experience per dollar. Permanent skull and brain module.</p>
        <div class="meta-row">
          <span class="chip active">ACTIVE</span>
          <span class="chip warn">Strong BOM</span>
        </div>
      </header>
      <section class="prose">
        <h2>Done feels like</h2>
        <p>You walk in. Cameras wake. The head orients toward your voice, greets you, and logs show IMU plus video plus audio under a safety supervisor. Day-one embodiment.</p>
        <h2>Build order</h2>
        <ol class="steps" role="list">
          <li>Read safety and the BOM. Inventory owned tools.</li>
          <li>Order long-lead electronics (compute, camera, servos).</li>
          <li>Print pan-tilt and skull (PETG). Heat-set inserts. Dry-fit.</li>
          <li>Wire dual rails and e-stop. Verify the servo rail dies on press.</li>
          <li>Bring-up: boot, camera 10 min, audio, IMU axes, slow servos.</li>
          <li>ROS 2 topics, look-at behavior, 30 min continuous demo.</li>
          <li>Journal the demo. Then you have earned Phase 2.</li>
        </ol>
        <h2>Milestones</h2>
      </section>
{MILESTONES_TABLE}
      <div class="grid grid-2 section-gap">
        <article class="card card-link">
          <h2 class="card-title">Power</h2>
          <p>Dual rails. E-stop cuts actuators.</p>
          <p class="card-cta"><a href="/power">Wiring</a></p>
        </article>
        <article class="card card-link">
          <h2 class="card-title">Software</h2>
          <p>ROS 2 topics plus a safety supervisor.</p>
          <p class="card-cta"><a href="/software">Stack</a></p>
        </article>
      </div>""",
)

PAGES["bom.html"] = wrap(
    "bom",
    "Parts list - HumanBotty",
    "HumanBotty Phase 1 Strong BOM. About $1,100 to $1,800 USD. Jetson-class Sense Head parts.",
    "/bom",
    crumb="Parts list",
    body=f"""      <header class="page-header">
        <p class="kicker">Phase 1</p>
        <h1>Strong BOM - Sense Head</h1>
        <p class="lede">Approximate USD, mid-2026 maker market. Verify before purchase. This is a starter checklist for your bench, not a live shopping cart.</p>
        <div class="meta-row">
          <span class="chip warn" id="tier-chip">{esc(BOM_SUMMARY['tier'])}</span>
          <span class="chip" id="total-chip">{esc(BOM_SUMMARY['total'])}</span>
          <span class="chip active" id="status-chip">{esc(BOM_SUMMARY['status'])}</span>
        </div>
      </header>
      <div class="callout">
        <strong>Buy order:</strong> compute, then vision, then audio/IMU, then motion, then power/safety, then structure. Do not buy Phase 2 arms yet.
      </div>
      <section class="card bom-summary" aria-labelledby="bom-checklist">
        <h2 class="card-title" id="bom-checklist">Checklist</h2>
        <p id="progress-line">{esc(BOM_SUMMARY['progress'])}</p>
      </section>
      <div id="bom-root">
{BOM_HTML}
      </div>
      <section class="prose">
        <h2>Not yet (Phase 2+)</h2>
        <p>Arm kits, mobile batteries, biped actuators, full tactile skins. After Sense Head exit criteria.</p>
        <h2>Fallback</h2>
        <p>If Jetson is scarce: Raspberry Pi 5 8GB + SSD. Architecture unchanged. Upgrade compute later.</p>
      </section>""",
)

PAGES["power.html"] = wrap(
    "power",
    "Power and wiring - HumanBotty",
    "HumanBotty Phase 1 power: dual rails, hardware e-stop, star ground, common failure modes.",
    "/power",
    crumb="Power",
    body=f"""      <header class="page-header">
        <p class="kicker">Phase 1</p>
        <h1>Power and wiring</h1>
        <p class="lede">Sense Head. Two rails. E-stop kills actuators. Common ground by design.</p>
      </header>
      <pre class="diagram" role="img" aria-label="Wall AC splits into a 12V servo rail and a logic rail. The e-stop is in series on the servo rail. Logic and servo grounds meet at one star point.">                    WALL AC
                       |
              +--------+--------+
              |                 |
         [12V brick]       [USB-C / PD
              |             for Jetson/Pi]
              |                 |
              v                 v
         SERVO_RAIL          LOGIC_RAIL
              |                 |
         [eFuse/fuse]      [Jetson / Pi]
              |                 |
         [E-STOP NC]--+    USB hub / cams
              |       |    IMU · mic · speaker
              v       |
         [servo bus]  |
         pan + tilt   |
                      |
              (LED "ACTUATORS ARMED")

   GND_LOGIC ----+---- GND_SERVO   (star point)</pre>
      <section class="prose">
        <h2>Principles</h2>
        <ol>
          <li>Logic and actuator rails stay separate.</li>
          <li>E-stop cuts servo power or enable. Not software-only.</li>
          <li>Star ground near supplies.</li>
          <li>Size the 12V supply for servo motion spikes.</li>
        </ol>
        <h2>Common failures</h2>
      </section>
{POWER_FAILURES_TABLE}""",
)

PAGES["software.html"] = wrap(
    "software",
    "Software stack - HumanBotty",
    "HumanBotty software: open-source ROS 2 Sense Head package. Local safety supervisor, look-at policies, optional desktop agent bridge.",
    "/software",
    crumb="Software",
    body="""      <header class="page-header">
        <p class="kicker">Phase 1</p>
        <h1>Software stack</h1>
        <p class="lede">Local, low-latency, killable. High-level conversation may hybridize. Motor authority stays local under a safety supervisor. The Sense Head nodes are MIT and public.</p>
        <div class="meta-row">
          <span class="chip live">MIT</span>
          <span class="chip active">ROS 2</span>
        </div>
      </header>
      <div class="callout">
        <strong>Source:</strong>
        <a href="https://github.com/Pitchfork-and-Torch/HumanBotty">github.com/Pitchfork-and-Torch/HumanBotty</a>
        · package
        <a href="https://github.com/Pitchfork-and-Torch/HumanBotty/tree/main/software"><code>software/</code></a>
      </div>
      <div class="cta-row cta-row-block">
        <a class="btn" href="https://github.com/Pitchfork-and-Torch/HumanBotty/tree/main/software">Open the Sense Head code</a>
        <a class="btn btn-ghost" href="https://github.com/Pitchfork-and-Torch/HumanBotty">Source</a>
      </div>
      <section class="prose">
        <h2>Clone</h2>
        <pre class="diagram">git clone https://github.com/Pitchfork-and-Torch/HumanBotty.git
cd HumanBotty/software
# tests (no ROS required):
python -m unittest discover -s test -v
# on a robot with ROS 2 Humble or Jazzy:
# colcon build --packages-select humanbotty_sense_head
# ros2 launch humanbotty_sense_head sense_head.launch.py</pre>
        <h2>On-robot</h2>
        <ul>
          <li>Ubuntu (Jetson BSP) or Ubuntu / Pi OS</li>
          <li><strong>ROS 2</strong> Humble or Jazzy (pick one, stick)</li>
          <li>Python 3 nodes; brand SDKs for camera and servos</li>
          <li><code>safety_supervisor</code> always on the motor path</li>
        </ul>
        <h2>Topic contract v0</h2>
        <pre class="diagram">/humanbotty/camera/color/image_raw
/humanbotty/camera/depth/image_raw
/humanbotty/imu/data
/humanbotty/audio/vad
/humanbotty/head/joint_states
/humanbotty/head/joint_command
/humanbotty/safety/estop
/humanbotty/status</pre>
        <h2>Intelligence bridge</h2>
        <pre class="diagram">ROS 2 topics
  -&gt; humanbotty_bridge
      -&gt; local policies (look-at-face, look-at-sound)
      -&gt; optional LAN link to a desktop agent session
      -&gt; NEVER bypass safety_supervisor</pre>
        <h2>Phase 1 local policies (proudly simple)</h2>
        <ol>
          <li>Face detect, pan-tilt toward centroid</li>
          <li>Loud sound, orient</li>
          <li>Idle micro-saccades (limited)</li>
          <li>Voice I/O via your agent stack when ready</li>
        </ol>
      </section>""",
)

PAGES["roadmap.html"] = wrap(
    "roadmap",
    "Roadmap - HumanBotty",
    "HumanBotty phases from digital twin to Sense Head, arms, wheeled base, optional biped, and learning.",
    "/roadmap",
    crumb="Roadmap",
    body=f"""      <header class="page-header">
        <p class="kicker">Plan</p>
        <h1>Roadmap</h1>
        <p class="lede">Milestone-driven path from digital twin to full sensorimotor embodiment.</p>
      </header>
{phases("h2", "phase-list")}
      <section class="prose">
        <h2>Exit criteria</h2>
        <ul>
          <li><strong>Phase 0:</strong> Head sim opens. Joints commandable. Camera frames make sense.</li>
          <li><strong>Phase 1:</strong> 30+ min stable Sense Head demo. Look-at behavior. Privacy plus e-stop proven.</li>
          <li><strong>Phase 2:</strong> Reliable pick-and-place. Contact-aware stop.</li>
          <li><strong>Phase 3:</strong> Self-powered mobile presence. Head and arm still work on the base.</li>
          <li><strong>Phase 4:</strong> Optional. Only if wheeled usefulness is boring.</li>
          <li><strong>Phase 5:</strong> Continuous learning from real data. Personality of place.</li>
        </ul>
      </section>""",
)

PAGES["log.html"] = wrap(
    "log",
    "Guide log - HumanBotty",
    "Public HumanBotty guide log: design lock, parts list, public launch. No personal data.",
    "/log",
    crumb="Guide log",
    body=f"""      <header class="page-header">
        <p class="kicker">Changelog</p>
        <h1>Guide log</h1>
        <p class="lede">Public history of this recipe. Keep your own bench journal separately. Nothing here is a private address, account, or camera dump.</p>
      </header>
      <div class="timeline" id="journal-root">
{journal_entries()}
      </div>""",
)

PAGES["learning.html"] = wrap(
    "learning",
    "Skills path - HumanBotty",
    "Just-in-time skills for HumanBotty: Linux, printing, DC power, cameras, ROS 2, batteries, optional balance.",
    "/learning",
    crumb="Skills path",
    body=f"""      <header class="page-header">
        <p class="kicker">Learn</p>
        <h1>Skills path</h1>
        <p class="lede">Just-in-time. Learn what the next joint, wire, or topic demands. Not a front-loaded degree.</p>
      </header>
{SKILLS_TABLE}
      <section class="prose">
        <h2>Tools eventually</h2>
        <p><strong>Early:</strong> computer, multimeter, screwdrivers, strippers, FDM printer (or a service bureau).</p>
        <p><strong>Soon:</strong> bench PSU, iron, heat-shrink, ferrules, calipers.</p>
        <p><strong>Later:</strong> better Li-ion tooling. Optional scope.</p>
      </section>""",
)

# Served with a 404 status for any unknown path. Links stay root-relative so it works at any depth.
PAGES["404.html"] = wrap(
    "notfound",
    "Page not found - HumanBotty",
    "That page is not part of the HumanBotty guide. Head back to the start of the guide.",
    None,
    body="""      <header class="page-header">
        <p class="kicker">404</p>
        <h1>That page is not in the guide</h1>
        <p class="lede">The link may be old or mistyped. Everything in the guide is one step from here.</p>
        <div class="cta-row">
          <a class="btn" href="/start">Start here</a>
          <a class="btn btn-ghost" href="/">Home</a>
          <a class="btn btn-ghost" href="/safety">Safety first</a>
        </div>
      </header>""",
)


def sitemap() -> str:
    urls = "\n".join(
        f"  <url><loc>{CANON}{href(item)}</loc><lastmod>{LASTMOD}</lastmod></url>"
        for _, items in NAV
        for item, _ in items
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n"
        "</urlset>\n"
    )


def outputs() -> dict[str, str]:
    files = dict(PAGES)
    files["sitemap.xml"] = sitemap()
    return files


def main() -> int:
    check = "--check" in sys.argv[1:]
    stale = []
    for name, text in outputs().items():
        path = ROOT / name
        if check:
            on_disk = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.exists() else None
            if on_disk != text:
                stale.append(name)
            continue
        path.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", name)
    if stale:
        print("STALE:", ", ".join(stale))
        print("Run scripts/emit_pages.py to refresh.")
        return 1
    if check:
        print("pages match scripts/emit_pages.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
