"""Daily publishing: an editor picks a topic, a writer writes a free article, a reviewer checks it."""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .agents import HONESTY
from .llm import LLM
from .seo import autocomplete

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
    "required": ["target_keyword", "search_intent", "title", "seo_title", "slug", "summary", "outline", "faq"],
    "properties": {
        "target_keyword": {"type": "string", "description": "the exact search query this article targets"},
        "search_intent": {"type": "string", "description": "what the searcher wants to achieve, in one sentence"},
        "title": {"type": "string", "description": "the on-page H1"},
        "seo_title": {"type": "string", "description": "the <title> tag: max 60 characters, keyword near the start"},
        "slug": {"type": "string", "description": "3-6 lowercase words joined by hyphens, based on the keyword"},
        "summary": {"type": "string", "description": "one sentence for the article list"},
        "outline": {"type": "array", "items": {"type": "string"}},
        "faq": {"type": "array", "items": {"type": "string"}, "description": "3-5 related questions people ask"},
    },
}
MARKETING_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["meta_description", "keywords", "share_text", "hashtags"],
    "properties": {
        "meta_description": {"type": "string", "description": "140-160 characters, for search results"},
        "keywords": {"type": "array", "items": {"type": "string"}},
        "share_text": {"type": "string", "description": "one honest sentence readers can share, under 200 characters"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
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
    existing = load_posts(posts_dir)
    if any(p["date"] == today.isoformat() for p in existing):
        log(f"An article for {today.isoformat()} is already published; nothing to do.")
        return None
    past = [p.get("target_keyword") or p["title"] for p in existing]
    category = CATEGORIES[today.toordinal() % len(CATEGORIES)]

    log(f"SEO: researching real search queries in '{category}'...")
    queries = autocomplete(category, log=log)
    log(f"  {len(queries)} real queries found")
    research = (
        "Real queries people type into Google/Bing for this category (from autocomplete):\n"
        + "\n".join(f"- {q}" for q in queries[:80])
        + "\n\nPick ONE of these (or a very close variant) as the target keyword."
        if queries else
        "No live search data today: choose a specific long-tail question that people commonly search for."
    )

    log("Editor + SEO specialist: choosing the target keyword...")
    topic = llm.json(
        "editor",
        "You are the editor of a free how-to website, working with an SEO specialist. You choose ONE specific, "
        "long-tail search query (usually 4-8 words, often a question) that a beginner would type, that we can "
        "answer completely and accurately without live data, and that big sites tend to answer poorly or "
        "too generally. Avoid broad head terms (e.g. 'budgeting'), news, prices, and anything needing "
        "professional advice. Plan the article around the searcher's intent. " + HONESTY,
        f"Category: {category}\nKeywords already covered (do not target these or close variants): "
        f"{past[-80:] or 'none'}\n\n{research}\n\n"
        "Return: the target keyword, the search intent, an H1 title, an SEO <title> (max 60 characters, keyword "
        "near the start, no clickbait), a short slug, a one-sentence summary, a 5-8 section outline with "
        "descriptive headings, and 3-5 related questions for an FAQ section.",
        TOPIC_SCHEMA,
        effort="medium",
    )
    log(f"  keyword: {topic['target_keyword']}  |  title: {topic['title']}")

    writer_system = (
        "You are a careful writer of practical how-to articles that rank because they are genuinely the most "
        "helpful answer. Write in clear, plain English with concrete steps and examples. 1,000-1,600 words in "
        "Markdown. Use ## for section headings (no # title) and ### for sub-steps. SEO rules: answer the "
        "searcher's question directly in the first 2-3 sentences; use the target keyword naturally in the first "
        "100 words and in one or two headings, never stuffed; if the keyword is phrased in the first person (e.g. 'my laptop'), use natural wording ('your laptop') instead of forcing the exact phrase; use related terms people would expect; use short "
        "paragraphs, numbered steps and lists where they help; finish with a '## Frequently asked questions' "
        "section where each question is a ### heading followed by a short, direct answer. "
        "Never invent statistics, quotes or sources, and avoid unverifiable numeric promises such as 'cuts the "
        "time in half'; say 'check the official documentation' where details change over time. " + HONESTY
    )
    brief = (
        f"Target keyword: {topic['target_keyword']}\nSearch intent: {topic['search_intent']}\n"
        f"Title: {topic['title']}\nOutline:\n" + "\n".join(f"- {s}" for s in topic["outline"])
        + "\nFAQ questions:\n" + "\n".join(f"- {q}" for q in topic["faq"])
    )
    draft = llm.text("writer", writer_system, brief, effort="medium")
    for attempt in range(2):
        review = llm.json(
            "reviewer",
            "You are a strict fact-checking editor and SEO reviewer. Score 0-100 for accuracy, usefulness, "
            "clarity and how completely it satisfies the search intent (does it answer the question up front? "
            "would the searcher need to look elsewhere?). Any false, outdated-as-fact, or risky claim caps the "
            "score at 60. Keyword stuffing, an unnaturally forced keyword phrase, unverifiable numeric promises or "
            "filler cap it at 80 and must be named in the feedback. " + HONESTY,
            f"Target keyword: {topic['target_keyword']}\nSearch intent: {topic['search_intent']}\n"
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
                f"{brief}\n\nReviewer feedback:\n{review['feedback']}\n\nDraft:\n{draft}\n\n"
                "Return the full corrected article.",
                effort="medium",
            )
    else:
        log("Article did not pass review; nothing published today.")
        return None

    log("Marketer: writing search and sharing copy...")
    mk = llm.json(
        "marketer",
        "You are the marketing specialist. You make good articles easy to find through search engines and easy "
        "for readers to share. You write honest, specific copy: no clickbait, no exaggeration, no fake urgency, "
        "no claims the article does not support. " + HONESTY,
        f"Target keyword: {topic['target_keyword']}\nTitle: {topic['title']}\nSummary: {topic['summary']}\n\n"
        f"Write the meta description so it contains the target keyword naturally and makes clear what the "
        f"reader gets.\n\nArticle:\n{draft[:6000]}",
        MARKETING_SCHEMA,
        effort="low",
    )
    seo_title = topic["seo_title"].strip()
    if len(seo_title) > 65:
        seo_title = seo_title[:62].rsplit(" ", 1)[0] + "..."
    meta = {
        "title": topic["title"], "seo_title": seo_title, "target_keyword": topic["target_keyword"],
        "summary": topic["summary"], "date": today.isoformat(), "category": category,
        "description": mk["meta_description"][:170], "keywords": mk["keywords"][:10],
        "share_text": mk["share_text"][:220], "hashtags": [h.lstrip("#") for h in mk["hashtags"][:5]],
    }
    slug = "-".join(_slug(topic.get("slug") or topic["target_keyword"]).split("-")[:8])[:60].strip("-")
    path = posts_dir / f"{today.isoformat()}-{slug}.md"
    path.write_text(json.dumps(meta, ensure_ascii=False) + "\n---\n" + draft.strip() + "\n", encoding="utf-8")
    log(f"Published {path.name}")
    return path
