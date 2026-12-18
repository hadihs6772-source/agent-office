import importlib.util
import json
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent / "video-studio"
SCENES = {"title", "pan", "flow", "stack"}
LAYERS = {"skin", "epidermis", "fat", "muscle", "vessel", "bone", "marrow"}


def load_build():
    spec = importlib.util.spec_from_file_location("video_studio_build", STUDIO / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_shots_json_is_valid():
    spec = json.loads((STUDIO / "shots.json").read_text())
    ids = [s["id"] for s in spec["shots"]]
    assert len(ids) == len(set(ids))
    for shot in spec["shots"]:
        assert shot["scene"] in SCENES
        assert shot["layer"] in LAYERS or shot["scene"] == "stack"
        assert shot["narration"].strip()
        if shot["scene"] == "pan":
            for point in (shot["camera"]["from"], shot["camera"]["to"]):
                assert 0 <= point[0] <= 1 and 0 <= point[1] <= 1 and point[2] >= 1
        if shot["scene"] == "stack":
            assert set(shot["layers"]) <= LAYERS


def test_word_timings_cover_the_narration():
    build = load_build()
    words = build.word_timings("Your skin is your biggest organ.", 0.25, 3.0)
    assert [w["text"] for w in words] == ["Your", "skin", "is", "your", "biggest", "organ."]
    assert words[0]["start"] == 0.25
    assert abs(words[-1]["end"] - 3.25) < 0.01
    assert all(a["end"] == b["start"] for a, b in zip(words, words[1:]))
