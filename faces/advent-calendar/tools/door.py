"""Today's door: an opening and a closing animation per day, plus stills and a dim
always-on version.

Usage: python3 -I door.py <font> <out_dir> [--stills <dir>] [--days 23-24]

For day NN it writes:
    door_NN_open.webp    the door swinging open on its left hinge, in perspective
    door_NN_close.webp   the door swinging shut
    door_NN_closed.png   the closed door (thumbnail: shown before the first tap, and
                         after the closing animation)
    door_NN_opened.png   the open door on the day's picture (shown after opening)
    amb_NN.png           the always-on door outline and number
The frame lists and timing are in params.py.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pictures  # noqa: E402
from params import (ANIM_H, ANIM_PAD_L, ANIM_PAD_Y, ANIM_W, ANIM_X, ANIM_Y, CENTER, CLOSE_STEPS,  # noqa: E402
                    CREAM, DOOR_H, DOOR_STYLES, DOOR_W, DOOR_X, DOOR_Y, EYE, GOLD, GOLD_DARK, NUMBER_RAISE,
                    OPEN_DEG, OPEN_STEPS, PIC_INSET, SEED, SS, T_FRAME)

DW, DH = DOOR_W * SS, DOOR_H * SS
AW, AH = ANIM_W * SS, ANIM_H * SS
OX, OY = ANIM_PAD_L * SS, ANIM_PAD_Y * SS      # door's top-left inside the animation box
INK = (52, 28, 22)


def paper(size, base, amount, seed):
    """A flat colour with a little paper grain."""
    rng = np.random.default_rng(seed)
    w, h = size
    g = rng.normal(0, 1, (h // 8 + 1, w // 8 + 1)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   np.float32) - 128
    fine = rng.normal(0, 1, (h, w)).astype(np.float32) * 2.5
    shade = np.linspace(1.04, 0.94, h, dtype=np.float32)[:, None]
    rgb = np.array(base, np.float32)[None, None, :] * shade[..., None] + ((g * amount / 40) + fine)[..., None]
    return Image.fromarray(np.dstack([rgb.clip(0, 255).astype(np.uint8), np.full((h, w), 255, np.uint8)]), "RGBA")


def number_layer(font_path, day, size_px, fill, outline, shadow=True, raise_px=0):
    """The day's number in the festive font, centred in a door-sized RGBA layer."""
    font = ImageFont.truetype(font_path, size_px)
    text = str(day)
    layer = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    l, t, r, b = d.textbbox((0, 0), text, font=font, stroke_width=0)
    x, y = (DW - (r - l)) / 2 - l, (DH - (b - t)) / 2 - t - raise_px * SS
    sw = 4 * SS
    if shadow:
        sh = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x + 3 * SS, y + 4 * SS), text, font=font, fill=(0, 0, 0, 150),
                                stroke_width=sw, stroke_fill=(0, 0, 0, 150))
        layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3 * SS)))
    d.text((x, y), text, font=font, fill=outline, stroke_width=sw, stroke_fill=outline)
    if isinstance(fill, Image.Image):
        m = Image.new("L", (DW, DH), 0)
        ImageDraw.Draw(m).text((x, y), text, font=font, fill=255)
        f = fill.copy()
        f.putalpha(m)
        layer.alpha_composite(f)
    else:
        d.text((x, y), text, font=font, fill=fill)
    return layer


def gold_gradient():
    top, bot = np.array((255, 232, 150), np.float32), np.array(GOLD_DARK, np.float32) * 1.3
    t = np.linspace(0, 1, DH, dtype=np.float32)[:, None, None]
    rgb = (top * (1 - t) + bot.clip(0, 255) * t) * np.ones((1, DW, 1), np.float32)
    # a bright band through the middle, like foil
    band = np.exp(-((np.linspace(0, 1, DH) - (0.44 - NUMBER_RAISE / DOOR_H)) / 0.06) ** 2)[:, None, None] * 50
    rgb = (rgb + band).clip(0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, np.full((DH, DW), 255, np.uint8)]), "RGBA")


