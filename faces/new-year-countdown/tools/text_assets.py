"""Render the digits and words of the face as images with a soft shadow.

Usage: python3 -I text_assets.py <font.ttf> <out_drawable_dir>
Writes generated/text_layout.json with the sizes make_xml.py lays the rows out with.

Every number on the face is built from per-digit images chosen by exact integer
Conditions, so nothing depends on the watch's fonts or locale. Digits are tabular
(one cell width per set), so the countdown doesn't jitter as it ticks.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "generated")
sys.path.insert(0, HERE)
from params import DAYS, GOLD, ICON_SIZE, MONTHS, OPTION_ICONS, SETS, WORDS  # noqa: E402

SS = 4          # supersampling
MARGIN = 5      # room for the shadow around every image


def render(font, text, track, colour, cell_w=None):
    """Text image: cap height + margins tall, centred in cell_w if given."""
    cap_top, cap_bot = font.getbbox("H")[1], font.getbbox("H")[3]
    cap = cap_bot - cap_top
    adv = [font.getlength(ch) for ch in text]
    tw = sum(adv) + track * SS * (len(text) - 1)
    w = cell_w * SS if cell_w else tw
    m = MARGIN * SS
    W, H = int(round(w + 2 * m)), int(round(cap + 2 * m))
    W += (-W) % SS
    H += (-H) % SS
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    x = m + (w - tw) / 2
    for ch, a in zip(text, adv):
        d.text((x, m - cap_top), ch, font=font, fill=255)
        x += a + track * SS
    mask = mask.resize((W // SS, H // SS), Image.LANCZOS)
    shadow = mask.filter(ImageFilter.GaussianBlur(2.2))
    sh = np.asarray(shadow, np.float32) / 255 * 0.75
    fg = np.asarray(mask, np.float32) / 255
    a = fg + sh * (1 - fg)
    rgb = np.array(colour, np.float32)[None, None, :] * (fg / np.maximum(a, 1e-6))[..., None]
    img = np.dstack([rgb, a * 255])
    return Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8), "RGBA")


def option_icon(font_path, text):
    """Round Customise icon: the option's name in gold on a dark disc with a gold ring."""
    n = ICON_SIZE * SS
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ring = 3 * SS
    d.ellipse([0, 0, n - 1, n - 1], fill=GOLD + (255,))
    d.ellipse([ring, ring, n - 1 - ring, n - 1 - ring], fill=(10, 16, 42, 255))
    font = ImageFont.truetype(font_path, int(ICON_SIZE * 0.42) * SS)
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    d.text(((n - (r - l)) / 2 - l, (n - (b - t)) / 2 - t), text, font=font, fill=GOLD + (255,))
    return img.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)


def main():
    font_path, out = sys.argv[1], sys.argv[2]
    layout = {"margin": MARGIN, "sets": {}, "words": {}}
    fonts = {}
    for name, (size, colour, track) in SETS.items():
        font = ImageFont.truetype(font_path, size * SS)
        fonts[name] = font
        if name == "giant":
            continue                    # whole numbers only, below
        cell = round(max(font.getlength(str(i)) for i in range(10)) / SS + track)
        colon_w = round(font.getlength(":") / SS + track)
        cap = round((font.getbbox("H")[3] - font.getbbox("H")[1]) / SS)
        for i in range(10):
            render(font, str(i), 0, colour, cell).save(f"{out}/{name}_{i}.png", optimize=True)
        if name in ("time", "hms"):
            render(font, ":", 0, colour, colon_w).save(f"{out}/{name}_colon.png", optimize=True)
        img = Image.open(f"{out}/{name}_0.png")
        layout["sets"][name] = {"cell": cell, "colon": colon_w, "cap": cap, "h": img.height}

    # final ten seconds: whole numbers 1..10 in the giant set
    for k in range(1, 11):
        size, colour, track = SETS["giant"]
        render(fonts["giant"], str(k), track, colour).save(f"{out}/giant_{k}.png", optimize=True)
    layout["giant"] = {str(k): list(Image.open(f"{out}/giant_{k}.png").size) for k in range(1, 11)}

    for res, (text, set_name) in WORDS.items():
        size, colour, track = SETS[set_name]
        img = render(fonts[set_name], text, track, colour)
        img.save(f"{out}/{res}.png", optimize=True)
        layout["words"][res] = list(img.size)

    # weekday and month names share one width so the date row stays centred on the number
    size, colour, track = SETS["date"]
    wd_w = max(render(fonts["date"], s, track, colour).width for s in DAYS) - 2 * MARGIN
    mo_w = max(render(fonts["date"], s, track, colour).width for s in MONTHS) - 2 * MARGIN
    for i, s in enumerate(DAYS, start=1):
        img = render(fonts["date"], s, track, colour)
        pad = Image.new("RGBA", (wd_w + 2 * MARGIN, img.height))
        pad.paste(img, (pad.width - img.width, 0))          # right-aligned
        pad.save(f"{out}/wd_{i}.png", optimize=True)
    for i, s in enumerate(MONTHS, start=1):
        img = render(fonts["date"], s, track, colour)
        pad = Image.new("RGBA", (mo_w + 2 * MARGIN, img.height))
        pad.paste(img, (0, 0))                              # left-aligned
        pad.save(f"{out}/mon_{i}.png", optimize=True)
    layout["weekday_w"], layout["month_w"] = wd_w, mo_w
    for res, text in OPTION_ICONS.items():
        option_icon(font_path, text).save(f"{out}/{res}.png", optimize=True)
    os.makedirs(GEN, exist_ok=True)
    json.dump(layout, open(os.path.join(GEN, "text_layout.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
