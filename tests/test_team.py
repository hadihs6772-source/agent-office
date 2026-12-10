import datetime as dt

from office.zahra import write_idea


class FakeLLM:
    def __init__(self):
        self.prompts = []

    def text(self, role, system, prompt, effort="high"):
        self.prompts.append((role, system, prompt))
        return "# فروشگاه قالب رزومه\n\nمتن ایده"


def test_zahra_writes_one_idea_per_day_and_avoids_repeats(tmp_path):
    team = tmp_path / "team.md"
    team.write_text("زهرا، علی، سارا، عرفان، ساسان، السا", encoding="utf-8")
    ideas = tmp_path / "ideas"
    llm = FakeLLM()

    out = write_idea(llm, team, ideas, dt.date(2026, 12, 10))
    assert out.name == "2026-12-10.md"
    assert out.read_text(encoding="utf-8").startswith("# فروشگاه قالب رزومه")
    assert "السا" in llm.prompts[0][1]

    write_idea(llm, team, ideas, dt.date(2026, 12, 10))  # same day: no second call
    assert len(llm.prompts) == 1

    write_idea(llm, team, ideas, dt.date(2026, 12, 11))
    assert "فروشگاه قالب رزومه" in llm.prompts[1][2]  # previous idea listed so it is not repeated