def door_face(font_path, day):
    card, edge, line = DOOR_STYLES[(day - 1) % len(DOOR_STYLES)]
    img = paper((DW, DH), card, 4, SEED + day)
    d = ImageDraw.Draw(img)
    # a faint printed pattern of dots
    rng = np.random.default_rng(SEED * 7 + day)
    lighter = tuple(min(255, c + 26) for c in card)
    for _ in range(46):
        x, y, r = rng.uniform(0, DW), rng.uniform(0, DH), rng.uniform(1.2, 2.6) * SS
        d.ellipse([x - r, y - r, x + r, y + r], fill=lighter)
    # border: a fine gold double line with rounded corners
    for inset, w in ((9, 1.6), (13, 0.8)):
        d.rounded_rectangle([inset * SS, inset * SS, DW - inset * SS, DH - inset * SS], radius=(10 - inset // 4) * SS,
                            outline=line, width=round(w * SS))
    # holly sprigs in two corners
    for cx, cy, flip in ((24, 24, 1), (DOOR_W - 24, DOOR_H - 24, -1)):
        for a in (-35, 55):
            pts = pictures.holly_leaf(0, 0, 15, 7, a + (180 if flip < 0 else 0), 3)
            d.polygon([((cx + x * 1.0) * SS, (cy + y * 1.0) * SS) for x, y in
                       [(px + 6 * flip * math.cos(math.radians(a)), py + 6 * flip * math.sin(math.radians(a)))
                        for px, py in pts]], fill=(52, 150, 78), outline=INK, width=SS)
        for dx, dy in ((0, 0), (3.5 * flip, 1.5), (1 * flip, 3.8)):
            r = 2.4 * SS
            d.ellipse([(cx + dx) * SS - r, (cy + dy) * SS - r, (cx + dx) * SS + r, (cy + dy) * SS + r],
                      fill=(220, 36, 44), outline=INK, width=round(0.6 * SS))
    # the number
    img.alpha_composite(number_layer(font_path, day, 100 * SS, gold_gradient(), INK, raise_px=NUMBER_RAISE))
    # a thumb notch on the opening edge
    r = 7 * SS
    d.pieslice([DW - r, DH / 2 - r, DW + r, DH / 2 + r], 90, 270, fill=edge)
    # soft darkening at the edges, as printed card
    vig = Image.new("L", (DW, DH), 0)
    ImageDraw.Draw(vig).rectangle([0, 0, DW - 1, DH - 1], outline=255, width=3 * SS)
    vig = vig.filter(ImageFilter.GaussianBlur(3 * SS))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (DW, DH), edge).split(), vig.point(lambda v: v * 3 // 4))))
    return img


def door_back(day):
    img = paper((DW, DH), (236, 228, 212), 14, SEED + 100 + day)
    vig = Image.new("L", (DW, DH), 0)
    ImageDraw.Draw(vig).rectangle([0, 0, DW - 1, DH - 1], outline=255, width=3 * SS)
    vig = vig.filter(ImageFilter.GaussianBlur(4 * SS))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (DW, DH), (150, 136, 116)).split(), vig)))
    return img


