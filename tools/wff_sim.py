"""A small renderer for the subset of Watch Face Format used by this watch face.

It reads the generated watchface.xml directly, so previews exercise the real file:
UserConfigurations (List/Boolean), Condition/Compare/Default, Transform (alpha, angle, x, y),
Variant (AMBIENT), renderMode MASK clipping, PartImage, PartAnimatedImage and AnalogClock hands.

Animations: by default a PartAnimatedImage shows its beforePlaying state (HIDE draws
nothing; FIRST_FRAME, DO_NOTHING and THUMBNAIL draw the first frame or the thumbnail).
Pass anim_frame=<n> to show frame n of every animation whose trigger has fired:
ON_VISIBLE always fires, TAP fires only with tapped=True (or tapped=<number of taps>).
With tapped and no anim_frame, a tapped animation shows its afterPlaying state. An
AnimatedImages container moves to its next image on each tap, which then plays.

Sim(..., draw=False) skips the pixel work and only records what would be drawn, for
fast logic checks: `placed` lists (resource, x, y, alpha) of every visible PartImage.

Usage: python3 -I wff_sim.py <watchface.xml> <drawable_dir> <out.png> <ISO local time> <utc offset h> [key=value ...] [ambient]
"""
import datetime as dt
import math
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

_cache = {}
_trees = {}
captured = {}


def load(d, res, w, h):
    key = (res, w, h)
    if key not in _cache:
        im = Image.open(f"{d}/{res}.png").convert("RGBA")
        if im.size != (w, h):
            im = im.resize((w, h), Image.BILINEAR)
        _cache[key] = np.asarray(im, np.float32) / 255.0
    return _cache[key]


def load_frames(d, res, w, h):
    key = ("anim", res, w, h)
    if key not in _cache:
        im = Image.open(f"{d}/{res}.webp")
        frames = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            f = im.convert("RGBA")
            if f.size != (w, h):
                f = f.resize((w, h), Image.BILINEAR)
            frames.append(np.asarray(f, np.float32) / 255.0)
        _cache[key] = frames
    return _cache[key]


def over(dst, src, x, y, alpha=1.0):
    H, W = dst.shape[:2]
    h, w = src.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    r = dst[y0:y1, x0:x1]
    a = s[..., 3:4] * alpha
    out_a = a + r[..., 3:4] * (1 - a)
    rgb = (s[..., :3] * a + r[..., :3] * r[..., 3:4] * (1 - a)) / np.maximum(out_a, 1e-6)
    r[..., :3] = rgb
    r[..., 3:4] = out_a


def rotate(layer, angle, px, py):
    """Rotate clockwise by angle degrees about (px, py), premultiplied to avoid fringes."""
    pm = layer.copy()
    pm[..., :3] *= pm[..., 3:4]
    im = Image.fromarray((pm * 255).astype(np.uint8), "RGBA").rotate(-angle, Image.BICUBIC, center=(px, py))
    out = np.asarray(im, np.float32) / 255.0
    out = out.copy()
    out[..., :3] /= np.maximum(out[..., 3:4], 1e-6)
    return np.clip(out, 0, 1)


