"""Daily publishing: an editor picks a topic, a writer writes a free article, a reviewer checks it."""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .agents import HONESTY
from .llm import LLM

PASS_SCORE = 75
CATEGORIES = [
    "practical productivity",
    "personal finance basics (education only, no investment advice)",
    "freelancing and remote work",
    "learning tech skills",
    "everyday software and computer tips",
    "online safety and avoiding scams",
]

TOPIC_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "summary", "outline"],
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string", "description": "one sentence for the article list"},
        "outline": {"type": "array", "items": {"type": "string"}},
    },
}
REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["score", "feedback"],
    "properties": {"score": {"type": "integer"}, "feedback": {"type": "string"}},
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:70] or "post"


def load_posts(posts_dir: Path) -> list[dict]:
    posts = []
    for f in sorted(posts_dir.glob("*.md"), reverse=True):
        head, _, body = f.read_text(encoding="utf-8").partition("\n---\n")
        meta = json.loads(head)
        meta["body"] = body
        meta["file"] = f.name
        posts.append(meta)
    return posts


def publish_article(llm: LLM, posts_dir: Path, today: dt.date | None = None, log=print) -> Path | None:
    today = today or dt.date.today()
    posts_dir.mkdir(parents=True, exist_ok=True)
    past = [p["title"] for p in load_posts(posts_dir)]
    category = CATEGORIES[today.toordinal() % len(CATEGORIES)]

    log(f"Editor: choosing a topic in '{category}'...")
    topic = llm.json(
        "editor",
        "You are the editor of a free, ad-free website of practical how-to articles written by AI agents. "
        "Pick topics many people search for and that can be answered well and accurately without live data. "
        + HONESTY,
        f"Category: {category}\nAlready published (do not repeat or closely overlap): {past[-60:] or 'none'}\n\n"
        "Propose one article: a clear, specific title, a one-sentence summary, and a 5-9 section outline.",
        TOPIC_SCHEMA,
        effort="low",
    )
    log(f"  topic: {topic['title']}")

    writer_system = (
        "You are a careful writer of practical how-to articles. Write in clear, plain English with concrete "
        "steps and examples. 1,200-2,000 words in Markdown. Use ## for section headings (no # title). "
        "Never invent statistics, quotes or sources; say 'check the official documentation' where details "
        "change over time. " + HONESTY
    )
    draft = llm.text(
        "writer", writer_system,
        f"Title: {topic['title']}\nOutline:\n" + "\n".join(f"- {s}" for s in topic["outline"]),
        effort="medium",
    )
    for attempt in range(2):
        review = llm.json(
            "reviewer",
            "You are a strict fact-checking editor. Score 0-100 for accuracy, usefulness and clarity. "
            "Any false, outdated-as-fact, or risky claim caps the score at 60. " + HONESTY,
            f"Title: {topic['title']}\n\n{draft}",
            REVIEW_SCHEMA,
            effort="medium",
        )
        log(f"Reviewer: score {review['score']}")
        if review["score"] >= PASS_SCORE:
            break
        if attempt == 0:
            log("Writer: revising...")
            draft = llm.text(
                "writer", writer_system,
                f"Title: {topic['title']}\nReviewer feedback:\n{review['feedback']}\n\nDraft:\n{draft}\n\n"
                "Return the full corrected article.",
                effort="medium",
            )
    else:
        log("Article did not pass review; nothing published today.")
        return None

    meta = {"title": topic["title"], "summary": topic["summary"], "date": today.isoformat(), "category": category}
    path = posts_dir / f"{today.isoformat()}-{_slug(topic['title'])}.md"
    path.write_text(json.dumps(meta, ensure_ascii=False) + "\n---\n" + draft.strip() + "\n", encoding="utf-8")
    log(f"Published {path.name}")
    return path
