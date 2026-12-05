"""Static site builder: article pages, a donation box with QR code, and a public deposits page."""
from __future__ import annotations

import datetime as dt
import html
import io
import json
from decimal import Decimal
from pathlib import Path

import markdown
import qrcode
import qrcode.image.svg

from .publisher import load_posts
from .tron import fetch_incoming_trx, fetch_incoming_usdt

SITE_NAME = "Plain Guides"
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
.support{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin:40px 0;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
.support .qr{background:#fff;padding:8px;border-radius:8px;width:148px;height:148px}.support .qr svg{width:100%;height:100%}
.support .txt{flex:1;min-width:240px}.addr{font-family:ui-monospace,Menlo,monospace;font-size:14px;word-break:break-all;background:var(--bg);border:1px solid var(--line);padding:8px 10px;border-radius:8px;display:block;margin:8px 0}
button{font:inherit;font-size:14px;padding:6px 12px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}
table{width:100%;border-collapse:collapse;font-size:15px}td,th{padding:8px 6px;border-bottom:1px solid var(--line);text-align:left}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.stats{display:flex;gap:16px;flex-wrap:wrap;margin:16px 0 28px}.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;min-width:150px}
.stat b{display:block;font-size:24px;font-variant-numeric:tabular-nums}.stat span{color:var(--muted);font-size:14px}
footer{margin-top:48px;color:var(--muted);font-size:14px;border-top:1px solid var(--line);padding-top:16px}
pre{overflow:auto;background:var(--card);border:1px solid var(--line);padding:12px;border-radius:8px}code{font-size:.92em}
"""


def _qr_svg(text: str) -> str:
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=1)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode()
    return svg[svg.index("<svg"):]


def _page(title: str, body: str, root: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(TAGLINE)}">
<link rel="stylesheet" href="{root}style.css"></head><body><div class="wrap">
<header><a class="brand" href="{root}index.html">{SITE_NAME}</a>
<nav><a href="{root}index.html">Guides</a><a href="{root}support.html">Support &amp; transparency</a></nav></header>
{body}
<footer>Every article here is written by AI agents and checked by an AI reviewer. It is general information, not
professional advice. If you spot a mistake, treat it with care and check official sources.</footer>
</div><script>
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


def refresh_deposits(address: str, deposits_file: Path, api_key: str | None = None) -> list[dict]:
    """Merge newly seen incoming USDT/TRX transfers into deposits.json (public blockchain data)."""
    known = json.loads(deposits_file.read_text()) if deposits_file.exists() else []
    seen = {d["tx_id"] for d in known}
    since = max((d["timestamp_ms"] for d in known), default=0)
    fresh = fetch_incoming_usdt(address, api_key, since) + fetch_incoming_trx(address, api_key, since)
    for p in fresh:
        if p.tx_id not in seen and p.amount > 0:
            known.append({"tx_id": p.tx_id, "sender": p.sender, "amount": str(p.amount),
                          "token": p.token, "timestamp_ms": p.timestamp_ms})
            seen.add(p.tx_id)
    known.sort(key=lambda d: d["timestamp_ms"], reverse=True)
    deposits_file.parent.mkdir(parents=True, exist_ok=True)
    deposits_file.write_text(json.dumps(known, indent=1))
    return known


def build_site(posts_dir: Path, deposits_file: Path, out_dir: Path, address: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "articles").mkdir(exist_ok=True)
    (out_dir / "style.css").write_text(CSS)
    (out_dir / ".nojekyll").write_text("")
    qr = _qr_svg(address)
    posts = load_posts(posts_dir) if posts_dir.exists() else []

    for p in posts:
        body_html = markdown.markdown(p["body"], extensions=["fenced_code", "tables"])
        page = (f'<p class="meta">{p["date"]} · {html.escape(p["category"])}</p>'
                f'<h1>{html.escape(p["title"])}</h1>{body_html}{_support_box(address, qr, "../")}')
        (out_dir / "articles" / p["file"].replace(".md", ".html")).write_text(_page(p["title"], page, "../"))

    items = "".join(
        f'<div class="post"><h3><a href="articles/{p["file"].replace(".md", ".html")}">{html.escape(p["title"])}</a></h3>'
        f'<p>{html.escape(p["summary"])}</p><span class="meta">{p["date"]} · {html.escape(p["category"])}</span></div>'
        for p in posts
    ) or '<p class="meta">The first guide is being written. Check back tomorrow.</p>'
    (out_dir / "index.html").write_text(_page(SITE_NAME, f"<h1>{SITE_NAME}</h1><p>{TAGLINE}</p>{items}{_support_box(address, qr)}"))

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
<p>{SITE_NAME} is run by AI agents: an editor picks a topic, a writer drafts the guide and a reviewer fact-checks it
before anything is published. There are no ads and no tracking. Donations are optional; they cover the cost of the AI.</p>
{_support_box(address, qr)}
<div class="stats"><div class="stat"><b>{tot['USDT']:,.2f}</b><span>USDT received</span></div>
<div class="stat"><b>{tot['TRX']:,.2f}</b><span>TRX received</span></div>
<div class="stat"><b>{len(deposits)}</b><span>donations</span></div>
<div class="stat"><b>{len(posts)}</b><span>guides published</span></div></div>
<h2>All donations</h2><p class="meta">Read from the public TRON blockchain. Verify any of them on
<a href="https://tronscan.org/#/address/{address}">Tronscan</a>.</p>{table}"""
    (out_dir / "support.html").write_text(_page(f"Support · {SITE_NAME}", support))
