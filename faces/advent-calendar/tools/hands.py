"""Candy-striped hands, a gold second hand with a bauble, and the holly centre cap.

Usage: python3 -I hands.py <out_dir>

Writes hour.png, minute.png, second.png, a soft shadow for each (*_shadow.png), cap.png
and generated/hands.json with each hand's size and pivot for make_xml.py. Every hand
points to 12 o'clock with its pivot at (pivot_x, pivot_y) in the image.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from params import (GOLD, HOUR_LEN, HOUR_TAIL, HOUR_W, MIN_LEN, MIN_TAIL, MIN_W, SEC_LEN, SEC_TAIL,  # noqa: E402
                    SEC_W, SS)

PAD = 6          # room around each hand for its shadow's blur
RED, WHITE, EDGE = (206, 30, 40), (252, 250, 246), (96, 18, 22)


def to_rgba(rgb, mask):
    return Image.merge("RGBA", (*Image.new("RGB", mask.size, rgb).split(), mask))


def candy_cane(length, tail, w):
    """A red-and-white striped stick pointing up, rounded at both ends."""
    W = round(PAD * 2 + w)
    H = round(PAD * 2 + length + tail + w)
    cx = W / 2
    pivot_y = PAD + w / 2 + length
    s = SS
    y_tip, y_end = PAD + w / 2, pivot_y + tail
    m = Image.new("L", (W * s, H * s), 0)
    d = ImageDraw.Draw(m)
    d.line([(cx * s, y_tip * s), (cx * s, y_end * s)], fill=255, width=round(w * s))
    for y in (y_tip, y_end):
        d.ellipse([(cx - w / 2) * s, (y - w / 2) * s, (cx + w / 2) * s, (y + w / 2) * s], fill=255)

    # diagonal stripes
    yy, xx = np.mgrid[0:H * s, 0:W * s].astype(np.float32) / s
    period = w * 1.15
    on = ((xx + yy) % period) < period * 0.42
    rgb = np.where(on[..., None], np.array(RED, np.float32), np.array(WHITE, np.float32))
    # round shading: brighter along the middle of the band
    b = np.asarray(m.filter(ImageFilter.GaussianBlur(w * s * 0.33)), np.float32) / 255
    rgb *= (0.62 + 0.38 * np.clip(b * 1.6 - 0.2, 0, 1))[..., None]
    img = Image.fromarray(np.dstack([rgb.clip(0, 255).astype(np.uint8), np.asarray(m)]), "RGBA")
    # a glossy highlight down the shaft
    hl = Image.new("L", m.size, 0)
    hx = cx - w * 0.2
    ImageDraw.Draw(hl).line([(hx * s, (y_tip + w * 0.4) * s), (hx * s, (y_end - w * 0.4) * s)], fill=150,
                            width=max(1, round(w * 0.16 * s)))
    img.alpha_composite(to_rgba((255, 255, 255), ImageChops.multiply(hl, m)))
    # a thin dark edge
    edge = m.filter(ImageFilter.MaxFilter(2 * round(0.6 * s) + 1))
    out = to_rgba(EDGE, edge)
    out.alpha_composite(img)
    out = out.resize((W, H), Image.LANCZOS)
    return out, (cx, pivot_y)


def second_hand():
    w = SEC_W
    br = 6.5                                         # bauble radius
    W = round(PAD * 2 + 2 * br + 2)
    H = round(PAD * 2 + SEC_LEN + SEC_TAIL + br)
    cx = W / 2
    pivot_y = PAD + SEC_LEN
    s = SS
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y_end = pivot_y + SEC_TAIL
    d.line([(cx * s, PAD * s), (cx * s, y_end * s)], fill=(120, 80, 20), width=round((w + 1.2) * s))
    d.line([(cx * s, PAD * s), (cx * s, y_end * s)], fill=GOLD, width=round(w * s))
    # a little red bauble on the tail, hanging from a gold cap
    by = y_end + br * 0.6
    d.rectangle([(cx - 2.2) * s, (by - br - 2.5) * s, (cx + 2.2) * s, (by - br + 1) * s], fill=(200, 150, 50))
    d.ellipse([(cx - br - 0.7) * s, (by - br - 0.7) * s, (cx + br + 0.7) * s, (by + br + 0.7) * s], fill=EDGE)
    d.ellipse([(cx - br) * s, (by - br) * s, (cx + br) * s, (by + br) * s], fill=(222, 36, 44))
    d.ellipse([(cx - br * 0.6) * s, (by - br * 0.65) * s, (cx - br * 0.05) * s, (by - br * 0.1) * s],
              fill=(255, 220, 220))
    return img.resize((W, H), Image.LANCZOS), (cx, pivot_y)


def cap():
    n, s = 34, SS
    img = Image.new("RGBA", (n * s, n * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = n / 2
    for a in (-30, 150, 60, 240):
        pts = []
        for i in range(17):
            t = i / 16
            hw = 4.2 * math.sin(math.pi * t) ** 0.7 * (1.0 if i % 2 else 0.6)
            pts.append((t * 15, -hw))
        pts += [(x, -y) for x, y in reversed(pts[1:-1])]
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        poly = [((c + x * ca - y * sa) * s, (c + x * sa + y * ca) * s) for x, y in pts]
        d.polygon(poly, fill=(40, 128, 64) if a % 180 else (30, 100, 52), outline=(20, 50, 28), width=s)
    for dx, dy, r in ((-2.6, -1.2, 4.0), (2.6, -1.2, 4.0), (0, 2.8, 4.0)):
        x, y = c + dx, c + dy
        d.ellipse([(x - r - 0.6) * s, (y - r - 0.6) * s, (x + r + 0.6) * s, (y + r + 0.6) * s], fill=EDGE)
        d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=(226, 34, 44))
        d.ellipse([(x - r * 0.6) * s, (y - r * 0.6) * s, (x - r * 0.1) * s, (y - r * 0.1) * s], fill=(255, 210, 210))
    return img.resize((n, n), Image.LANCZOS)


def shadow(img):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: v * 110 // 255)
    return to_rgba((0, 0, 0), a)


def main():
    out = sys.argv[1]
    info = {}
    for name, (img, (px, py)) in (("hour", candy_cane(HOUR_LEN, HOUR_TAIL, HOUR_W)),
                                  ("minute", candy_cane(MIN_LEN, MIN_TAIL, MIN_W)),
                                  ("second", second_hand())):
        img.save(os.path.join(out, f"{name}.png"))
        shadow(img).save(os.path.join(out, f"{name}_shadow.png"))
        info[name] = {"w": img.width, "h": img.height, "px": px, "py": py}
    c = cap()
    c.save(os.path.join(out, "cap.png"))
    info["cap"] = {"w": c.width, "h": c.height}
    gen = os.path.join(HERE, "generated")
    os.makedirs(gen, exist_ok=True)
    with open(os.path.join(gen, "hands.json"), "w") as f:
        json.dump(info, f, indent=1)


if __name__ == "__main__":
    main()
