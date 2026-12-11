"""Command line for the office.

  python -m office run [--focus "..."] [--shifts N]   agents produce products (needs Claude API access)
  python -m office list                               list products and their status
  python -m office approve ID | reject ID             your decision before anything is sold
  python -m office payments                           read the blockchain for incoming USDT
  python -m office delivered TX_ID                    mark an order as delivered
  python -m office report                             cost vs. revenue

Donation website (fully automatic via GitHub Actions):
  python -m office publish                            agents write and publish one free article
  python -m office deposits                           refresh content/deposits.json from the blockchain
  python -m office build-site                         build the static site into ./site
  python -m office indexnow                           notify search engines about all pages

Team:
  python -m office zahra-idea                         Zahra writes today's idea into team/ideas/ (free backends only)

Writer backend: Claude if ANTHROPIC_API_KEY is set, else Gemini if GEMINI_API_KEY is set (free), else GitHub Models.
"""
from __future__ import annotations

import argparse
import os

from .config import ROOT, Settings
from .ledger import Ledger

POSTS_DIR = ROOT / "content" / "posts"
DEPOSITS_FILE = ROOT / "content" / "deposits.json"
SITE_DIR = ROOT / "site"

DEFAULT_FOCUS = "freelancers, small online businesses and remote workers"


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="office")
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--focus", default=DEFAULT_FOCUS)
    run.add_argument("--shifts", type=int, default=1)
    sub.add_parser("list")
    for name in ("approve", "reject"):
        sub.add_parser(name).add_argument("id", type=int)
    sub.add_parser("payments")
    sub.add_parser("delivered").add_argument("tx_id")
    sub.add_parser("report")
    sub.add_parser("publish")
    sub.add_parser("deposits")
    sub.add_parser("build-site")
    sub.add_parser("indexnow")
    sub.add_parser("zahra-idea")
    args = p.parse_args(argv)

    if args.cmd == "zahra-idea":  # needs no wallet settings
        from .zahra import free_llm, write_idea

        print(f"Zahra's idea: {write_idea(free_llm())}")
        return

    s = Settings.load()
    ledger = Ledger(s.data_dir / "office.db")

    if args.cmd == "run":
        from .llm import BudgetExceeded, ClaudeLLM
        from .pipeline import run_shift

        llm = ClaudeLLM(ledger, s.max_usd_per_run)
        for i in range(args.shifts):
            print(f"=== shift {i + 1}/{args.shifts} ===")
            try:
                run_shift(llm, ledger, s.output_dir, s.owner_address, args.focus)
            except BudgetExceeded as e:
                print(f"Stopped: {e}")
                break
        print(f"API spend this run: ${llm.spent:.4f}")

    elif args.cmd == "list":
        for r in ledger.products():
            print(f"#{r['id']:<3} [{r['status']:<16}] score {r['qa_score']:<3} {r['pay_amount']:>8} USDT  {r['title']}")
            print(f"      {r['path']}")

    elif args.cmd in ("approve", "reject"):
        ledger.set_status(args.id, "approved" if args.cmd == "approve" else "rejected")
        print(f"product #{args.id} {args.cmd}d")

    elif args.cmd == "payments":
        from .tron import fetch_incoming_usdt

        found = fetch_incoming_usdt(s.owner_address, s.trongrid_api_key, ledger.last_payment_ms())
        new = 0
        for pay in found:
            is_new, prod = ledger.record_payment(pay.tx_id, pay.sender, pay.amount, pay.timestamp_ms)
            if is_new:
                new += 1
                what = f"-> product #{prod['id']} {prod['title']} (deliver {prod['path']}/product.md)" if prod else "-> no matching product"
                print(f"NEW {pay.amount} USDT from {pay.sender} tx {pay.tx_id} {what}")
        print(f"{new} new payment(s).")
        pending = [r for r in ledger.payments() if r["product_id"] and not r["delivered"]]
        for r in pending:
            print(f"TO DELIVER: {r['title']}  tx {r['tx_id']}")

    elif args.cmd == "delivered":
        ledger.mark_delivered(args.tx_id)
        print("marked delivered")

    elif args.cmd == "report":
        cost, rev = ledger.total_cost(), ledger.total_revenue()
        print(f"Claude API cost : ${cost:.2f}")
        print(f"Revenue (USDT)  : {rev:.3f}")
        print(f"Net             : {rev - cost:.2f}")
        print(f"Wallet          : {s.owner_address}")

    elif args.cmd == "publish":
        from .publisher import publish_article

        if os.environ.get("ANTHROPIC_API_KEY"):
            from .llm import ClaudeLLM

            llm = ClaudeLLM(ledger, s.max_usd_per_run)
            print("Writer backend: Claude")
        elif os.environ.get("GEMINI_API_KEY"):
            from .gemini import GeminiLLM

            llm = GeminiLLM()
            print(f"Writer backend: Google Gemini (free tier) {llm.model}")
        else:
            from .ghmodels import GitHubModelsLLM

            llm = GitHubModelsLLM()
            print(f"Writer backend: GitHub Models (free) {llm.models[0]}")
        publish_article(llm, POSTS_DIR)
        print(f"API spend: ${llm.spent:.4f}")

    elif args.cmd == "deposits":
        from .site import refresh_deposits

        deps = refresh_deposits(s.owner_address, DEPOSITS_FILE, s.trongrid_api_key)
        print(f"{len(deps)} donation(s) on record.")

    elif args.cmd == "build-site":
        from .site import build_site

        build_site(POSTS_DIR, DEPOSITS_FILE, SITE_DIR, s.owner_address)
        print(f"site built in {SITE_DIR}")

    elif args.cmd == "indexnow":
        from .indexnow import submit
        from .site import article_urls

        urls = article_urls(POSTS_DIR)
        status = submit(urls)
        print(f"IndexNow: submitted {len(urls)} URL(s), HTTP {status} (200/202 = accepted)")
