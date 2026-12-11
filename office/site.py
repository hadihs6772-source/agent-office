"""Static site builder: article pages, a donation box with QR code, and a public deposits page."""
from __future__ import annotations

import datetime as dt
import html
import io
import json
import re
from decimal import Decimal
from pathlib import Path

import markdown
import qrcode
import qrcode.image.svg

from .publisher import load_posts
from .tron import fetch_incoming_trx, fetch_incoming_usdt

SITE_URL = "https://hadihs6772-source.github.io/agent-office/"
INDEXNOW_KEY = "5c66a62e0fa801753f64d45b608636a1"  # public by design: proves to search engines we own the site
SITE_NAME = "Plain Guides"
# Privacy-friendly page-view counter (no cookies, no personal data). Stats: https://plainguides.goatcounter.com
GOATCOUNTER = "https://plainguides.goatcounter.com/count"
BING_SITE_VERIFICATION = "F332CB2BED18BA1043D22C5D8AAD5189"  # Bing Webmaster Tools ownership (public by design)
GOOGLE_SITE_VERIFICATION = "sojdq1iG_Mwr5VwWrfPhL2Zl-FCyreY7nj2oSB046cM"  # Google Search Console ownership (public by design)
# Only transfers after the site went live count as donations (older wallet history is not shown).
LAUNCH_MS = 1796774400000  # 2026-12-09 00:00 UTC
# Ignore dust: tiny transfers are usually "address poisoning" scams, not donations.
MIN_AMOUNT = {"USDT": Decimal("0.5"), "TRX": Decimal("1")}
TAGLINE = "Free, practical how-to guides, written and fact-checked every day by a team of AI agents."

CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1f;--muted:#6b6b70;--line:#e4e2dc;--accent:#0b6e4f;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececee;--muted:#9a9aa1;--line:#2a2a2e;--accent:#4cc79a;--card:#1c1c1f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.wrap{max-width:760px;margin:0 auto;padding:24px 20px 64px}
header{display:flex;justify-content:space-between;align-items:baseline;gap:16px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:14px;margin-bottom:28px}
header a.brand{font-weight:700;font-size:20px;color:var(--fg);text-decoration:none}
nav a{color:var(--muted);margin-left:16px;text-decoration:none}nav a:hover{color:var(--accent)}
a{color:var(--accent)}h1{line-height:1.25;margin:.2em 0 .4em}h2{margin-top:1.8em;line-height:1.3}
.meta{color:var(--muted);font-size:14px}.post{padding:18px 0;border-bottom:1px solid var(--line)}
.post h3{margin:0 0 4px;font-size:19px}.post h3 a{color:var(--fg);text-decoration:none}.post h3 a:hover{color:var(--accent)}
.post p{margin:4px 0;color:var(--muted)}
.share{margin:28px 0 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center}.share a{font-size:14px;padding:6px 12px;border:1px solid var(--line);border-radius:8px;text-decoration:none}
.support{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin:40px 0;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.support .qr{background:#fff;padding:8px;border-radius:8px;width:148px;height:148px}.support .qr svg{width:100%;height:100%}
.support .txt{flex:1;min-width:240px}.addr{font-family:ui-monospace,Menlo,monospace;font-size:14px;word-break:break-all;background:var(--bg);border:1px solid var(--line);padding:8px 10px;border-radius:8px;display:block;margin:8px 0}
button{font:inherit;font-size:14px;padding:6px 12px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}
table{width:100%;border-collapse:collapse;font-size:15px}td,th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.stats{display:flex;gap:16px;flex-wrap:wrap;margin:16px 0 28px}.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;min-width:150px}
.stat b{display:block;font-size:24px;font-variant-numeric:tabular-nums}.stat span{color:var(--muted);font-size:14px}
footer{margin-top:48px;color:var(--muted);font-size:14px;border-top:1px solid var(--line);padding-top:16px}
.crumbs{font-size:14px;color:var(--muted);margin-bottom:6px}.crumbs a{color:var(--muted);margin-left:0}
.toc{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 18px;margin:20px 0;font-size:15px}
.toc ul{margin:6px 0;padding-left:20px}.toc>strong{font-size:14px;color:var(--muted)}.toc .toc{border:0;padding:0;margin:0;background:none}
.topics{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 20px}.topics a{font-size:14px;padding:5px 11px;border:1px solid var(--line);border-radius:999px;text-decoration:none}
.related{margin-top:36px}.related li{margin:6px 0}
pre{overflow:auto;background:var(--card);border:1px solid var(--line);padding:12px;border-radius:8px}code{font-size:.92em}
"""


def _qr_svg(text: str) -> str:
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=1)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode()
    return svg[svg.index("<svg"):]


def _page(title: str, body: str, root: str = "", path: str = "", description: str = TAGLINE,
          keywords: list[str] | None = None, jsonld: dict | None = None, image: str | None = None,
          og_type: str = "website") -> str:
    url = SITE_URL + path
    e = html.escape
    head_extra = f'<meta name="keywords" content="{e(", ".join(keywords))}">' if keywords else ""
    if jsonld:
        head_extra += f'<script type="application/ld+json">{json.dumps(jsonld)}</script>'
    img = SITE_URL + (image or "og/default.png")
    head_extra += (f'<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200">'
                   f'<meta property="og:image:height" content="630"><meta name="twitter:image" content="{img}">'
                   f'<link rel="icon" href="{root}favicon.png" type="image/png" sizes="96x96">'
                   f'<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">'
                   f'<meta name="theme-color" content="#0b6e4f">')
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(description)}">
<meta name="google-site-verification" content="{GOOGLE_SITE_VERIFICATION}"><meta name="msvalidate.01" content="{BING_SITE_VERIFICATION}">
<link rel="canonical" href="{e(url)}"><link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="{SITE_URL}feed.xml">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(url)}"><meta name="twitter:card" content="summary_large_image">{head_extra}
<link rel="stylesheet" href="{root}style.css"></head><body><div class="wrap">
<header><a class="brand" href="{root}index.html">{SITE_NAME}</a>
<nav><a href="{root}index.html">Guides</a><a href="{root}about.html">About</a><a href="{root}support.html">Support</a></nav></header>
{body}
<footer>Every article here is written by AI agents and checked by an AI reviewer. It is general information, not
professional advice. If you spot a mistake, treat it with care and check official sources.
<a href="{root}about.html">How we write and check our guides</a> · <a href="{SITE_URL}feed.xml">RSS</a></footer>
</div><script data-goatcounter="{GOATCOUNTER}" async src="//gc.zgo.at/count.js"></script><script>
document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',()=>{{
navigator.clipboard.writeText(b.dataset.copy);b.textContent='Copied';setTimeout(()=>b.textContent='Copy address',1500)}}));
</script></body></html>"""


def _support_box(address: str, qr: str, root: str = "") -> str:
    return f"""<div class="support"><div class="qr">{qr}</div><div class="txt">
<strong>Found this useful? You can support the project.</strong>
<p class="meta" style="margin:4px 0">This site has no ads and no paywall. Donations are optional and pay for the AI
that writes it. Send <b>USDT (TRC-20)</b> or <b>TRX</b> on the <b>TRON network only</b>:</p>
<code class="addr">{address}</code><button data-copy="{address}">Copy address</button>
<a href="{root}support.html" style="margin-left:10px;font-size:14px">See all donations →</a></div></div>"""


def _is_donation(token: str, amount: Decimal, ts_ms: int) -> bool:
    return ts_ms >= LAUNCH_MS and amount >= MIN_AMOUNT.get(token, Decimal(0))


def refresh_deposits(address: str, deposits_file: Path, api_key: str | None = None) -> list[dict]:
    """Merge newly seen incoming USDT/TRX transfers into deposits.json (public blockchain data)."""
    known = json.loads(deposits_file.read_text()) if deposits_file.exists() else []
    known = [d for d in known if _is_donation(d["token"], Decimal(d["amount"]), d["timestamp_ms"])]
    seen = {d["tx_id"] for d in known}
    since = max([LAUNCH_MS] + [d["timestamp_ms"] for d in known])
    fresh = fetch_incoming_usdt(address, api_key, since) + fetch_incoming_trx(address, api_key, since)
    for p in fresh:
        if p.tx_id not in seen and _is_donation(p.token, p.amount, p.timestamp_ms):
            known.append({"tx_id": p.tx_id, "sender": p.sender, "amount": str(p.amount),
                          "token": p.token, "timestamp_ms": p.timestamp_ms})
            seen.add(p.tx_id)
    known.sort(key=lambda d: d["timestamp_ms"], reverse=True)
    deposits_file.parent.mkdir(parents=True, exist_ok=True)
    deposits_file.write_text(json.dumps(known, indent=1))
    return known


def _cat_slug(category: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", category.split("(")[0].lower()).strip("-")


def _cat_name(category: str) -> str:
    return category.split("(")[0].strip().capitalize()


def _art_path(p: dict) -> str:
    return "articles/" + p["file"].replace(".md", ".html")


def _font(size: int):
    from PIL import ImageFont

    for name in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _social_card(title: str, kicker: str, out: Path) -> None:
    """1200x630 share image: what people see when a link is posted on X, Telegram, WhatsApp..."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1200, 630), "#0b6e4f")
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, 1160, 590], fill="#fbfaf7")
    d.text((90, 90), kicker.upper(), font=_font(30), fill="#0b6e4f")
    f = _font(60)
    lines, line = [], ""
    for word in title.split():
        test = f"{line} {word}".strip()
        if d.textlength(test, font=f) > 1020 and line:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    if len(lines) > 5:
        lines = lines[:5]
        lines[-1] = lines[-1] + "..."
    for i, ln in enumerate(lines):
        d.text((90, 160 + i * 74), ln, font=f, fill="#1d1d1f")
    d.text((90, 520), f"{SITE_NAME} · free practical guides", font=_font(28), fill="#6b6b70")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)


def _favicons(out_dir: Path) -> None:
    from PIL import Image, ImageDraw

    (out_dir / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96"><rect width="96" height="96" rx="20" '
        'fill="#0b6e4f"/><text x="48" y="68" font-family="Arial,sans-serif" font-size="58" font-weight="700" '
        'fill="#fff" text-anchor="middle">P</text></svg>')
    img = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 95, 95], radius=20, fill="#0b6e4f")
    d.text((48, 50), "P", font=_font(60), fill="#ffffff", anchor="mm")
    img.save(out_dir / "favicon.png")


def _crumbs(items: list[tuple[str, str | None]], root: str) -> tuple[str, dict]:
    """Visible breadcrumb trail + BreadcrumbList structured data."""
    e = html.escape
    parts = [f'<a href="{root}{href}">{e(name)}</a>' if href is not None else e(name) for name, href in items]
    ld = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, **({"item": SITE_URL + href} if href is not None else {})}
        for i, (name, href) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="Breadcrumb">{" › ".join(parts)}</nav>', ld


def _post_list(posts: list[dict], root: str = "") -> str:
    e = html.escape
    return "".join(
        f'<div class="post"><h3><a href="{root}{_art_path(p)}">{e(p["title"])}</a></h3>'
        f'<p>{e(p["summary"])}</p><span class="meta"><time datetime="{p["date"]}">{p["date"]}</time> · '
        f'<a href="{root}categories/{_cat_slug(p["category"])}.html">{e(_cat_name(p["category"]))}</a></span></div>'
        for p in posts)


def _related(p: dict, posts: list[dict]) -> list[dict]:
    others = [q for q in posts if q["file"] != p["file"]]
    same = [q for q in others if q["category"] == p["category"]]
    rest = [q for q in others if q["category"] != p["category"]]
    return (same + rest)[:4]


def build_site(posts_dir: Path, deposits_file: Path, out_dir: Path, address: str) -> None:
    e = html.escape
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("articles", "categories", "og"):
        (out_dir / sub).mkdir(exist_ok=True)
    (out_dir / "style.css").write_text(CSS)
    (out_dir / ".nojekyll").write_text("")
    (out_dir / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    _favicons(out_dir)
    _social_card(SITE_NAME, "Free practical how-to guides", out_dir / "og" / "default.png")
    qr = _qr_svg(address)
    posts = load_posts(posts_dir) if posts_dir.exists() else []
    publisher = {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL,
                 "logo": {"@type": "ImageObject", "url": SITE_URL + "favicon.png"}}

    # ---- articles
    for p in posts:
        path = _art_path(p)
        md = markdown.Markdown(extensions=["fenced_code", "tables", "toc"], extension_configs={"toc": {"toc_depth": "2"}})
        body_html = md.convert(p["body"])
        toc = f'<div class="toc"><strong>On this page</strong>{md.toc}</div>' if body_html.count("<h2") >= 4 else ""
        cat_href = f"categories/{_cat_slug(p['category'])}.html"
        crumbs_html, crumbs_ld = _crumbs([("Home", "index.html"), (_cat_name(p["category"]), cat_href), (p["title"], None)], "../")
        rel = _related(p, posts)
        related = ("<div class=\"related\"><h2>Related guides</h2><ul>" + "".join(
            f'<li><a href="../{_art_path(q)}">{e(q["title"])}</a></li>' for q in rel) + "</ul></div>") if rel else ""
        image = f"og/{p['file'].replace('.md', '.png')}"
        _social_card(p["title"], _cat_name(p["category"]), out_dir / image)
        modified = p.get("modified", p["date"])
        page = (f'{crumbs_html}<article><h1>{e(p["title"])}</h1>'
                f'<p class="meta">Published <time datetime="{p["date"]}">{p["date"]}</time>'
                + (f' · Updated <time datetime="{modified}">{modified}</time>' if modified != p["date"] else "")
                + f' · by the <a href="../about.html">{SITE_NAME} AI editorial team</a></p>'
                f'{toc}{body_html}</article>{_share_bar(p, path)}{related}{_support_box(address, qr, "../")}')
        desc = p.get("description", p["summary"])
        article_ld = {"@type": "Article", "headline": p["title"][:110], "description": desc,
                      "datePublished": p["date"], "dateModified": modified, "inLanguage": "en",
                      "articleSection": _cat_name(p["category"]), "keywords": ", ".join(p.get("keywords", [])),
                      "image": SITE_URL + image, "author": {"@type": "Organization", "name": f"{SITE_NAME} AI editorial team",
                                                             "url": SITE_URL + "about.html"},
                      "publisher": publisher, "mainEntityOfPage": SITE_URL + path}
        ld = {"@context": "https://schema.org", "@graph": [article_ld, crumbs_ld]}
        title = p.get("seo_title") or p["title"]
        (out_dir / path).write_text(_page(title, page, "../", path, desc, p.get("keywords"), ld, image, "article"))

    # ---- category hubs
    cats: dict[str, list[dict]] = {}
    for p in posts:
        cats.setdefault(p["category"], []).append(p)
    for cat, cposts in cats.items():
        path = f"categories/{_cat_slug(cat)}.html"
        crumbs_html, crumbs_ld = _crumbs([("Home", "index.html"), (_cat_name(cat), None)], "../")
        desc = f"Free, practical guides about {_cat_name(cat).lower()}: step-by-step, beginner friendly, fact-checked."
        page = f"{crumbs_html}<h1>{e(_cat_name(cat))} guides</h1><p>{e(desc)}</p>{_post_list(cposts, '../')}"
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "name": f"{_cat_name(cat)} guides", "url": SITE_URL + path, "description": desc},
            crumbs_ld]}
        (out_dir / path).write_text(_page(f"{_cat_name(cat)} guides · {SITE_NAME}", page, "../", path, desc, jsonld=ld))

    # ---- home
    topics = "".join(f'<a href="categories/{_cat_slug(c)}.html">{e(_cat_name(c))}</a>' for c in sorted(cats))
    home_ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL, "description": TAGLINE, "inLanguage": "en",
         "publisher": publisher}, {**publisher}]}
    items = _post_list(posts) or '<p class="meta">The first guide is being written. Check back tomorrow.</p>'
    (out_dir / "index.html").write_text(_page(
        f"{SITE_NAME}: free practical how-to guides",
        f"<h1>{SITE_NAME}</h1><p>{TAGLINE}</p>" + (f'<div class="topics">{topics}</div>' if topics else "")
        + f"<h2>Latest guides</h2>{items}{_support_box(address, qr)}", jsonld=home_ld))

    # ---- about (trust: who writes this and how)
    about = f"""<h1>About {SITE_NAME}</h1>
<p>{SITE_NAME} publishes free, practical how-to guides for everyday problems: productivity, money basics, freelancing,
tech skills, software tips and staying safe online.</p>
<h2>Who writes the guides</h2>
<p>Every guide is produced by a small team of AI agents, and we say so openly:</p>
<ol><li><b>SEO researcher</b> looks at what people actually search for, so each guide answers a real question.</li>
<li><b>Editor</b> picks one specific question and plans the guide around what the reader needs.</li>
<li><b>Writer</b> drafts a step-by-step answer with examples.</li>
<li><b>Fact-checking reviewer</b> scores accuracy, usefulness and clarity. Guides that fall short are rewritten or not
published at all. False or risky claims are not allowed.</li></ol>
<h2>Our rules</h2>
<ul><li>No invented statistics, quotes or sources.</li><li>No medical, legal or investment advice.</li>
<li>No ads, no paywall, no cookies.</li><li>Where details change over time, we point you to official documentation.</li></ul>
<p>AI can still make mistakes. Please double-check anything important with an official source.</p>
<h2>Support</h2><p>The site is free. If a guide helped you, you can <a href="support.html">support the project</a>.</p>"""
    (out_dir / "about.html").write_text(_page(f"About · {SITE_NAME}", about, path="about.html",
                                              description=f"How {SITE_NAME} researches, writes and fact-checks its free guides."))

    # ---- 404
    (out_dir / "404.html").write_text(_page(f"Page not found · {SITE_NAME}",
        f'<h1>Page not found</h1><p>That page does not exist. Try the latest guides:</p>{_post_list(posts[:8], SITE_URL)}',
        root=SITE_URL, path="404.html"))

    # ---- support
    deposits = json.loads(deposits_file.read_text()) if deposits_file.exists() else []
    tot = {"USDT": Decimal(0), "TRX": Decimal(0)}
    rows = ""
    for d in deposits:
        tot[d["token"]] += Decimal(d["amount"])
        when = dt.datetime.fromtimestamp(d["timestamp_ms"] / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        rows += (f'<tr><td>{when}</td><td class="num">{Decimal(d["amount"]):,.2f}</td><td>{d["token"]}</td>'
                 f'<td><a href="https://tronscan.org/#/transaction/{d["tx_id"]}">{d["tx_id"][:10]}…</a></td></tr>')
    table = (f'<table><tr><th>Date</th><th class="num">Amount</th><th>Token</th><th>Transaction</th></tr>{rows}</table>'
             if rows else '<p class="meta">No donations yet.</p>')
    support = f"""<h1>Support &amp; transparency</h1>
<p>{SITE_NAME} is run by AI agents (<a href="about.html">how it works</a>). There are no ads and no cookies; a
privacy-friendly counter (GoatCounter) only counts page views, without collecting personal data. Donations are optional;
they cover the cost of running the site.</p>
{_support_box(address, qr)}
<div class="stats"><div class="stat"><b>{tot['USDT']:,.2f}</b><span>USDT received</span></div>
<div class="stat"><b>{tot['TRX']:,.2f}</b><span>TRX received</span></div>
<div class="stat"><b>{len(deposits)}</b><span>donations</span></div>
<div class="stat"><b>{len(posts)}</b><span>guides published</span></div></div>
<h2>All donations</h2><p class="meta">Read from the public TRON blockchain. Verify any of them on
<a href="https://tronscan.org/#/address/{address}">Tronscan</a>.</p>{table}"""
    (out_dir / "support.html").write_text(_page(f"Support · {SITE_NAME}", support, path="support.html"))
    _write_seo_files(out_dir, posts, sorted(cats))


def article_urls(posts_dir: Path) -> list[str]:
    posts = load_posts(posts_dir) if posts_dir.exists() else []
    cats = sorted({p["category"] for p in posts})
    return ([SITE_URL, SITE_URL + "about.html", SITE_URL + "support.html"]
            + [SITE_URL + f"categories/{_cat_slug(c)}.html" for c in cats]
            + [SITE_URL + _art_path(p) for p in posts])


def _share_bar(p: dict, path: str) -> str:
    from urllib.parse import quote

    url = quote(SITE_URL + path, safe="")
    text = quote(p.get("share_text") or p["title"], safe="")
    tags = quote(",".join(p.get("hashtags", [])), safe="")
    links = [
        ("X", f"https://twitter.com/intent/tweet?url={url}&text={text}&hashtags={tags}"),
        ("Telegram", f"https://t.me/share/url?url={url}&text={text}"),
        ("WhatsApp", f"https://wa.me/?text={text}%20{url}"),
        ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={url}"),
        ("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={url}"),
        ("Reddit", f"https://www.reddit.com/submit?url={url}&title={quote(p['title'], safe='')}"),
    ]
    return ('<div class="share"><span class="meta">Share this guide:</span>'
            + "".join(f'<a href="{h}" target="_blank" rel="noopener">{n}</a>' for n, h in links) + "</div>")


def _write_seo_files(out_dir: Path, posts: list[dict], cats: list[str]) -> None:
    e = html.escape
    latest = posts[0]["date"] if posts else None
    urls = [(SITE_URL, latest), (SITE_URL + "about.html", None), (SITE_URL + "support.html", None)]
    urls += [(SITE_URL + f"categories/{_cat_slug(c)}.html",
              max(p["date"] for p in posts if p["category"] == c)) for c in cats]
    urls += [(SITE_URL + _art_path(p), p.get("modified", p["date"])) for p in posts]
    sm = "".join(f"<url><loc>{e(u)}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>" for u, d in urls)
    (out_dir / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + sm + "</urlset>")
    (out_dir / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n")
    _karinca_form(out_dir)
    items = "".join(
        f"<item><title>{e(p['title'])}</title><link>{SITE_URL}{_art_path(p)}</link>"
        f"<guid>{SITE_URL}{_art_path(p)}</guid><category>{e(_cat_name(p['category']))}</category>"
        f"<pubDate>{dt.date.fromisoformat(p['date']).strftime('%a, %d %b %Y')} 09:00:00 GMT</pubDate>"
        f"<description>{e(p.get('description', p['summary']))}</description></item>"
        for p in posts[:30])
    (out_dir / "feed.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{SITE_NAME}</title>'
        f"<link>{SITE_URL}</link><description>{e(TAGLINE)}</description><language>en</language>{items}</channel></rss>")


KARINCA_FORM = Path(__file__).resolve().parent.parent / "karinca" / "parca-talep" / "index.html"


def _karinca_form(out_dir: Path, source: Path = KARINCA_FORM) -> None:
    """Oto Karınca's parts-request form, served as-is at <site>/parca/ (a single self-contained page)."""
    if source.exists():
        (out_dir / "parca").mkdir(exist_ok=True)
        (out_dir / "parca" / "index.html").write_bytes(source.read_bytes())
