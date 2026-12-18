"""Build the whole video: shots.json -> art -> voice -> PixiJS frames -> FFmpeg -> out/final.mp4

    python3 build.py              # everything
    python3 build.py --shot 3     # only redo shot 3 (and re-stitch the final video)
    python3 build.py --keep-art   # use the PNGs already in art/ (e.g. drawn in Pixelorama)

Voice: ElevenLabs if ELEVENLABS_API_KEY is set, otherwise espeak-ng (offline, robotic),
otherwise silence.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
VOICE = ROOT / "voice"
LEAD = 0.25   # seconds of silence before the narration starts in each shot
TAIL = 0.45   # seconds after the narration ends


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def audio_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], check=True, capture_output=True, text=True)
    return float(out.stdout.strip())


def tts_elevenlabs(text, voice_id, dest):
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode(),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "content-type": "application/json"})
    mp3 = dest.with_suffix(".mp3")
    with urllib.request.urlopen(req, timeout=120) as r:
        mp3.write_bytes(r.read())
    run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(dest)])
    mp3.unlink()


def voice_for(shot, cfg):
    """Return (wav path, engine). Cached by text + engine, so unchanged shots are not re-voiced."""
    text = shot["narration"]
    if os.environ.get("ELEVENLABS_API_KEY"):
        engine = "elevenlabs"
    elif shutil.which("espeak-ng"):
        engine = "espeak"
    else:
        engine = "silent"
    key = hashlib.sha1(f"{engine}|{cfg}|{text}".encode()).hexdigest()[:10]
    dest = VOICE / f"shot_{shot['id']:02d}_{key}.wav"
    if dest.exists():
        return dest, engine
    VOICE.mkdir(exist_ok=True)
    if engine == "elevenlabs":
        tts_elevenlabs(text, cfg.get("elevenlabs_voice_id", "21m00Tcm4TXrb0zwvLDM"), dest)
    elif engine == "espeak":
        run(["espeak-ng", "-v", cfg.get("espeak_voice", "en-us"), "-s", "160", "-w", str(dest), text])
    else:
        seconds = max(1.5, len(text.split()) / 2.6)
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
             "-t", f"{seconds:.2f}", str(dest)])
    return dest, engine


def word_timings(text, start, length):
    """Spread the words over the narration, weighted by word length (no aligner needed)."""
    words = text.split()
    weights = [len(w) + 2 for w in words]
    total = sum(weights)
    t, out = start, []
    for w, wt in zip(words, weights):
        d = length * wt / total
        out.append({"text": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def make_plan(spec):
    shots = []
    for shot in spec["shots"]:
        wav, engine = voice_for(shot, spec.get("voice", {}))
        speech = audio_seconds(wav)
        duration = max(shot.get("min_seconds", 3), LEAD + speech + TAIL)
        shots.append({**shot, "duration": round(duration, 3), "audio": str(wav), "engine": engine,
                      "words": word_timings(shot["narration"], LEAD, speech)})
    return {k: spec[k] for k in ("title", "fps", "width", "height")} | {"shots": shots}


def clip(plan, shot):
    frames = OUT / "frames" / f"shot_{shot['id']:02d}"
    dest = OUT / "clips" / f"shot_{shot['id']:02d}.mp4"
    dest.parent.mkdir(parents=True, exist_ok=True)
    delay = int(LEAD * 1000)
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(plan["fps"]), "-i", str(frames / "%05d.jpg"),
         "-i", shot["audio"], "-af", f"adelay={delay}:all=1,apad", "-t", f"{shot['duration']:.3f}",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", str(dest)])
    return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shot", type=int, action="append", default=[], help="only redo this shot id")
    ap.add_argument("--keep-art", action="store_true", help="do not regenerate art/*.png")
    ap.add_argument("--spec", default=str(ROOT / "shots.json"))
    args = ap.parse_args()

    spec = json.loads(Path(args.spec).read_text())
    ids = [s["id"] for s in spec["shots"]]
    bad = [i for i in args.shot if i not in ids]
    if bad:
        sys.exit(f"unknown shot id(s): {bad}. shots.json has {ids}")

    if not args.keep_art or not (ROOT / "art" / "skin.png").exists():
        run([sys.executable, str(ROOT / "art.py")])

    plan = make_plan(spec)
    OUT.mkdir(exist_ok=True)
    (OUT / "plan.json").write_text(json.dumps(plan, indent=2))
    print(f"voice: {plan['shots'][0]['engine']}; total {sum(s['duration'] for s in plan['shots']):.1f}s")

    if not (ROOT / "node_modules" / "pixi.js").exists():
        run(["npm", "install", "--silent"], cwd=ROOT)

    # A shot whose clip is missing gets rendered even when not asked for.
    todo = [s for s in plan["shots"]
            if not args.shot or s["id"] in args.shot
            or not (OUT / "clips" / f"shot_{s['id']:02d}.mp4").exists()]
    run(["node", str(ROOT / "render.mjs"), *[str(s["id"]) for s in todo]], cwd=ROOT)
    for s in todo:
        clip(plan, s)

    listing = OUT / "clips.txt"
    listing.write_text("".join(f"file 'clips/shot_{s['id']:02d}.mp4'\n" for s in plan["shots"]))
    final = OUT / "final.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
         "-c", "copy", "-movflags", "+faststart", str(final)])
    print(f"done: {final} ({audio_seconds(final):.1f}s)")


if __name__ == "__main__":
    main()
