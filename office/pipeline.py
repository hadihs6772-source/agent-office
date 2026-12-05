"""One working shift of the office: research -> pick -> write -> review/revise -> save for owner approval."""
from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

from . import agents
from .ledger import Ledger
from .llm import LLM

PASS_SCORE = 80
MAX_REVISIONS = 2


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60] or "product"


def run_shift(llm: LLM, ledger: Ledger, output_dir: Path, owner_address: str, focus: str, log=print) -> int | None:
    """Produce one product. Returns its id, or None if nothing reached the quality bar."""
    log("Researcher: finding product ideas...")
    ideas = agents.researcher(llm, focus, ledger.existing_titles())
    log(f"  {len(ideas)} ideas")

    log("Manager: choosing and outlining...")
    pick = agents.manager_pick(llm, ideas)
    idea = ideas[pick["index"]]
    log(f"  chose: {idea['title']} ({pick['reason']})")

    log("Writer: drafting...")
    draft = agents.writer(llm, idea, pick["outline"])
    review = agents.reviewer(llm, idea, draft)
    log(f"Reviewer: score {review['score']}")

    for attempt in range(MAX_REVISIONS):
        if review["score"] >= PASS_SCORE:
            break
        log(f"Writer: revision {attempt + 1}...")
        draft = agents.writer(llm, idea, pick["outline"], feedback=review["feedback"], draft=draft)
        review = agents.reviewer(llm, idea, draft)
        log(f"Reviewer: score {review['score']}")

    if review["score"] < PASS_SCORE:
        log("Did not reach the quality bar; nothing saved (cost is still recorded).")
        return None

    slug = slugify(idea["title"])
    base = 1
    while any(p["slug"] == slug for p in ledger.products()):
        base += 1
        slug = f"{slugify(idea['title'])}-{base}"
    folder = output_dir / "products" / slug
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "product.md").write_text(draft, encoding="utf-8")

    price = Decimal(str(idea["price_usdt"])).quantize(Decimal("1"))
    price = min(max(price, Decimal(5)), Decimal(39))
    pid = ledger.add_product(slug, review["listing_title"], price, review["score"], str(folder))
    pay = ledger.product(pid)["pay_amount"]

    (folder / "listing.md").write_text(
        f"# {review['listing_title']}\n\n{review['listing_description']}\n\n"
        f"---\n\n**Price: {pay} USDT (TRC-20, TRON network)**\n\n"
        f"Send **exactly {pay} USDT** on the TRON network to:\n\n`{owner_address}`\n\n"
        "The exact amount identifies your order. After the transfer, send the transaction ID to the "
        "seller to receive the file.\n",
        encoding="utf-8",
    )
    (folder / "review.md").write_text(
        f"Score: {review['score']}\n\nIssues:\n" + "\n".join(f"- {i}" for i in review["issues"])
        + f"\n\nFeedback:\n{review['feedback']}\n",
        encoding="utf-8",
    )
    log(f"Saved product #{pid} -> {folder} (awaiting your approval)")
    return pid
