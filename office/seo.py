"""Keyword research from real search behaviour (Google / Bing autocomplete suggestions).

Autocomplete shows what people actually type, so the editor can target specific long-tail
questions with real demand instead of guessing. Only a few dozen lookups per day.
"""
from __future__ import annotations

import time

import httpx

# Seed phrases per category; autocomplete expands them into real queries.
SEEDS: dict[str, list[str]] = {
    "practical productivity": ["how to stop procrastinating", "how to focus", "how to organize", "how to plan my week",
                               "how to make a to do list", "how to manage time"],
    "personal finance basics (education only, no investment advice)": [
        "how to make a budget", "how to save money", "how to track expenses", "how to build an emergency fund",
        "how to pay off debt", "how to read a bank statement"],
    "freelancing and remote work": ["how to start freelancing", "how to find freelance clients", "how to write a proposal",
                                    "how to work from home", "how to invoice a client", "how to set freelance rates"],
    "learning tech skills": ["how to learn python", "how to use git", "how to learn excel", "how to use the terminal",
                             "how to learn sql", "how to build a website"],
    "everyday software and computer tips": ["how to back up", "how to speed up my laptop", "how to free up storage",
                                            "how to screenshot", "how to convert pdf", "how to reset"],
    "online safety and avoiding scams": ["how to spot a phishing", "how to make a strong password", "how to secure my",
                                         "how to know if a website is safe", "how to avoid scams", "how to enable two factor"],
}

GOOGLE = "https://suggestqueries.google.com/complete/search"
BING = "https://api.bing.com/osjson.aspx"


def _suggest(client: httpx.Client, url: str, params: dict) -> list[str]:
    r = client.get(url, params=params, headers={"User-Agent": "Mozilla/5.0 (keyword research)"})
    r.raise_for_status()
    data = r.json()
    return [s for s in data[1] if isinstance(s, str)] if isinstance(data, list) and len(data) > 1 else []


def autocomplete(category: str, client: httpx.Client | None = None, log=print) -> list[str]:
    """Real search suggestions for the category's seeds. Returns [] if every source is unreachable."""
    seeds = SEEDS.get(category) or [f"how to {category.split()[0]}"]
    own = client is None
    client = client or httpx.Client(timeout=10)
    found: list[str] = []
    try:
        for seed in seeds:
            for url, params in ((GOOGLE, {"client": "firefox", "hl": "en", "q": seed}),
                                ((GOOGLE, {"client": "firefox", "hl": "en", "q": seed + " for beginners"}))):
                try:
                    found += _suggest(client, url, params)
                except (httpx.HTTPError, ValueError) as e:
                    log(f"  autocomplete {url.split('/')[2]} failed for '{seed}': {type(e).__name__}")
                time.sleep(0.3 if own else 0)  # be polite
    finally:
        if own:
            client.close()
    seen, out = set(), []
    for s in found:
        k = s.lower().strip()
        if k and k not in seen and len(k.split()) >= 3:  # long-tail only
            seen.add(k)
            out.append(k)
    return out
