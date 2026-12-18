---
name: pixel-video
description: Make or fix a short vertical pixel-art explainer video with video-studio/ (script -> shots.json -> pixel art -> PixiJS -> FFmpeg). Use when asked to make a video about a topic, change a shot, or re-render.
---

# pixel-video

Everything lives in `video-studio/`. Read its README.md once.

## New video about a topic
1. Write `video-studio/script.md`: a hook, 6–8 short beats, a closing line. One idea per beat, about 10–14 spoken words each.
2. Turn it into `video-studio/shots.json` (same schema as the current file): one shot per beat, each with `id`, `label`, `scene` (`title` | `pan` | `flow` | `stack`), `layer` (a PNG name in `art/`), `narration`, `min_seconds`; `camera` for `pan`, `particles` for `flow`, `layers` for `stack`.
3. If the topic needs new art, add a generator function to `art.py` (120x214 px, few colours, crisp shapes) and register it in `main()`, or ask the user for PNGs drawn in Pixelorama and use `--keep-art`.
4. Run `python3 build.py` from `video-studio/`. Output: `out/final.mp4`.
5. Check it: `ffmpeg -i out/final.mp4 -vf "fps=1/3,scale=240:-1,tile=6x3" -frames:v 1 /tmp/sheet.png` and look at the sheet. Fix overflowing text, unreadable captions, labels that collide.

## "Fix shot N"
Edit that shot in `shots.json` (or the scene code in `player/scene.js`), then `python3 build.py --keep-art --shot N`. Only that shot is re-rendered; the final video is re-stitched.

## Voice
`ELEVENLABS_API_KEY` set → ElevenLabs; otherwise espeak-ng (robotic, offline); otherwise silent. Never commit a key.

## Rules
- This repository is public: no private notes, numbers or personal data in scripts or commits.
- `out/`, `voice/`, `art/*.png` and `node_modules/` are build output and stay out of git.
