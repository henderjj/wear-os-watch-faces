"""The advent calendar around today's door, and the hour markers.

Usage: python3 -I background.py <font> <out_dir>

Writes board.png (the calendar, in focus near the middle and softly blurred towards the
edge, with gold bauble hour markers) and amb_markers.png (grey dots for always-on).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from params import CANVAS, CENTER, DOOR_STYLES, GOLD, SEED, SS  # noqa: E402

N = CANVAS * SS
INK = (52, 28, 22)

# Neighbouring doors: (x0, y0, x1, y1) in canvas px, number, style index or None for a
# door printed on the picture itself. Their numbers end up blurred by the focus effect.
NEIGHBOURS = [
    ((24, 40, 128, 126), 7, 0), ((146, 6, 238, 118), 15, None), ((252, 16, 320, 120), 2, 1),
    ((336, 50, 432, 160), 19, None), ((318, 176, 414, 292), 11, 3), ((330, 308, 428, 402), 4, None),
    ((236, 330, 320, 444), 21, 0), ((126, 328, 224, 434), 9, 1), ((28, 318, 114, 410), 13, None),
    ((14, 150, 132, 302), 17, 2),
]


def scene(rng):
    """A winter village at night: sky, snow, hills, houses, trees."""
    y = np.linspace(0, 1, N, dtype=np.float32)[:, None]
    top, bot = np.array((14, 24, 58), np.float32), np.array((46, 74, 128), np.float32)
    sky = top * (1 - y[..., None]) + bot * y[..., None]
    img = Image.fromarray(np.broadcast_to(sky, (N, N, 3)).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    # stars of snow in the sky
    for _ in range(260):
        x, yy, r = rng.uniform(0, N), rng.uniform(0, N * 0.7), rng.uniform(1.5, 4.5) * SS / 2
        a = int(rng.uniform(120, 230))
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=(235, 242, 255, a))
    # a moon
    d.ellipse([N * 0.70, N * 0.07, N * 0.80, N * 0.17], fill=(250, 244, 214))
    # rolling hills
    for base, amp, col, ph in ((0.62, 0.05, (196, 212, 236), 0.4), (0.70, 0.04, (220, 230, 246), 1.9),
                               (0.80, 0.03, (240, 245, 252), 3.1)):
        pts = [(x, N * (base + amp * math.sin(x / N * 6.3 + ph))) for x in np.linspace(0, N, 60)]
        d.polygon(pts + [(N, N), (0, N)], fill=col)
    # houses with lit windows
    for hx, hy, hw, hh, col in ((0.06, 0.66, 0.12, 0.10, (150, 60, 52)), (0.22, 0.70, 0.10, 0.08, (60, 90, 120)),
                                (0.64, 0.68, 0.13, 0.10, (130, 84, 52)), (0.82, 0.72, 0.11, 0.08, (150, 60, 52)),
                                (0.40, 0.80, 0.12, 0.09, (70, 110, 80))):
        x0, y0, w, h = hx * N, hy * N, hw * N, hh * N
        d.rectangle([x0, y0, x0 + w, y0 + h], fill=col)
        d.polygon([(x0 - w * 0.1, y0), (x0 + w / 2, y0 - h * 0.7), (x0 + w * 1.1, y0)], fill=(246, 248, 252))
        for i in range(2):
            wx = x0 + w * (0.22 + 0.4 * i)
            d.rectangle([wx, y0 + h * 0.3, wx + w * 0.18, y0 + h * 0.55], fill=(255, 214, 120))
    # pine trees with snow
    for tx, ty, s in ((0.18, 0.62, 0.08), (0.33, 0.70, 0.06), (0.55, 0.64, 0.09), (0.93, 0.64, 0.07),
                      (0.02, 0.78, 0.07), (0.58, 0.86, 0.06), (0.88, 0.86, 0.07)):
        x, yb, h = tx * N, ty * N, s * N
        for k in range(3):
            w = h * (0.55 - k * 0.12)
            y1 = yb - k * h * 0.28
            d.polygon([(x - w / 2, y1), (x, y1 - h * 0.5), (x + w / 2, y1)], fill=(24, 84, 52))
            d.polygon([(x - w / 4, y1 - h * 0.25), (x, y1 - h * 0.5), (x + w / 4, y1 - h * 0.25)], fill=(236, 242, 250))
    return img


def neighbours(img, font_path, rng):
    d = ImageDraw.Draw(img)
    for (x0, y0, x1, y1), num, style in NEIGHBOURS:
        box = [x0 * SS, y0 * SS, x1 * SS, y1 * SS]
        w, h = (x1 - x0) * SS, (y1 - y0) * SS
        if style is not None:
            card, edge, line = DOOR_STYLES[style]
            d.rectangle(box, fill=card)
            i = 7 * SS
            d.rounded_rectangle([box[0] + i, box[1] + i, box[2] - i, box[3] - i], radius=6 * SS, outline=line,
                                width=round(1.4 * SS))
            colour = GOLD
        else:
            colour = (255, 246, 224)
        d.rectangle(box, outline=INK, width=round(1.2 * SS))
        size = int(min(w, h) * 0.62)
        font = ImageFont.truetype(font_path, size)
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        d.text((cx, cy), str(num), font=font, anchor="mm", fill=colour, stroke_width=3 * SS, stroke_fill=INK)


def bauble(d, cx, cy, r, gold=True):
    body = GOLD if gold else (214, 42, 48)
    d.ellipse([cx - r - 1.2 * SS, cy - r - 1.2 * SS, cx + r + 1.2 * SS, cy + r + 1.2 * SS], fill=INK)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=body)
    hr = r * 0.32
    d.ellipse([cx - r * 0.38 - hr, cy - r * 0.38 - hr, cx - r * 0.38 + hr, cy - r * 0.38 + hr], fill=(255, 250, 230))


def markers(ambient=False):
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for h in range(12):
        a = math.radians(h * 30 - 90)
        major = h % 3 == 0
        rr = 207 * SS
        cx, cy = N / 2 + rr * math.cos(a), N / 2 + rr * math.sin(a)
        if ambient:
            r = (4.5 if major else 3) * SS
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(130, 130, 130))
        else:
            bauble(d, cx, cy, (7.5 if major else 5.5) * SS, gold=not (h == 0))
    return img.resize((CANVAS, CANVAS), Image.LANCZOS)


def main():
    font_path, out = sys.argv[1], sys.argv[2]
    rng = np.random.default_rng(SEED)
    img = scene(rng)
    neighbours(img, font_path, rng)
    sharp = img.resize((CANVAS, CANVAS), Image.LANCZOS)
    soft = sharp.filter(ImageFilter.GaussianBlur(5))
    yy, xx = np.mgrid[0:CANVAS, 0:CANVAS].astype(np.float32)
    r = np.hypot(xx - CENTER + 0.5, yy - CENTER + 0.5)
    t = np.clip((r - 100) / 75, 0, 1)[..., None]
    t = t * t * (3 - 2 * t)
    a, b = np.asarray(sharp, np.float32), np.asarray(soft, np.float32)
    mix = a * (1 - t) + b * t
    mix[..., :3] *= 1 - 0.22 * t        # out of focus is also a little darker
    # darken towards the rim, so the markers and hands stand out
    v = np.clip((r - 150) / 75, 0, 1)[..., None]
    mix[..., :3] *= 1 - 0.45 * v * v
    board = Image.fromarray(mix.clip(0, 255).astype(np.uint8), "RGBA")
    board.alpha_composite(markers())
    board.save(os.path.join(out, "board.png"))
    markers(ambient=True).save(os.path.join(out, "amb_markers.png"))


if __name__ == "__main__":
    main()
