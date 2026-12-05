"""The office staff: four roles, each a focused Claude call with its own brief."""
from __future__ import annotations

from .llm import LLM

HONESTY = (
    "Rules for everyone in this office: no false claims, no fake reviews or testimonials, "
    "no income guarantees, no medical/legal/financial advice presented as professional advice, "
    "no copying or imitating existing brands, books or courses. Everything must be original and genuinely useful."
)

# ---------------------------------------------------------------- researcher
IDEAS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["ideas"],
    "properties": {
        "ideas": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "audience", "problem", "format", "why_people_pay", "price_usdt"],
                "properties": {
                    "title": {"type": "string"},
                    "audience": {"type": "string"},
                    "problem": {"type": "string"},
                    "format": {"type": "string", "enum": ["guide", "checklist_pack", "template_pack", "prompt_pack", "workbook"]},
                    "why_people_pay": {"type": "string"},
                    "price_usdt": {"type": "number"},
                },
            },
        }
    },
}


def researcher(llm: LLM, focus: str, avoid: list[str]) -> list[dict]:
    system = (
        "You are the market researcher of a small digital-products studio. "
        "You propose text-based digital products (guides, checklists, templates, workbooks) that a "
        "specific audience would pay a small amount for because they save real time or money. " + HONESTY
    )
    prompt = (
        f"Market focus: {focus}\n"
        f"Already made (do not repeat): {avoid or 'nothing yet'}\n\n"
        "Propose 5 product ideas. Be specific about the audience and the concrete problem. "
        "Prices between 5 and 39 USDT. Prefer evergreen, practical topics that can be written well "
        "in 3,000-6,000 words without needing live data."
    )
    return llm.json("researcher", system, prompt, IDEAS_SCHEMA, effort="medium")["ideas"]


# ------------------------------------------------------------------- manager
PICK_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["index", "reason", "outline"],
    "properties": {
        "index": {"type": "integer"},
        "reason": {"type": "string"},
        "outline": {"type": "array", "items": {"type": "string"}},
    },
}


def manager_pick(llm: LLM, ideas: list[dict]) -> dict:
    system = (
        "You are the managing director of the studio. You choose which product to build next, "
        "balancing demand, how well it can be done in text alone, and risk. " + HONESTY
    )
    listing = "\n".join(f"{i}. {idea}" for i, idea in enumerate(ideas))
    prompt = (
        f"Candidate ideas:\n{listing}\n\n"
        "Choose the single best one (by index) and write a detailed section-by-section outline "
        "(8-14 sections) that the writer will follow."
    )
    pick = llm.json("manager", system, prompt, PICK_SCHEMA, effort="medium")
    if not 0 <= pick["index"] < len(ideas):
        raise ValueError(f"manager picked out-of-range index {pick['index']}")
    return pick


# -------------------------------------------------------------------- writer
def writer(llm: LLM, idea: dict, outline: list[str], feedback: str | None = None, draft: str | None = None) -> str:
    system = (
        "You are the senior writer of the studio. You write complete, polished, practical digital "
        "products in Markdown: concrete steps, worked examples, ready-to-use templates and checklists. "
        "No filler, no padding, no placeholders like [insert here]. " + HONESTY
    )
    if draft and feedback:
        prompt = (
            f"Product brief: {idea}\n\nReviewer feedback to address:\n{feedback}\n\n"
            f"Current draft:\n\n{draft}\n\n"
            "Return the full revised product in Markdown (the whole document, not a diff)."
        )
    else:
        outline_txt = "\n".join(f"- {s}" for s in outline)
        prompt = (
            f"Product brief: {idea}\n\nOutline to follow:\n{outline_txt}\n\n"
            "Write the complete product in Markdown, 3,000-6,000 words, starting with a # title."
        )
    return llm.text("writer", system, prompt, effort="high")


# ------------------------------------------------------------------ reviewer
REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["score", "issues", "feedback", "listing_title", "listing_description"],
    "properties": {
        "score": {"type": "integer", "description": "0-100 overall quality"},
        "issues": {"type": "array", "items": {"type": "string"}},
        "feedback": {"type": "string"},
        "listing_title": {"type": "string"},
        "listing_description": {"type": "string"},
    },
}


def reviewer(llm: LLM, idea: dict, product_md: str) -> dict:
    system = (
        "You are the strict quality reviewer. You score products 0-100 for usefulness, accuracy, "
        "completeness, originality and clarity. A score of 80+ means you would personally pay the "
        "asking price. Flag any false or risky claim as an issue. Then write an honest sales listing "
        "(title + 80-150 word description) with no hype and no invented testimonials. " + HONESTY
    )
    prompt = f"Brief: {idea}\n\nProduct:\n\n{product_md}"
    return llm.json("reviewer", system, prompt, REVIEW_SCHEMA, effort="high")
