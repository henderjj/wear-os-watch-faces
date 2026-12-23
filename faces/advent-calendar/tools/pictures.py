"""The 24 pictures behind the doors: generic, non-religious Christmas things.

Usage: python3 -I pictures.py <out_dir> [contact_sheet.png]

Each picture is drawn at 4x in a 100-unit-wide box (about 119 units tall) as a set of
flat shapes. Every shape gets a dark outline, like a printed sticker, so the pictures
read clearly at watch size. pictures() returns {day: RGBA image at 4x}.
"""
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from params import DOOR_H, DOOR_W, PIC_INSET, SS  # noqa: E402

PW, PH = (DOOR_W - 2 * PIC_INSET) * SS, (DOOR_H - 2 * PIC_INSET) * SS
U = PW / 100.0

OUT = (58, 34, 30)
RED, DRED = (214, 42, 48), (160, 24, 34)
GREEN, DGREEN = (46, 140, 70), (28, 96, 50)
GOLD, DGOLD = (242, 190, 70), (196, 140, 40)
WHITE, SNOW = (252, 250, 246), (232, 242, 252)
BROWN, DBROWN, TAN = (160, 100, 56), (110, 66, 36), (222, 184, 140)
GINGER = (196, 120, 62)
BLUE, LBLUE, NAVY = (66, 128, 206), (176, 214, 242), (40, 58, 110)
ORANGE, BLACK, SKIN, PINK = (240, 132, 40), (40, 42, 52), (246, 208, 172), (238, 140, 150)


def rot(pts, cx, cy, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def leaf(cx, cy, length, width, deg):
    """A pointed leaf (two arcs) centred on (cx, cy), pointing along deg."""
    pts = []
    for i in range(21):
        t = i / 20
        pts.append((cx - length / 2 + length * t, cy - width / 2 * math.sin(math.pi * t)))
    for i in range(19, 0, -1):
        t = i / 20
        pts.append((cx - length / 2 + length * t, cy + width / 2 * math.sin(math.pi * t)))
    return rot(pts, cx, cy, deg)


def holly_leaf(cx, cy, length, width, deg, spikes=4):
    """A holly leaf: a leaf outline with spikes and notches along both sides."""
    n = spikes * 2
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        hw = width / 2 * math.sin(math.pi * t) ** 0.7 * (1.0 if i % 2 else 0.62)
        x = cx - length / 2 + length * t
        top.append((x, cy - hw))
        bot.append((x, cy + hw))
    return rot(top + bot[::-1][1:-1], cx, cy, deg)


def bell_poly(cx, top, h, w, deg):
    left, right = [], []
    for i in range(21):
        t = i / 20
        hw = w * (0.18 + 0.30 * t + 0.52 * t ** 4)
        if i == 0:
            hw = w * 0.12
        y = top + t * h
        left.append((cx - hw, y))
        right.append((cx + hw, y))
    return rot(left + right[::-1], cx, top + h / 2, deg)


class Pic:
    def __init__(self):
        self.img = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))

    # ---------------------------------------------------------- primitives (units)
    @staticmethod
    def p(x, y):
        return (x * U, y * U)

    def prim(self, d, kind, *a):
        if kind == "ell":
            cx, cy, rx, ry = a
            d.ellipse([(cx - rx) * U, (cy - ry) * U, (cx + rx) * U, (cy + ry) * U], fill=255)
        elif kind == "circ":
            cx, cy, r = a
            d.ellipse([(cx - r) * U, (cy - r) * U, (cx + r) * U, (cy + r) * U], fill=255)
        elif kind == "poly":
            d.polygon([self.p(x, y) for x, y in a[0]], fill=255)
        elif kind == "rect":
            x0, y0, x1, y1, r = a
            d.rounded_rectangle([x0 * U, y0 * U, x1 * U, y1 * U], radius=r * U, fill=255)
        elif kind == "line":
            pts, w = a
            d.line([self.p(x, y) for x, y in pts], fill=255, width=max(1, round(w * U)), joint="curve")
            for x, y in (pts[0], pts[-1]):
                d.ellipse([(x - w / 2) * U, (y - w / 2) * U, (x + w / 2) * U, (y + w / 2) * U], fill=255)
        elif kind == "arc":
            cx, cy, r, a0, a1, w = a
            d.arc([(cx - r) * U, (cy - r) * U, (cx + r) * U, (cy + r) * U], a0, a1, fill=255, width=max(1, round(w * U)))
        else:
            raise ValueError(kind)

    def mask(self, prims):
        m = Image.new("L", (PW, PH), 0)
        d = ImageDraw.Draw(m)
        for pr in prims:
            self.prim(d, *pr)
        return m

    def many(self, fill, prims, outline=True, ow=1.15, clip=None, alpha=255):
        m = self.mask(prims)
        if clip is not None:
            m = ImageChops.multiply(m, clip)
        if alpha < 255:
            m = m.point(lambda v: v * alpha // 255)
        if outline:
            r = max(1, round(ow * U))
            om = m.filter(ImageFilter.BoxBlur(r)).point(lambda v: min(255, v * 12))
            self.img.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (PW, PH), OUT).split(), om)))
        if isinstance(fill, Image.Image):
            layer = fill.copy()
            layer.putalpha(ImageChops.multiply(layer.getchannel("A"), m))
        else:
            layer = Image.merge("RGBA", (*Image.new("RGB", (PW, PH), fill[:3]).split(), m))
        self.img.alpha_composite(layer)
        return m

    def one(self, fill, kind, *a, **kw):
        return self.many(fill, [(kind, *a)], **kw)

    def shine(self, cx, cy, rx, ry, clip=None, alpha=150):
        return self.one(WHITE, "ell", cx, cy, rx, ry, outline=False, clip=clip, alpha=alpha)


