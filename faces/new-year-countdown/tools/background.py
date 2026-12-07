"""Render the night sky and the city skyline the fireworks rise from behind.

Usage: python3 -I background.py <out_drawable_dir>

sky.png      deep blue gradient with a warm glow over the city and a field of stars
skyline.png  silhouetted towers with a scatter of lit windows (drawn above the fireworks,
             so rockets climb from behind the buildings)
Both are hidden in always-on mode, which shows only dim text on black.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from params import CANVAS, SKYLINE_TOP  # noqa: E402

N = CANVAS
rng = np.random.default_rng(31)


def to_img(rgb, a=None):
    a = np.ones(rgb.shape[:2]) if a is None else a
    arr = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    return Image.fromarray(np.round(arr * 255).astype(np.uint8), "RGBA")


def sky(out):
    y = (np.arange(N) / (N - 1))[:, None, None]
    top = np.array([3, 5, 16]) / 255
    mid = np.array([10, 16, 42]) / 255
    low = np.array([30, 30, 62]) / 255
    t = np.clip(y / 0.78, 0, 1)
    rgb = top * (1 - t) ** 1.6 + mid * (1 - (1 - t) ** 1.6)
    glow = np.clip((y - 0.55) / 0.3, 0, 1) ** 2
    rgb = rgb * (1 - glow) + low * glow + np.array([0.10, 0.05, 0.02]) * glow ** 2
    rgb = np.broadcast_to(rgb, (N, N, 3)).copy()
    # stars: many faint, a few bright ones with a small glow; fewer towards the city glow
    n = 260
    sx, sy = rng.uniform(0, N, n), rng.uniform(0, N * 0.8, n)
    keep = rng.random(n) > sy / (N * 0.8)
    sx, sy = sx[keep], sy[keep]
    mag = rng.random(len(sx)) ** 4
    star = np.zeros((N, N))
    for x, yy, m in zip(sx, sy, mag):
        xi, yi = int(x), int(yy)
        star[yi, xi] += 0.25 + 0.75 * m
    halo = np.asarray(Image.fromarray((np.clip(star, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    tint = rng.uniform(-1, 1, (N, N, 1)) * 0.08
    s = (star * 0.75 + halo * 1.6)[..., None]
    rgb += s * (np.array([0.92, 0.95, 1.0]) + tint * np.array([1, 0, -1]))
    to_img(rgb).save(f"{out}/sky.png", optimize=True)


def skyline(out):
    S = 4
    W, H = N * S, N * S
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    lit = []
    x = -10 * S
    base = N * S
    while x < W:
        w = int(rng.uniform(16, 38) * S)
        # taller towards the middle, so the round screen frames them
        c = abs((x + w / 2) / W - 0.5) * 2
        h = (rng.uniform(26, 62) + 34 * (1 - c) ** 2) * S
        top = base - h - (1 - c) * 6 * S
        top = max(top, SKYLINE_TOP * S + rng.uniform(0, 8) * S)
        d.rectangle([x, top, x + w, base], fill=255)
        kind = rng.random()
        if kind < 0.25:      # stepped top
            d.rectangle([x + w * 0.25, top - 7 * S, x + w * 0.75, top], fill=255)
        elif kind < 0.4:     # antenna
            d.rectangle([x + w / 2 - S, top - 18 * S, x + w / 2 + S, top], fill=255)
            lit.append((x + w / 2, top - 18 * S, "red"))
        elif kind < 0.5:     # pitched roof
            d.polygon([(x, top), (x + w / 2, top - 10 * S), (x + w, top)], fill=255)
        # windows
        for wy in np.arange(top + 5 * S, base - 3 * S, 5 * S):
            for wx in np.arange(x + 3 * S, x + w - 3 * S, 4 * S):
                if rng.random() < 0.16:
                    lit.append((wx, wy, "win"))
        x += w + int(rng.uniform(-2, 3) * S)
    m = np.asarray(mask.resize((N, N), Image.LANCZOS), np.float32) / 255
    body = np.array([4, 6, 14]) / 255 + np.zeros((N, N, 3))
    win = np.zeros((N, N, 3))
    for (wx, wy, k) in lit:
        xi, yi = int(wx / S), int(wy / S)
        if 0 <= xi < N - 1 and 0 <= yi < N - 1:
            if k == "red":
                win[yi, xi] += np.array([1.0, 0.15, 0.1]) * 0.9
            else:
                win[yi, xi:xi + 2] += np.array([1.0, 0.78, 0.45]) * rng.uniform(0.25, 0.6)
    rgb = body + win * m[..., None]
    to_img(rgb, m).save(f"{out}/skyline.png", optimize=True)


if __name__ == "__main__":
    sky(sys.argv[1])
    skyline(sys.argv[1])