def opening(day):
    """The hole behind the door: cream card, the picture, and the shadow of the board's edge."""
    img = paper((DW, DH), CREAM, 8, SEED + 200 + day)
    glow = Image.new("L", (DW, DH), 0)
    ImageDraw.Draw(glow).ellipse([DW * 0.1, DH * 0.15, DW * 0.9, DH * 0.85], fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(20 * SS))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (DW, DH), (255, 252, 240)).split(),
                                             glow.point(lambda v: v // 2))))
    pic = pictures.picture(day)
    img.alpha_composite(pic, (PIC_INSET * SS, PIC_INSET * SS))
    # the cut edge of the board casts a shadow down and to the right into the hole
    sh = Image.new("L", (DW, DH), 255)
    ImageDraw.Draw(sh).rectangle([4 * SS, 5 * SS, DW + 40, DH + 40], fill=0)
    sh = sh.filter(ImageFilter.GaussianBlur(3 * SS))
    img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (DW, DH), (40, 24, 16)).split(),
                                             sh.point(lambda v: v * 150 // 255))))
    return img


# ------------------------------------------------------------------ perspective
def project(u, v, theta):
    """Door point (u along from the hinge, v down from the top, canvas px) -> animation px at SS."""
    X = DOOR_X + u * math.cos(theta)
    Z = u * math.sin(theta)
    Y = DOOR_Y + v
    s = EYE / (EYE - Z)
    sx, sy = CENTER + (X - CENTER) * s, CENTER + (Y - CENTER) * s
    return ((sx - ANIM_X) * SS, (sy - ANIM_Y) * SS)


def perspective_coeffs(dst, src):
    """Coefficients for Image.transform(PERSPECTIVE): output (dst) -> input (src) points."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B += [u, v]
    return np.linalg.solve(np.array(A, np.float64), np.array(B, np.float64)).tolist()


def door_quad(theta):
    return [project(0, 0, theta), project(DOOR_W, 0, theta), project(DOOR_W, DOOR_H, theta), project(0, DOOR_H, theta)]


def frame(theta, face, back, hole):
    out = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    if theta > 0:
        out.alpha_composite(hole, (OX, OY))
    quad = door_quad(theta)
    if theta > 0:
        # soft shadow of the open door, falling down and to the right
        sh = Image.new("L", (AW // 4, AH // 4), 0)
        off = 3 * SS * math.sin(theta)
        ImageDraw.Draw(sh).polygon([((x + off * 2) / 4, (y + off) / 4) for x, y in quad], fill=110)
        sh = sh.filter(ImageFilter.GaussianBlur(2.5)).resize((AW, AH), Image.BILINEAR)
        out.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (AW, AH), (20, 10, 6)).split(), sh)))
    front = theta <= math.pi / 2
    tex = face if front else back.transpose(Image.FLIP_LEFT_RIGHT)
    if front:
        k = 0.72 + 0.28 * math.cos(theta)      # the face turns away from the light
    else:
        k = 0.80 + 0.12 * -math.cos(theta)
    if k < 0.999:
        rgb = Image.eval(tex.convert("RGB"), lambda c: round(c * k))
        tex = Image.merge("RGBA", (*rgb.split(), tex.getchannel("A")))
    src = [(0, 0), (DW, 0), (DW, DH), (0, DH)]
    if theta == 0:
        out.alpha_composite(tex, (OX, OY))
    else:
        warped = tex.transform((AW, AH), Image.PERSPECTIVE, perspective_coeffs(quad, src), Image.BICUBIC)
        out.alpha_composite(warped)
        # the door's top and opening edges, as a thin dark line
        ImageDraw.Draw(out).line([quad[0], quad[1], quad[2], quad[3]], fill=(*INK, 200), width=round(0.8 * SS))
    # the cut in the board around the door
    ImageDraw.Draw(out).rectangle([OX, OY, OX + DW, OY + DH], outline=(*INK, 230), width=round(1.1 * SS))
    return out.resize((ANIM_W, ANIM_H), Image.LANCZOS)


def angles(steps):
    return [f * math.radians(OPEN_DEG) for f in steps]


def ambient(font_path, day):
    img = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([SS, SS, DW - SS, DH - SS], radius=3 * SS, outline=(92, 92, 92),
                                          width=round(1.6 * SS))
    img.alpha_composite(number_layer(font_path, day, 100 * SS, (24, 24, 24), (120, 120, 120), shadow=False,
                                   raise_px=NUMBER_RAISE))
    return img.resize((DOOR_W, DOOR_H), Image.LANCZOS)


def check_bounds():
    th = math.radians(OPEN_DEG)
    pts = [p for f in OPEN_STEPS + CLOSE_STEPS if f > 0 for p in door_quad(f * th)]
    xs, ys = [p[0] / SS for p in pts], [p[1] / SS for p in pts]
    assert min(xs) >= 0 and max(xs) <= ANIM_W and min(ys) >= 0 and max(ys) <= ANIM_H, \
        f"door leaves the animation box: x {min(xs):.1f}..{max(xs):.1f}, y {min(ys):.1f}..{max(ys):.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("font")
    ap.add_argument("out")
    ap.add_argument("--stills")
    ap.add_argument("--days", default="1-24")
    a = ap.parse_args()
    check_bounds()
    lo, hi = (int(x) for x in a.days.split("-"))
    total = 0
    for day in range(lo, hi + 1):
        face, back, hole = door_face(a.font, day), door_back(day), opening(day)
        cache = {}
        for kind, steps in (("open", OPEN_STEPS), ("close", CLOSE_STEPS)):
            frames = []
            for t in angles(steps):
                if t not in cache:
                    cache[t] = frame(t, face, back, hole)
                frames.append(cache[t])
            path = os.path.join(a.out, f"door_{day:02d}_{kind}.webp")
            frames[0].save(path, save_all=True, append_images=frames[1:], duration=T_FRAME, loop=1, lossless=False,
                           quality=88, method=6, alpha_quality=100, minimize_size=False, allow_mixed=False)
            total += os.path.getsize(path)
            if a.stills:
                os.makedirs(a.stills, exist_ok=True)
                for i, f in enumerate(frames):
                    f.save(os.path.join(a.stills, f"door_{day:02d}_{kind}_{i:02d}.png"))
        cache[0.0].save(os.path.join(a.out, f"door_{day:02d}_closed.png"))
        cache[angles([1.0])[0]].save(os.path.join(a.out, f"door_{day:02d}_opened.png"))
        ambient(a.font, day).save(os.path.join(a.out, f"amb_{day:02d}.png"))
    n = len(OPEN_STEPS) + len(CLOSE_STEPS) + 2
    mem = ANIM_W * ANIM_H * 4 * n * (hi - lo + 1) / 1e6
    print(f"doors: {hi - lo + 1} x ({len(OPEN_STEPS)} + {len(CLOSE_STEPS)} frames + 2 stills) at {ANIM_W}x{ANIM_H}, "
          f"{total / 1e6:.2f} MB of WebP, {mem:.0f} MB in Google's memory-footprint count")


if __name__ == "__main__":
    main()