def stripes(c1, c2, period=9.0, duty=0.45, deg=45):
    """A diagonal stripe texture the size of a picture."""
    import numpy as np
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32) / U
    a = math.radians(deg)
    t = (xx * math.cos(a) + yy * math.sin(a)) % period / period
    on = (t < duty)[..., None]
    rgb = np.where(on, np.array(c1, np.uint8), np.array(c2, np.uint8)).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, np.full((PH, PW), 255, np.uint8)]), "RGBA")


# ============================================================== the pictures
def snowflake(s):
    prims = [("circ", 50, 60, 7)]
    for k in range(6):
        a = math.radians(k * 60 - 90)
        ex, ey = 50 + 38 * math.cos(a), 60 + 38 * math.sin(a)
        prims.append(("line", [(50, 60), (ex, ey)], 5.5))
        for f, L in ((0.5, 13), (0.75, 9)):
            bx, by = 50 + 38 * f * math.cos(a), 60 + 38 * f * math.sin(a)
            for sgn in (-1, 1):
                b = a + sgn * math.radians(45)
                prims.append(("line", [(bx, by), (bx + L * math.cos(b), by + L * math.sin(b))], 4.2))
    s.many(BLUE, prims)
    inner = [("circ", 50, 60, 4)]
    for k in range(6):
        a = math.radians(k * 60 - 90)
        inner.append(("line", [(50, 60), (50 + 35 * math.cos(a), 60 + 35 * math.sin(a))], 1.6))
    s.many(LBLUE, inner, outline=False)


def bauble(s):
    s.one(GOLD, "arc", 50, 20, 6, 180, 360, 2.2, ow=0.9)
    s.one(GOLD, "rect", 42, 21, 58, 31, 2)
    ball = s.one(RED, "circ", 50, 64, 33)
    s.many(GOLD, [("line", [(14 + i * 6, 62 + (4 if i % 2 else -4)) for i in range(13)], 3.2)], clip=ball, ow=0.8)
    s.many(WHITE, [("circ", 30 + i * 10, 80 + (i % 2) * 3, 2.2) for i in range(5)], outline=False, clip=ball)
    s.many(WHITE, [("circ", 30 + i * 10, 46 - (i % 2) * 3, 2.2) for i in range(5)], outline=False, clip=ball)
    s.shine(36, 48, 6, 10, clip=ball)


def candy_cane(s):
    cane = [("line", [(62, 110), (62, 40)], 13), ("arc", 45, 40, 17, 180, 360, 13), ("line", [(28, 40), (28, 52)], 13)]
    m = s.many(stripes(RED, WHITE, 11, 0.42, 45), cane)
    s.many(WHITE, [("line", [(58.5, 104), (58.5, 44)], 2.2)], outline=False, clip=m, alpha=170)
    s.many(GREEN, [("poly", [(62, 66), (46, 58), (48, 74)]), ("poly", [(62, 66), (78, 58), (76, 74)])])
    s.many(GREEN, [("line", [(62, 66), (54, 84)], 4), ("line", [(62, 66), (70, 84)], 4)])
    s.one(DGREEN, "circ", 62, 66, 4.5)


