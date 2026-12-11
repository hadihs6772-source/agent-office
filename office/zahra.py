"""Zahra, the owner's personal assistant and project manager, writes one new idea a day while the owner is away.

Uses only free backends (Gemini free tier, else GitHub Models) - Elsa's rule: free first.
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

from .config import ROOT

TEAM_DIR = Path(os.environ.get("TEAM_DIR", ROOT / "team"))
TEAM_FILE = TEAM_DIR / "team.md"
IDEAS_DIR = TEAM_DIR / "ideas"


def free_llm():
    if os.environ.get("GEMINI_API_KEY"):
        from .gemini import GeminiLLM

        return GeminiLLM()
    from .ghmodels import GitHubModelsLLM

    return GitHubModelsLLM()


def recent_ideas(ideas_dir: Path, n: int = 10) -> list[str]:
    files = sorted(p for p in ideas_dir.glob("*.md") if p.name != "README.md")
    return [p.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip() for p in files[-n:] if p.stat().st_size]


def write_idea(llm, team_file: Path = TEAM_FILE, ideas_dir: Path = IDEAS_DIR, today: dt.date | None = None) -> Path:
    today = today or dt.date.today()
    ideas_dir.mkdir(parents=True, exist_ok=True)
    out = ideas_dir / f"{today.isoformat()}.md"
    if out.exists():
        return out
    previous = recent_ideas(ideas_dir)
    system = (
        "تو «زهرا» هستی، دستیار شخصی و مدیر پروژه‌ی تیم زیر. فقط فارسی بنویس. صادق باش و عدد ساختگی نگو؛ "
        "هر برآوردی را با برچسب «تخمین» بنویس.\n\n" + team_file.read_text(encoding="utf-8")
    )
    prompt = (
        "مدیر الان در دسترس نیست. یک ایده‌ی تازه و عملی برای یک پروژه‌ی درآمدزا یا مفید پیشنهاد بده که "
        "با هزینه‌ی خیلی کم یا رایگان شروع شود و با توان یک نفر و تیم دستیارهای هوش مصنوعی شدنی باشد.\n"
        + ("این ایده‌ها قبلاً گفته شده‌اند، تکرارشان نکن:\n- " + "\n- ".join(previous) + "\n" if previous else "")
        + "\nخروجی Markdown با این ساختار:\n"
        "# <عنوان کوتاه ایده>\n\n"
        "## ایده در یک نگاه\n## چرا الان؟ (نگاه علی)\n## چطور به مشتری برسیم؟ (نگاه سارا)\n"
        "## چطور بسازیم؟ (نگاه عرفان)\n## ریسک‌ها (نگاه ساسان)\n## هزینه و درآمد تخمینی (نگاه السا)\n"
        "## پیشنهاد زهرا: قدم اول همین هفته\n## سؤال از مدیر\n"
    )
    text = llm.text("zahra", system, prompt).strip()
    if not text.startswith("#"):
        text = "# ایده‌ی امروز زهرا\n\n" + text
    out.write_text(text + "\n", encoding="utf-8")
    return out
