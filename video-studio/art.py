"""Generate the pixel-art layers for the video (stand-in for drawing them in Pixelorama).

Every layer is a small PNG (120x214 px). PixiJS scales it up with nearest-neighbour
filtering, so each pixel becomes a crisp block on screen.

To use hand-drawn art instead, export PNGs with the same names from Pixelorama
into art/ and run build.py with --keep-art.
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

W, H = 120, 214
ART = Path(__file__).resolve().parent / "art"


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.int16)


def canvas(color):
    img = np.zeros((H, W, 3), dtype=np.int16)
    img[:] = rgb(color)
    return img


def noise(img, rng, amount):
    img += rng.integers(-amount, amount + 1, size=(H, W, 1), dtype=np.int16)


def disc(img, cx, cy, r, color, outline=None):
    yy, xx = np.ogrid[:H, :W]
    d = (xx - cx) ** 2 + (yy - cy) ** 2
    if outline is not None:
        img[d <= r * r] = rgb(outline)
        img[d <= (r - 1) * (r - 1)] = rgb(color)
    else:
        img[d <= r * r] = rgb(color)


def save(img, name):
    ART.mkdir(exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(ART / f"{name}.png")


def skin(rng):
    img = canvas("#e8a98a")
    noise(img, rng, 6)
    for _ in range(140):  # pores
        x, y = rng.integers(0, W), rng.integers(0, H)
        img[y, x] = rgb("#c98068")
    for _ in range(40):  # creases
        x, y = int(rng.integers(0, W - 8)), int(rng.integers(0, H))
        for i in range(int(rng.integers(4, 9))):
            img[y, x + i] = rgb("#d6927a")
    for _ in range(22):  # hairs
        x, y = int(rng.integers(2, W - 2)), int(rng.integers(0, H - 6))
        for i in range(5):
            img[y + i, min(W - 1, x + i // 2)] = rgb("#6b4a3a")
    return img


def epidermis(rng):
    img = canvas("#f3c3a8")
    shades = ["#f6cdb4", "#eeb79c", "#e9ab90", "#e09c82", "#d48a72"]
    y = 0
    while y < H:
        band = int(rng.integers(5, 8))
        x = -int(rng.integers(0, 10))
        while x < W:
            cw = int(rng.integers(8, 14))
            color = rgb(shades[min(len(shades) - 1, y * len(shades) // H)])
            img[y:y + band - 1, max(0, x):max(0, x + cw - 1)] = color + rng.integers(-6, 7)
            nx, ny = x + cw // 2, y + band // 2
            if 0 <= nx < W and ny < H:
                img[ny, nx] = rgb("#9b5b4b")
            x += cw
        y += band
    return img


def fat(rng):
    img = canvas("#d9a441")
    for _ in range(170):
        disc(img, int(rng.integers(-4, W + 4)), int(rng.integers(-4, H + 4)),
             int(rng.integers(5, 10)), "#f6d36b", outline="#c48a2c")
    for _ in range(60):
        disc(img, int(rng.integers(0, W)), int(rng.integers(0, H)), 1, "#fff1b0")
    return img


def muscle(rng):
    img = canvas("#9e2a2b")
    x = 0
    while x < W:
        fw = int(rng.integers(5, 9))
        base = rgb(random.choice(["#b83a3a", "#a83234", "#c44545"]))
        img[:, x:x + fw - 1] = base
        img[:, x + fw - 1] = rgb("#6e1a1d")
        offset = int(rng.integers(0, 4))
        img[offset::4, x:x + fw - 1] = base + 22  # striations
        x += fw
    noise(img, rng, 5)
    return img


def vessel(rng):
    img = canvas("#4a0f1a")
    noise(img, rng, 4)
    top, bottom = 60, 154
    img[top - 4:top] = rgb("#c4545c")
    img[bottom:bottom + 4] = rgb("#c4545c")
    img[top:bottom] = rgb("#7a1424")
    for y in range(top, bottom, 6):
        img[y, ::3] = rgb("#8c1d2f")
    return img


def bone(rng):
    img = canvas("#efe6cf")
    noise(img, rng, 5)
    for _ in range(90):  # trabecular holes
        disc(img, int(rng.integers(0, W)), int(rng.integers(0, H)),
             int(rng.integers(2, 6)), "#c9b48a", outline="#b39a6a")
    return img


def marrow(rng):
    img = canvas("#5c1220")
    for _ in range(60):
        disc(img, int(rng.integers(0, W)), int(rng.integers(0, H)),
             int(rng.integers(6, 12)), "#efe6cf", outline="#c9b48a")
    for _ in range(50):
        disc(img, int(rng.integers(0, W)), int(rng.integers(0, H)), 2, "#a8323e")
    return img


def sprite(size, color, rim, hole=None):
    img = np.zeros((size, size, 4), dtype=np.uint8)
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5
            if d <= c + 0.3:
                col = rim if d > c - 1 else color
                if hole is not None and d <= hole:
                    col = rim
                img[y, x, :3] = rgb(col)
                img[y, x, 3] = 255
    return img


def main(seed=7):
    random.seed(seed)
    for name, fn in [("skin", skin), ("epidermis", epidermis), ("fat", fat), ("muscle", muscle),
                     ("vessel", vessel), ("bone", bone), ("marrow", marrow)]:
        save(fn(np.random.default_rng(seed + len(name))), name)
    Image.fromarray(sprite(9, "#e0303f", "#8e1222", hole=1.5)).save(ART / "rbc.png")
    Image.fromarray(sprite(9, "#f4f1ea", "#b7a9c9", hole=1.6)).save(ART / "wbc.png")
    print(f"art: wrote layers to {ART}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