def stocking(s):
    body = [(34, 30), (64, 30), (64, 68), (80, 76), (88, 88), (84, 100), (70, 104), (50, 102), (38, 94), (34, 80)]
    m = s.one(RED, "poly", body)
    s.one(GREEN, "circ", 84, 92, 13, clip=m, ow=0.9)
    s.one(GREEN, "circ", 34, 96, 12, clip=m, ow=0.9)
    s.many(WHITE, [("line", [(30, 46), (70, 46)], 3.5), ("line", [(30, 56), (70, 56)], 3.5)], outline=False, clip=m)
    s.one(WHITE, "arc", 28, 18, 6, 90, 300, 2.5, ow=0.8)
    s.one(WHITE, "rect", 28, 12, 70, 32, 6)
    s.many((238, 230, 220), [("circ", 34 + i * 7, 22 + (i % 2) * 4, 2.4) for i in range(6)], outline=False)


def mittens(s):
    s.one(RED, "line", [(34, 100), (42, 110), (58, 110), (66, 100)], 1.8, ow=0.6)
    for cx, sgn in ((32, -1), (68, 1)):
        m = s.many(BLUE, [("ell", cx + sgn * 13, 62, 7, 11), ("rect", cx - 13, 28, cx + 13, 90, 13)])
        s.many(WHITE, [("circ", cx - 6 + 6 * (i % 3), 44 + 10 * (i // 3) + (3 if i % 2 else 0), 1.9) for i in range(9)],
               outline=False, clip=m)
        s.one(WHITE, "rect", cx - 15, 84, cx + 15, 100, 5)
        s.many((226, 232, 240), [("line", [(cx - 11 + 4 * i, 87), (cx - 11 + 4 * i, 97)], 1.2) for i in range(6)],
               outline=False)


def gingerbread(s):
    s.many(GINGER, [("circ", 50, 28, 15), ("rect", 35, 38, 65, 82, 11), ("line", [(39, 50), (16, 62)], 13),
                    ("line", [(61, 50), (84, 62)], 13), ("line", [(43, 76), (34, 106)], 14),
                    ("line", [(57, 76), (66, 106)], 14)])
    zig = []
    for (x0, y0, x1, y1) in ((14, 56, 22, 68), (78, 56, 86, 68), (28, 98, 41, 102), (59, 102, 72, 98)):
        pts = [(x0 + (x1 - x0) * i / 4, y0 + (y1 - y0) * i / 4 + (1.5 if i % 2 else -1.5)) for i in range(5)]
        zig.append(("line", pts, 1.8))
    zig.append(("arc", 50, 29, 7, 30, 150, 1.8))
    s.many(WHITE, zig, outline=False)
    s.many(OUT, [("circ", 45, 25, 2.2), ("circ", 55, 25, 2.2)], outline=False)
    s.many(RED, [("circ", 50, 50, 3.2), ("circ", 50, 63, 3.2)], ow=0.7)


def holly(s):
    s.one(GREEN, "poly", holly_leaf(32, 66, 46, 22, -25))
    s.one(GREEN, "poly", holly_leaf(68, 66, 46, 22, 205))
    s.one(DGREEN, "poly", holly_leaf(50, 40, 42, 20, -90))
    s.many(DGREEN, [("line", rot([(14, 66), (48, 66)], 32, 66, -25), 1.4),
                    ("line", rot([(50, 66), (86, 66)], 68, 66, 205), 1.4)], outline=False)
    s.one(GREEN, "line", rot([(32, 40), (66, 40)], 50, 40, -90), 1.3, outline=False)
    for cx, cy in ((44, 64), (56, 64), (50, 74)):
        m = s.one(RED, "circ", cx, cy, 7.5)
        s.shine(cx - 2.5, cy - 2.5, 2, 2, clip=m, alpha=190)


def snowman(s):
    s.many(BROWN, [("line", [(34, 58), (14, 46)], 2.6), ("line", [(20, 50), (16, 58)], 2),
                   ("line", [(66, 58), (86, 44)], 2.6), ("line", [(80, 48), (84, 40)], 2)], ow=0.7)
    s.one(SNOW, "circ", 50, 90, 24)
    s.one(SNOW, "circ", 50, 58, 18)
    s.one(SNOW, "circ", 50, 32, 13)
    s.many(RED, [("line", [(37, 45), (63, 45)], 7), ("line", [(59, 46), (64, 62)], 7)])
    s.many(GREEN, [("line", [(60.5, 52), (63, 59)], 1.6)], outline=False)
    s.one(BLACK, "rect", 35, 18, 65, 22, 1.5)
    s.one(BLACK, "rect", 39, 1, 61, 20, 2)
    s.one(RED, "rect", 39, 13, 61, 18, 0, ow=0.6)
    s.one(ORANGE, "poly", [(50, 31), (66, 35), (50, 36)], ow=0.7)
    s.many(BLACK, [("circ", 45, 28, 2), ("circ", 55, 28, 2), ("circ", 50, 56, 2.4), ("circ", 50, 66, 2.4),
                   ("circ", 50, 82, 2.6)], outline=False)
    s.many(BLACK, [("circ", 43 + i * 3.5, 39 + abs(i - 2) * -0.8 + 1.5, 0.9) for i in range(5)], outline=False)


def present(s):
    box = s.one(RED, "rect", 18, 50, 82, 104, 3)
    s.many(GOLD, [("rect", 45, 50, 55, 104, 0), ("rect", 18, 72, 82, 80, 0)], clip=box, ow=0.7)
    lid = s.one(DRED, "rect", 14, 40, 86, 54, 3)
    s.one(GOLD, "rect", 45, 40, 55, 54, 0, clip=lid, ow=0.7)
    s.many(GOLD, [("poly", leaf(38, 31, 24, 14, -15)), ("poly", leaf(62, 31, 24, 14, 15))])
    s.many(GOLD, [("line", [(48, 36), (40, 48)], 4), ("line", [(52, 36), (60, 48)], 4)])
    s.one(DGOLD, "circ", 50, 35, 5.5)
    s.shine(24, 60, 2.5, 6, clip=box, alpha=110)


def cocoa(s):
    s.many((214, 214, 222), [("line", [(36, 30), (32, 22), (37, 14), (33, 6)], 2.8),
                             ("line", [(48, 28), (52, 20), (47, 12), (51, 4)], 2.8),
                             ("line", [(60, 30), (64, 22), (59, 14), (63, 6)], 2.8)], ow=0.6)
    s.one(RED, "arc", 70, 74, 13, -90, 90, 7.5)
    mug = s.many(RED, [("rect", 18, 44, 72, 106, 8)])
    s.many(WHITE, [("line", [(18, 70), (72, 70)], 4), ("line", [(18, 80), (72, 80)], 4)], outline=False, clip=mug)
    s.many(GREEN, [("circ", 30 + i * 10, 75, 2.3) for i in range(4)], outline=False, clip=mug)
    s.one(DBROWN, "ell", 45, 46, 25, 5, ow=0.8)
    s.many(WHITE, [("rect", 26, 36, 36, 46, 2.5), ("rect", 38, 34, 48, 44, 2.5), ("rect", 50, 37, 60, 47, 2.5)],
           ow=0.8)
    s.many(PINK, [("rect", 44, 40, 54, 49, 2.5)], ow=0.8)
    s.shine(24, 58, 2.2, 7, clip=mug, alpha=110)


def bells(s):
    for cx, deg in ((36, 18), (64, -18)):
        m = s.one(GOLD, "poly", bell_poly(cx, 30, 52, 28, deg))
        s.many(DGOLD, [("line", rot([(cx - 18, 72), (cx + 18, 72)], cx, 56, deg), 2.4)], outline=False, clip=m)
        bx, by = rot([(cx, 88)], cx, 56, deg)[0]
        s.one(DGOLD, "circ", bx, by, 5.5)
        s.shine(*rot([(cx - 8, 52)], cx, 56, deg)[0], 2.5, 8, clip=m, alpha=130)
    s.many(RED, [("poly", leaf(38, 22, 24, 14, 20)), ("poly", leaf(62, 22, 24, 14, -20))])
    s.many(RED, [("line", [(48, 26), (42, 40)], 4), ("line", [(52, 26), (58, 40)], 4)])
    s.one(GREEN, "poly", holly_leaf(50, 12, 26, 12, -10, 3))
    s.one(DRED, "circ", 50, 25, 5.5)


def toy_soldier(s):
    s.many(RED, [("line", [(36, 50), (31, 76)], 7), ("line", [(64, 50), (69, 76)], 7)])
    s.many(SKIN, [("circ", 31, 78, 4), ("circ", 69, 78, 4)], ow=0.7)
    s.one(NAVY, "rect", 39, 74, 61, 100, 2)
    s.one(OUT, "line", [(50, 78), (50, 100)], 1, outline=False)
    s.many(BLACK, [("rect", 37, 98, 49, 108, 2.5), ("rect", 51, 98, 63, 108, 2.5)])
    jacket = s.one(RED, "rect", 35, 46, 65, 78, 4)
    s.many(WHITE, [("line", [(37, 47), (63, 70)], 3), ("line", [(63, 47), (37, 70)], 3)], outline=False, clip=jacket)
    s.one(WHITE, "rect", 35, 68, 65, 73, 0, ow=0.6, clip=jacket)
    s.many(GOLD, [("circ", 50, 53, 1.8), ("circ", 50, 61, 1.8)], ow=0.6)
    s.one(SKIN, "rect", 41, 30, 59, 47, 5)
    s.many(PINK, [("circ", 44, 41, 2.2), ("circ", 56, 41, 2.2)], outline=False, alpha=170)
    s.many(OUT, [("circ", 46, 36, 1.5), ("circ", 54, 36, 1.5)], outline=False)
    s.one(OUT, "arc", 50, 40, 3, 20, 160, 1.0, outline=False)
    hat = s.one(BLACK, "rect", 40, 8, 60, 32, 3)
    s.one(GOLD, "rect", 40, 27, 60, 32, 0, ow=0.6, clip=hat)
    s.one(RED, "ell", 50, 6, 4, 6, ow=0.8)


def santa_hat(s):
    s.one(RED, "poly", [(24, 84), (30, 60), (40, 40), (52, 26), (66, 20), (80, 24), (88, 38),
                        (82, 36), (74, 32), (66, 36), (64, 54), (70, 70), (76, 84)])
    s.one(DRED, "poly", [(66, 36), (74, 32), (82, 36), (78, 40), (70, 44)], outline=False, alpha=160)
    s.one(WHITE, "circ", 86, 42, 9)
    s.many((230, 230, 236), [("circ", 83, 45, 2.5), ("circ", 89, 40, 2)], outline=False)
    brim = s.one(WHITE, "rect", 16, 78, 84, 98, 10)
    s.many((232, 232, 238), [("circ", 22 + i * 8, 88 + (i % 2) * 3, 3) for i in range(8)], outline=False, clip=brim)


def robin(s):
    s.one(DBROWN, "line", [(6, 96), (50, 90), (94, 84)], 5)
    s.many(DBROWN, [("line", [(70, 87), (84, 76)], 2.6)])
    s.one(GREEN, "poly", leaf(84, 72, 16, 8, -40))
    s.many(ORANGE, [("line", [(46, 84), (44, 92)], 1.4), ("line", [(54, 84), (54, 91)], 1.4)], outline=False)
    s.one(BROWN, "poly", [(30, 66), (8, 56), (12, 76)])
    body = s.many(BROWN, [("ell", 48, 66, 26, 21), ("circ", 64, 44, 14)])
    s.one((228, 92, 48), "ell", 63, 60, 14, 17, clip=body, outline=False)
    s.one((236, 224, 206), "ell", 48, 80, 16, 7, clip=body, outline=False)
    s.one(DBROWN, "poly", leaf(38, 64, 30, 15, 10))
    s.one((80, 60, 40), "poly", [(76, 41), (87, 45), (76, 48)], ow=0.6)
    s.one(BLACK, "circ", 68, 40, 2.4, outline=False)
    s.shine(68.8, 39.2, 0.8, 0.8, alpha=230)


def wreath(s):
    prims_d, prims_l = [], []
    for i in range(18):
        a = i * 20
        r = math.radians(a)
        cx, cy = 50 + 30 * math.cos(r), 56 + 30 * math.sin(r)
        prims_d.append(("poly", leaf(cx, cy, 22, 10, a + 60)))
        r2 = math.radians(a + 10)
        cx2, cy2 = 50 + 30 * math.cos(r2), 56 + 30 * math.sin(r2)
        prims_l.append(("poly", leaf(cx2, cy2, 20, 9, a - 50)))
    s.many(DGREEN, prims_d, ow=0.8)
    s.many(GREEN, prims_l, ow=0.8)
    for a in (20, 75, 140, 200, 255, 320):
        r = math.radians(a)
        cx, cy = 50 + 30 * math.cos(r), 56 + 30 * math.sin(r)
        for dx, dy in ((0, 0), (4, 2), (1, 4.5)):
            s.one(RED, "circ", cx + dx - 2, cy + dy - 2, 3, ow=0.7)
    s.many(RED, [("line", [(48, 90), (40, 108)], 5), ("line", [(52, 90), (60, 108)], 5)])
    s.many(RED, [("poly", leaf(38, 88, 22, 13, -12)), ("poly", leaf(62, 88, 22, 13, 12))])
    s.one(DRED, "circ", 50, 89, 5)


def snow_globe(s):
    s.one(BROWN, "poly", [(22, 90), (78, 90), (72, 110), (28, 110)])
    s.one(GOLD, "rect", 22, 88, 78, 94, 1.5, ow=0.7)
    globe = s.one(LBLUE, "circ", 50, 54, 35)
    s.one(WHITE, "ell", 50, 92, 40, 14, clip=globe, outline=False)
    s.one(BROWN, "rect", 48, 70, 52, 80, 0, ow=0.6)
    s.many(GREEN, [("poly", [(50, 30), (62, 52), (38, 52)]), ("poly", [(50, 42), (66, 72), (34, 72)])], ow=0.8)
    s.many(WHITE, [("circ", x, y, 1.6) for x, y in ((30, 40), (40, 30), (62, 32), (70, 46), (28, 60), (72, 64),
                                                     (56, 24), (36, 50), (66, 56), (44, 22), (24, 50), (76, 54))],
           outline=False, clip=globe)
    s.one(WHITE, "arc", 50, 54, 29, 200, 250, 3, outline=False, clip=globe)
    s.shine(64, 34, 4, 3, clip=globe, alpha=200)


def teddy(s):
    s.many(BROWN, [("circ", 32, 20, 9), ("circ", 68, 20, 9)])
    s.many(TAN, [("circ", 32, 20, 4.5), ("circ", 68, 20, 4.5)], outline=False)
    s.many(BROWN, [("ell", 27, 70, 8, 14), ("ell", 73, 70, 8, 14)])
    s.many(BROWN, [("circ", 34, 98, 11), ("circ", 66, 98, 11)])
    s.one(BROWN, "ell", 50, 78, 22, 25)
    s.many(TAN, [("circ", 34, 100, 6), ("circ", 66, 100, 6)], ow=0.6)
    s.one(TAN, "ell", 50, 82, 13, 15, outline=False)
    s.one(BROWN, "circ", 50, 36, 20)
    s.one(TAN, "ell", 50, 43, 9, 7, ow=0.7)
    s.one(OUT, "ell", 50, 40, 3.5, 2.4, outline=False)
    s.one(OUT, "arc", 50, 43, 3, 30, 150, 1, outline=False)
    s.many(OUT, [("circ", 43, 32, 2.2), ("circ", 57, 32, 2.2)], outline=False)
    s.many(RED, [("poly", [(50, 56), (38, 50), (38, 62)]), ("poly", [(50, 56), (62, 50), (62, 62)])], ow=0.8)
    s.one(DRED, "circ", 50, 56, 3.2, ow=0.6)


def penguin(s):
    s.many(ORANGE, [("ell", 40, 104, 9, 4), ("ell", 60, 104, 9, 4)], ow=0.8)
    s.many(BLACK, [("poly", leaf(26, 66, 30, 10, 70)), ("poly", leaf(74, 66, 30, 10, 110))])
    body = s.one(BLACK, "ell", 50, 64, 25, 40)
    s.one(WHITE, "ell", 50, 72, 17, 30, outline=False, clip=body)
    s.many(WHITE, [("circ", 43, 38, 6), ("circ", 57, 38, 6)], outline=False, clip=body)
    s.many(BLACK, [("circ", 44, 38, 2.6), ("circ", 56, 38, 2.6)], outline=False)
    s.one(ORANGE, "poly", [(45, 45), (55, 45), (50, 52)], ow=0.6)
    s.many(RED, [("line", [(28, 56), (50, 60), (72, 56)], 7), ("line", [(62, 58), (66, 76)], 6.5)], ow=1.0)
    s.many(WHITE, [("line", [(62.5, 70), (65.5, 72)], 1.3), ("line", [(61.5, 64), (64.5, 66)], 1.3)], outline=False)
    hat = s.one(GREEN, "poly", [(30, 30), (50, 4), (70, 30)])
    s.many(WHITE, [("line", [(31, 28), (69, 28)], 6)], ow=0.8)
    s.one(WHITE, "circ", 50, 5, 5)


def cracker(s):
    def r(pts):
        return rot(pts, 50, 60, -22)
    left = [(32, 52), (18, 44), (15, 47), (10, 49), (14, 53), (9, 57), (14, 61), (9, 65), (14, 69), (10, 72),
            (15, 74), (18, 76), (32, 68)]
    right = [(100 - x, y) for x, y in left]
    s.one(GREEN, "poly", r(left))
    s.one(GREEN, "poly", r(right))
    tube = s.one(RED, "poly", r([(30, 49), (70, 49), (70, 71), (30, 71)]))
    s.many(GOLD, [("line", r([(32, 49), (32, 71)]), 4), ("line", r([(68, 49), (68, 71)]), 4)], ow=0.6)
    s.many(WHITE, [("circ", *r([(42 + 8 * i, 60)])[0], 2.4) for i in range(3)], outline=False, clip=tube)
    s.many(GOLD, [("circ", *r([(46 + 8 * i, 56 + 8 * (i % 2))])[0], 1.4) for i in range(2)], outline=False, clip=tube)
    s.many(WHITE, [("line", r([(36, 53), (64, 53)]), 1.6)], outline=False, clip=tube, alpha=130)


def ginger_house(s):
    s.one(GINGER, "rect", 63, 26, 73, 48, 1)
    s.one(WHITE, "rect", 61, 23, 75, 29, 2, ow=0.8)
    walls = s.one(GINGER, "rect", 22, 54, 78, 106, 1)
    s.one(DBROWN, "rect", 42, 76, 58, 106, 8, ow=0.8)
    s.one(GOLD, "circ", 54, 92, 1.4, outline=False)
    for x0 in (27, 63):
        s.one(GOLD, "rect", x0, 64, x0 + 11, 75, 1, ow=0.8)
        s.many(DGOLD, [("line", [(x0 + 5.5, 64), (x0 + 5.5, 75)], 1.2), ("line", [(x0, 69.5), (x0 + 11, 69.5)], 1.2)],
               outline=False)
    s.many(RED, [("circ", 28, 86, 2.6), ("circ", 72, 86, 2.6), ("circ", 32, 98, 2.6), ("circ", 68, 98, 2.6)], ow=0.6)
    s.many(GREEN, [("circ", 36, 86, 2.6), ("circ", 64, 86, 2.6)], ow=0.6, clip=walls)
    s.one(WHITE, "poly", [(12, 60), (50, 22), (88, 60)])
    s.many(WHITE, [("circ", 16 + i * 7.6, 60, 3.6) for i in range(10)], outline=False)
    s.many((226, 236, 246), [("line", [(24, 54), (50, 30), (76, 54)], 1.4)], outline=False)
    s.many(RED, [("circ", 50, 36, 2.6), ("circ", 38, 48, 2.6), ("circ", 62, 48, 2.6)], ow=0.6)


def sled(s):
    s.one(GREEN, "rect", 36, 38, 60, 62, 2)
    s.many(GOLD, [("rect", 45, 38, 51, 62, 0), ("rect", 36, 47, 60, 53, 0)], ow=0.6)
    s.many(GOLD, [("poly", leaf(42, 34, 12, 7, -20)), ("poly", leaf(54, 34, 12, 7, 20))], ow=0.7)
    s.many(RED, [("line", [(24, 76), (24, 92)], 3.5), ("line", [(44, 76), (44, 92)], 3.5),
                 ("line", [(64, 76), (64, 92)], 3.5)])
    deck = s.one(BROWN, "rect", 14, 62, 82, 78, 3)
    s.many(DBROWN, [("line", [(14, 67.5), (82, 67.5)], 0.9), ("line", [(14, 72.5), (82, 72.5)], 0.9)],
           outline=False, clip=deck)
    s.one(RED, "line", [(10, 92), (76, 92), (86, 90), (92, 82), (90, 74), (84, 72)], 4.5)


def reindeer(s):
    ant = []
    for sg in (-1, 1):
        def m(x, y):
            return (50 + sg * (50 - x), y)
        ant += [("line", [m(40, 38), m(30, 22), m(22, 6)], 4.2), ("line", [m(31, 24), m(16, 22)], 3.6),
                ("line", [m(25, 13), m(32, 4)], 3.4)]
    s.many(DBROWN, ant)
    s.many(BROWN, [("poly", leaf(26, 46, 22, 10, 20)), ("poly", leaf(74, 46, 22, 10, -20))])
    s.many(PINK, [("poly", leaf(27, 46, 13, 4.5, 20)), ("poly", leaf(73, 46, 13, 4.5, -20))], outline=False)
    s.one(BROWN, "ell", 50, 60, 20, 26)
    s.one(TAN, "ell", 50, 79, 15, 12, ow=0.9)
    s.many(OUT, [("circ", 42, 56, 2.6), ("circ", 58, 56, 2.6)], outline=False)
    s.many(WHITE, [("circ", 42.8, 55.2, 0.8), ("circ", 58.8, 55.2, 0.8)], outline=False)
    nose = s.one((226, 30, 36), "circ", 50, 72, 6.5)
    s.shine(48, 70, 2, 1.4, clip=nose, alpha=200)
    s.one(OUT, "arc", 50, 80, 4, 30, 150, 1.1, outline=False)
    s.one(GREEN, "poly", holly_leaf(64, 34, 16, 8, 30, 3), ow=0.8)
    s.one(RED, "circ", 60, 38, 2.8, ow=0.6)


def drum(s):
    s.many(BROWN, [("line", [(28, 6), (56, 40)], 3.2), ("line", [(74, 4), (46, 40)], 3.2)], ow=0.8)
    s.many(TAN, [("circ", 28, 6, 4), ("circ", 74, 4, 4)], ow=0.8)
    body = s.many(RED, [("rect", 18, 52, 82, 96, 0), ("ell", 50, 96, 32, 9)])
    zig = [(18 + i * 8, 62 if i % 2 == 0 else 92) for i in range(9)]
    s.many(GOLD, [("line", zig, 2)], clip=body, ow=0.6)
    s.many(GOLD, [("circ", x, y, 2) for x, y in zig[1:-1]], ow=0.5, clip=body)
    s.one(BLUE, "ell", 50, 96, 33, 10, clip=s.mask([("rect", 0, 90, 100, 120, 0)]), ow=0.8)
    s.one(BLUE, "ell", 50, 52, 33, 11)
    s.one(WHITE, "ell", 50, 50, 29, 8, ow=0.8)
    s.shine(24, 76, 2, 12, clip=body, alpha=100)


def tree(s):
    s.one(BROWN, "rect", 44, 84, 56, 100, 1)
    tiers = [[(50, 44), (84, 88), (16, 88)], [(50, 28), (76, 66), (24, 66)], [(50, 12), (68, 44), (32, 44)]]
    t = s.many(GREEN, [("poly", p) for p in tiers])
    s.many(DGREEN, [("poly", p) for p in tiers[:2]], outline=False, alpha=0)
    s.many(GOLD, [("line", [(30, 40), (50, 46), (66, 38)], 2), ("line", [(24, 62), (50, 70), (74, 60)], 2),
                  ("line", [(18, 84), (50, 92), (82, 82)], 2)], clip=t, ow=0.6)
    for x, y, c in ((44, 34, RED), (58, 52, BLUE), (38, 56, GOLD), (62, 74, RED), (30, 78, BLUE), (48, 80, GOLD),
                    (54, 24, GOLD), (70, 84, GOLD)):
        m = s.one(c, "circ", x, y, 3.6, ow=0.7)
        s.shine(x - 1.2, y - 1.2, 1, 1, clip=m, alpha=210)
    s.many(GOLD, [("poly", leaf(44, 10, 13, 8, -20)), ("poly", leaf(56, 10, 13, 8, 20))], ow=0.8)
    s.one(DGOLD, "circ", 50, 11, 3, ow=0.7)
    for (x0, y0, x1, y1), c, rc in (((10, 92, 34, 110), RED, GOLD), ((64, 90, 90, 110), BLUE, WHITE),
                                    ((36, 98, 54, 112), GOLD, RED)):
        b = s.one(c, "rect", x0, y0, x1, y1, 1.5)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        s.many(rc, [("rect", cx - 2, y0, cx + 2, y1, 0), ("rect", x0, cy - 2, x1, cy + 2, 0)], clip=b, ow=0.5)


PICTURES = [None, snowflake, bauble, candy_cane, stocking, mittens, gingerbread, holly, snowman, present, cocoa,
            bells, toy_soldier, santa_hat, robin, wreath, snow_globe, teddy, penguin, cracker, ginger_house, sled,
            reindeer, drum, tree]
NAMES = {f.__name__: d for d, f in enumerate(PICTURES) if f}


def picture(day):
    s = Pic()
    PICTURES[day](s)
    return s.img


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    sheet = Image.new("RGBA", (6 * PW // SS, 4 * PH // SS), (250, 240, 218, 255))
    for day in range(1, 25):
        img = picture(day)
        small = img.resize((PW // SS, PH // SS), Image.LANCZOS)
        small.save(os.path.join(out, f"pic_{day:02d}.png"))
        sheet.alpha_composite(small, ((day - 1) % 6 * PW // SS, (day - 1) // 6 * PH // SS))
    if len(sys.argv) > 2:
        sheet.save(sys.argv[2])


if __name__ == "__main__":
    main()