class Sim:
    def __init__(self, xml, drawable, local, offset_h, config, ambient, anim_frame=None, tapped=False, draw=True):
        if xml not in _trees:
            _trees[xml] = ET.parse(xml).getroot()
        self.root = _trees[xml]
        self.d = drawable
        self.local = local
        self.anim_frame = anim_frame
        self.taps = int(tapped)  # True = one tap; an int counts taps
        self.draw = draw
        self.placed = []
        self.origin = [(0, 0, 1.0)]  # (x, y, alpha) of the current Group
        self.utc = local - dt.timedelta(hours=offset_h)
        self.ambient = ambient
        self.drawn = []
        self.condition_hits = []  # number of active Compares per Condition evaluated
        # defaults from UserConfigurations, then overrides
        self.cfg = {}
        for c in self.root.find("UserConfigurations"):
            self.cfg[c.get("id")] = c.get("defaultValue")
            if c.tag == "ListConfiguration":
                ids = [o.get("id") for o in c]
                for k, v in config.items():
                    if k == c.get("id"):
                        assert v in ids, f"{k}={v} not in {ids}"
        self.cfg.update(config)
        self.colors = {c.get("id"): {o.get("id"): o.get("colors").split() for o in c}
                       for c in self.root.find("UserConfigurations") if c.tag == "ColorConfiguration"}
        self.sources = {
            "UTC_TIMESTAMP": int(self.utc.replace(tzinfo=dt.timezone.utc).timestamp() * 1000),
            "DAY_OF_YEAR": local.timetuple().tm_yday,
            "DAY_OF_WEEK": local.isoweekday() % 7 + 1,  # Sunday = 1
            "DAY": local.day,
            "MONTH": local.month,
            "YEAR": local.year,
            "HOUR_0_23": local.hour,
            "HOUR_1_12": (local.hour - 1) % 12 + 1,
            "MINUTE": local.minute,
            "SECOND": local.second,
            "SECONDS_IN_DAY": local.hour * 3600 + local.minute * 60 + local.second,
        }

    # --- expressions
    def ev(self, expr):
        expr = expr.strip()
        # cond ? a : b, at the top level (outside brackets)
        depth, q = 0, None
        for i, ch in enumerate(expr):
            if ch in "([":
                depth += 1
            elif ch in ")]":
                depth -= 1
            if depth == 0 and ch == "?" and q is None:
                q = i
            elif depth == 0 and ch == ":" and q is not None:
                return self.ev(expr[q + 1:i]) if self.ev(expr[:q]) else self.ev(expr[i + 1:])

        def sub(m):
            return str(self.sources[m.group(1)])
        py = re.sub(r"\[([A-Z_0-9]+)\]", sub, expr).replace("&&", " and ").replace("||", " or ")
        ns = {"sin": math.sin, "cos": math.cos, "acos": math.acos, "sqrt": math.sqrt, "abs": abs,
              "rad": math.radians, "deg": math.degrees, "floor": math.floor, "round": round,
              "clamp": lambda x, a, b: min(max(float(x), a), b)}
        return eval(py, {"__builtins__": {}}, ns)

    def tint(self, el, img):
        t = el.get("tintColor")
        if not t:
            return img
        m = re.fullmatch(r"\[CONFIGURATION\.(\w+)\.(\d+)\]", t)
        if m:
            t = self.colors[m.group(1)][self.cfg[m.group(1)]][int(m.group(2))]
        t = t.lstrip("#")
        rgb = np.array([int(t[i:i + 2], 16) for i in range(len(t) - 6, len(t), 2)], np.float32) / 255
        out = img.copy()
        out[..., :3] *= rgb  # multiply (identical to colour-replace on pure-white artwork)
        return out

    def pos(self, el):
        """x and y of an element, after any Transform of x or y."""
        x, y = int(el.get("x")), int(el.get("y"))
        for t in el.findall("Transform"):
            if t.get("target") == "x":
                x = int(round(self.ev(t.get("value"))))
            elif t.get("target") == "y":
                y = int(round(self.ev(t.get("value"))))
        return x, y

    def attr_alpha(self, el):
        a = float(el.get("alpha", 255))
        for t in el.findall("Transform"):
            if t.get("target") == "alpha":
                a = self.ev(t.get("value"))
        if self.ambient:
            for v in el.findall("Variant"):
                if v.get("mode") == "AMBIENT" and v.get("target") == "alpha":
                    a = float(v.get("value"))
        return max(0.0, min(255.0, a)) / 255.0

    # --- rendering
    def render(self):
        W, H = int(self.root.get("width")), int(self.root.get("height"))
        canvas = np.zeros((H, W, 4), np.float32) if self.draw else np.zeros((1, 1, 4), np.float32)
        canvas[..., 3] = 1
        self.children(self.root.find("Scene"), canvas)
        return canvas

    def children(self, parent, layer):
        """Draw parent's children into layer, applying MASK children as a clip."""
        kids = list(parent)
        masks = [k for k in kids if k.get("renderMode") in ("MASK", "ALL")]
        if not masks or not self.draw:
            for k in kids:
                self.element(k, layer)
            return
        src = np.zeros_like(layer)
        for k in kids:
            if k.get("renderMode", "SOURCE") in ("SOURCE", "ALL"):
                self.element(k, src)
        mask = np.zeros_like(layer)
        for k in masks:
            self.element(k, mask, force=True)
        src[..., 3] *= mask[..., 3]
        over(layer, src, 0, 0)

    def element(self, el, layer, force=False):
        tag = el.tag
        if tag == "PartImage":
            (x, y), w, h = self.pos(el), int(el.get("width")), int(el.get("height"))
            res = el.find("Image").get("resource")
            self.drawn.append(res)
            ox, oy, oa = self.origin[-1]
            a = self.attr_alpha(el)
            if a * oa > 0:
                self.placed.append((res, ox + x, oy + y, a * oa))
            if not self.draw:
                return
            img = self.tint(el, load(self.d, res, w, h))
            over(layer, img, x, y, a)
        elif tag == "PartAnimatedImage":
            (x, y), w, h = self.pos(el), int(el.get("width")), int(el.get("height"))
            ctl = el.find("AnimationController")
            # An AnimatedImages container switches to its next image on each tap (taken
            # here as: the tap switches, then plays the new image).
            many = el.find("AnimatedImages")
            items = list(many) if many is not None else [el.find("AnimatedImage")]
            src = items[self.taps % len(items)]
            res = src.get("resource")
            self.drawn.append(res)
            triggers = ctl.get("play").split()
            fired = "ON_VISIBLE" in triggers or ("TAP" in triggers and self.taps > 0)
            ox, oy, oa = self.origin[-1]
            a = self.attr_alpha(el)
            if fired and self.anim_frame is not None:
                frame = self.anim_frame
            else:
                # not played yet, or (anim_frame=None) finished playing
                state = ctl.get("afterPlaying" if fired and self.anim_frame is None and self.taps > 0
                                else "beforePlaying", "DO_NOTHING")
                if state == "HIDE":
                    return
                if state == "THUMBNAIL" and src.get("thumbnail"):
                    thumb = src.get("thumbnail")
                    self.drawn.append(thumb)
                    if a * oa > 0:
                        self.placed.append((thumb, ox + x, oy + y, a * oa))
                    if self.draw:
                        over(layer, self.tint(el, load(self.d, thumb, w, h)), x, y, a)
                    return
                frame = -1 if state == "DO_NOTHING" and fired and self.taps > 0 else 0
            if a * oa > 0:
                self.placed.append((f"{res}#{frame}", ox + x, oy + y, a * oa))
            if not self.draw:
                return
            frames = load_frames(self.d, res, w, h)
            over(layer, self.tint(el, frames[min(frame, len(frames) - 1)]), x, y, a)
        elif tag == "Group":
            (x, y), w, h = self.pos(el), int(el.get("width")), int(el.get("height"))
            ox, oy, oa = self.origin[-1]
            ga = self.attr_alpha(el)
            if not self.draw:
                self.origin.append((ox + x, oy + y, oa * ga))
                self.children(el, layer)
                self.origin.pop()
                return
            sub = np.zeros((h, w, 4), np.float32)
            self.origin.append((ox + x, oy + y, oa * ga))
            self.children(el, sub)
            self.origin.pop()
            ang = float(el.get("angle", 0))
            for t in el.findall("Transform"):
                if t.get("target") == "angle":
                    ang = self.ev(t.get("value"))
            if ang:
                sub = rotate(sub, ang, float(el.get("pivotX", 0.5)) * w, float(el.get("pivotY", 0.5)) * h)
            captured[el.get("name")] = sub
            over(layer, sub, x, y, self.attr_alpha(el))
        elif tag == "ListConfiguration" or tag == "BooleanConfiguration":
            want = self.cfg[el.get("id")]
            for opt in el:
                if opt.get("id") == want:
                    self.children(opt, layer)
        elif tag == "Condition":
            # Documented WFF semantics: EVERY Compare whose expression is true is shown
            # (not just the first), and Default only when none are true. Overlapping
            # expressions therefore draw several children; keep them mutually exclusive.
            exprs = {e.get("name"): e.text for e in el.find("Expressions")}
            active = [c for c in el.findall("Compare") if self.ev(exprs[c.get("expression")])]
            self.condition_hits.append(len(active))
            for comp in active:
                self.children(comp, layer)
            if not active and el.find("Default") is not None:
                self.children(el.find("Default"), layer)
        elif tag == "AnalogClock":
            if self.attr_alpha(el) == 0 or not self.draw:
                return
            t = self.local
            angles = {"HourHand": (t.hour % 12 + t.minute / 60 + t.second / 3600) * 30,
                      "MinuteHand": (t.minute + t.second / 60) * 6, "SecondHand": t.second * 6}
            for hnd in el:
                if hnd.tag not in angles:
                    continue
                a = self.attr_alpha(hnd)
                if a == 0:
                    continue
                x, y, w, h = (int(hnd.get(k)) for k in ("x", "y", "width", "height"))
                img = self.tint(hnd, load(self.d, hnd.get("resource"), w, h))
                tmp = np.zeros_like(layer)
                over(tmp, img, x, y)
                px, py = x + float(hnd.get("pivotX", 0.5)) * w, y + float(hnd.get("pivotY", 0.5)) * h
                over(layer, rotate(tmp, angles[hnd.tag], px, py), 0, 0, a)
        elif tag in ("Variant", "Transform", "Metadata"):
            pass
        else:
            raise ValueError(f"unsupported element {tag}")


def to_image(canvas):
    img = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8), "RGBA")
    n = img.width
    circ = Image.new("L", img.size, 0)
    ImageDraw.Draw(circ).ellipse([0, 0, n - 1, n - 1], fill=255)
    bg = Image.new("RGBA", img.size, (24, 24, 28, 255))
    bg.paste(img, (0, 0), circ)
    return bg


def run(xml, d, iso, off, config=None, ambient=False, **kw):
    local = dt.datetime.fromisoformat(iso)
    s = Sim(xml, d, local, off, config or {}, ambient, **kw)
    return to_image(s.render()), s


if __name__ == "__main__":
    xml, d, out, iso, off = sys.argv[1:6]
    cfg = dict(a.split("=", 1) for a in sys.argv[6:] if "=" in a)
    img, _ = run(xml, d, iso, float(off), cfg, "ambient" in sys.argv[6:])
    img.save(out)
