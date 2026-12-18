# Guide for AI assistants working on this repository

## What this is
"Plain Guides" (https://hadihs6772-source.github.io/agent-office/): a free, static how-to website written by AI agents.
A GitHub Actions workflow (`.github/workflows/office.yml`) runs everything automatically:
- 3 times a day (09:17, 13:23, 18:47 UTC) it tries to publish ONE article per day: SEO keyword research
  (`office/seo.py`, Google autocomplete) -> editor -> writer -> reviewer (score >= 75) -> marketer (`office/publisher.py`).
- Every 6 hours it reads donations (USDT/TRX on TRON) from the public blockchain (`office/tron.py`, `office/site.py`).
- Builds the static site (`office/site.py`) and deploys it to GitHub Pages, then notifies search engines (`office/indexnow.py`).

Writer backend (`office/cli.py`): Claude if `ANTHROPIC_API_KEY` is set, else free Google Gemini (`GEMINI_API_KEY`, `office/gemini.py`).
Articles live in `content/posts/*.md` (a JSON header line, then `---`, then Markdown). Donations: `content/deposits.json`.

## Hard rules
- Never add, request or store a private key or seed phrase. The site only READS the blockchain.
- Never commit secrets. API keys live only in GitHub Actions secrets.
- Owner's public TRON address: `TMxZ5D1fm6R7ET6asthWXb7QoRQWXWpcnq`. Do not change it.
- Honest content only: the site says openly that AI writes it; no fake reviews, statistics, income claims or
  professional (medical/legal/investment) advice; no spam, no fake traffic, no link schemes.
- SEO must follow Google Search Essentials: no keyword stuffing, no mass-produced pages (max one article per day).
- Keep site URLs stable (they are indexed by Google and Bing). Keep the Google/Bing verification tags, IndexNow key and
  GoatCounter script in `office/site.py`.
- The bot commits to `main` ("office: daily update"): always pull before pushing.

## Checks before committing
```bash
pip install -r requirements.txt
python -m pytest -q          # all tests must pass; they use fakes, no network or API cost
cp .env.example .env && python -m office build-site && rm .env   # site must build
```
