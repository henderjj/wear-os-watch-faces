"""Render the fireworks show as an animated WebP with a particle simulation.

Usage: python3 -I fireworks.py <out_drawable_dir> [--stills <dir>]

Every star, rocket and spark is a particle with drag and gravity. Each frame is
integrated in several sub-steps and every sub-step is splatted into a float
light buffer, which gives natural motion blur. Bright cores burn to white through
a filmic tone curve, and a three-level bloom adds the glow and the haze around
each burst. The light buffer becomes colour + alpha (alpha = brightest channel),
so over the dark sky the watch shows the same additive light the buffer holds.

The show is choreographed in SHOW below: rockets rise from behind the skyline,
then peonies, a chrysanthemum, a gold willow, a ring, a crackling glitter shell
and a three-shell finale burst, and everything fades out before the last frame.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from params import FW_FPS, FW_FRAMES, FW_SIZE, FW_SEED  # noqa: E402

N = FW_SIZE
SUB = 6                      # physics sub-steps (and motion-blur samples) per frame
DT = 1.0 / FW_FPS / SUB
G = 52.0                     # gravity, px/s^2 at FW_SIZE
WIND = 4.0                   # gentle drift to the right, px/s

# Emission colours, roughly linear light. Firework colours come from metal salts:
# strontium red, barium green, copper blue, sodium/charcoal gold, magnesium white.
COL = {
    "red": (1.00, 0.16, 0.10), "green": (0.30, 1.00, 0.32), "blue": (0.28, 0.45, 1.00),
    "purple": (0.78, 0.32, 1.00), "gold": (1.00, 0.60, 0.20), "white": (0.92, 0.94, 1.00),
    "cyan": (0.25, 0.88, 1.00), "pink": (1.00, 0.38, 0.62), "orange": (1.00, 0.42, 0.10),
}
SPARK = np.array((1.00, 0.55, 0.18))       # charcoal sparks in trails and rocket tails

# (burst time s, x, y in a 0..1 square, kind, colour(s), size factor)
SHOW = [  # spread across the dial; the round screen hides the corners
    (0.65, 0.38, 0.34, "peony", ("red",), 1.00),
    (1.10, 0.65, 0.40, "chrysanthemum", ("green",), 0.90),
    (1.55, 0.50, 0.27, "willow", ("gold",), 1.20),
    (2.20, 0.30, 0.50, "ring", ("blue",), 0.80),
    (2.40, 0.70, 0.30, "peony", ("purple",), 0.85),
    (2.90, 0.48, 0.44, "double", ("cyan", "pink"), 1.00),
    (3.30, 0.63, 0.26, "crackle", ("white",), 0.90),
    (3.60, 0.35, 0.30, "chrysanthemum", ("orange",), 0.85),
    (3.95, 0.30, 0.46, "peony", ("green",), 0.80),
    (4.03, 0.70, 0.46, "peony", ("red",), 0.80),
    (4.15, 0.50, 0.30, "double", ("gold", "blue"), 1.05),
]


class Particles:
    """Structure-of-arrays particle store."""
    FIELDS = ("x", "y", "vx", "vy", "drag", "age", "life", "r", "g", "b", "bright",
              "trail", "kind", "strobe", "split")

    def __init__(self):
        self.a = {f: np.zeros(0) for f in self.FIELDS}

    def add(self, **kw):
        n = len(kw["x"])
        for f in self.FIELDS:
            v = kw.get(f, 0.0)
            v = np.broadcast_to(np.asarray(v, float), (n,)) if np.ndim(v) == 0 else np.asarray(v, float)
            self.a[f] = np.concatenate([self.a[f], v])

    def keep(self, m):
        for f in self.FIELDS:
            self.a[f] = self.a[f][m]

    def __getattr__(self, k):
        return self.__dict__["a"][k]

    def __len__(self):
        return len(self.a["x"])


def sphere_dirs(rng, n):
    """2D projections of uniform directions on a sphere: shells are 3D, so stars
    crowd towards the rim of the visible disc, which is what makes them look round."""
    z = rng.uniform(-1, 1, n)
    t = rng.uniform(0, 2 * np.pi, n)
    s = np.sqrt(1 - z * z)
    return s * np.cos(t), s * np.sin(t)


def burst(P, rng, x, y, kind, cols, size):
    sp = 170 * size * N / 340
    if kind in ("peony", "chrysanthemum", "crackle"):
        n = 150
        dx, dy = sphere_dirs(rng, n)
        v = sp * rng.uniform(0.92, 1.06, n)
        col = np.array(COL[cols[0]])
        P.add(x=np.full(n, x), y=np.full(n, y), vx=dx * v, vy=dy * v, drag=1.75,
              life=rng.uniform(1.5, 2.0, n) * (0.9 if kind == "crackle" else 1.0),
              r=col[0], g=col[1], b=col[2], bright=1.0,
              trail=1.0 if kind == "chrysanthemum" else 0.3,
              kind=1, strobe=1.0 if kind == "crackle" else 0.0)
    elif kind == "double":
        for frac, c, nn in ((1.0, cols[1], 140), (0.55, cols[0], 70)):
            dx, dy = sphere_dirs(rng, nn)
            v = sp * frac * rng.uniform(0.95, 1.05, nn)
            col = np.array(COL[c])
            P.add(x=np.full(nn, x), y=np.full(nn, y), vx=dx * v, vy=dy * v, drag=1.75,
                  life=rng.uniform(1.5, 1.9, nn), r=col[0], g=col[1], b=col[2], bright=1.0, kind=1)
    elif kind == "ring":
        n = 90
        t = np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 0.05, n)
        tilt, rot = 0.45, rng.uniform(0, np.pi)
        ex, ey = np.cos(t), np.sin(t) * tilt
        dx = ex * np.cos(rot) - ey * np.sin(rot)
        dy = ex * np.sin(rot) + ey * np.cos(rot)
        v = sp * 1.05 * rng.uniform(0.97, 1.03, n)
        col = np.array(COL[cols[0]])
        P.add(x=np.full(n, x), y=np.full(n, y), vx=dx * v, vy=dy * v, drag=1.6,
              life=rng.uniform(1.5, 1.8, n), r=col[0], g=col[1], b=col[2], bright=1.1, kind=1)
        # a few white pistil stars in the middle
        dx, dy = sphere_dirs(rng, 30)
        w = np.array(COL["white"])
        P.add(x=np.full(30, x), y=np.full(30, y), vx=dx * sp * 0.3, vy=dy * sp * 0.3, drag=2.0,
              life=rng.uniform(0.8, 1.1, 30), r=w[0], g=w[1], b=w[2], bright=0.8, kind=1)
    elif kind == "willow":
        n = 120
        dx, dy = sphere_dirs(rng, n)
        v = sp * rng.uniform(0.85, 1.0, n)
        col = np.array(COL[cols[0]])
        P.add(x=np.full(n, x), y=np.full(n, y), vx=dx * v, vy=dy * v, drag=2.1,
              life=rng.uniform(2.8, 3.4, n), r=col[0], g=col[1] * 0.85, b=col[2] * 0.7, bright=0.45,
              trail=1.8, kind=3)
    return sp


def flash(L, x, y, strength, col):
    """Bright white-hot flash at the moment of the burst (it blooms out later)."""
    yy, xx = np.mgrid[0:N, 0:N]
    d2 = ((xx - x) ** 2 + (yy - y) ** 2) / (0.05 * N) ** 2
    L += strength * np.exp(-d2)[..., None] * (0.6 + 0.4 * np.asarray(col))


def splat(L, x, y, w):
    """Bilinear splat of n points with RGB weights w (n x 3) into L (N x N x 3)."""
    m = (x > 0) & (x < N - 1) & (y > 0) & (y < N - 1)
    if not m.any():
        return
    x, y, w = x[m], y[m], w[m]
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    flat = L.reshape(-1, 3)
    for ox, oy, k in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        idx = (y0 + oy) * N + (x0 + ox)
        for c in range(3):
            flat[:, c] += np.bincount(idx, weights=w[:, c] * k, minlength=N * N)


def box_blur(a, r):
    """Box blur of radius r along both axes (cumulative sums, edge-clamped)."""
    if r < 1:
        return a
    for ax in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[ax] = (r + 1, r)
        p = np.pad(a, pad, mode="edge")
        c = np.cumsum(p, axis=ax)
        hi = np.take(c, np.arange(2 * r + 1, c.shape[ax]), axis=ax)
        lo = np.take(c, np.arange(0, c.shape[ax] - 2 * r - 1), axis=ax)
        a = (hi - lo) / (2 * r + 1)
    return a


def gauss(a, r):
    """Three box passes approximate a Gaussian."""
    for _ in range(3):
        a = box_blur(a, r)
    return a


def render(out_dir, stills_dir=None):
    rng = np.random.default_rng(FW_SEED)
    P = Particles()
    sparks = Particles()
    rockets = []
    for (t, bx, by, kind, cols, size) in SHOW:
        rise = 1.05 + 0.25 * rng.random()
        x1, y1 = bx * N, by * N
        x0 = x1 + rng.uniform(-0.04, 0.04) * N
        y0 = N * 1.03
        # constant-deceleration rise that just reaches the burst point
        vy0 = 2 * (y1 - y0) / rise
        rockets.append(dict(t0=t - rise, t1=t, x0=x0, y0=y0, x1=x1, y1=y1, vy0=vy0, rise=rise,
                            kind=kind, cols=cols, size=size, done=False))
    smoke = []                # (t, x, y, r0) puffs left by each burst
    frames = []
    sky = np.zeros((N, N, 3))
    for f in range(FW_FRAMES):
        L = np.zeros((N, N, 3))
        for s in range(SUB):
            t = (f * SUB + s) * DT
            # rockets: a bright head and a trail of falling charcoal sparks
            for r in rockets:
                if r["done"] or t < r["t0"]:
                    continue
                u = (t - r["t0"]) / r["rise"]
                if u >= 1:
                    r["done"] = True
                    burst(P, rng, r["x1"], r["y1"], r["kind"], r["cols"], r["size"])
                    col = COL[r["cols"][-1]]
                    flash(L, r["x1"], r["y1"], 2.2 / SUB, col)
                    sky += 0.10 * np.asarray(col)
                    smoke.append((t, r["x1"], r["y1"], 0.10 * N * r["size"]))
                    continue
                px = r["x0"] + (r["x1"] - r["x0"]) * u + 1.5 * np.sin(u * 17)
                py = r["y0"] + r["vy0"] * r["rise"] * (u - u * u / 2)
                wob = 0.75 + 0.25 * rng.random()
                splat(L, np.array([px]), np.array([py]), np.array([[1.0, 0.82, 0.55]]) * 1.3 * wob / SUB)
                k = 3
                sparks.add(x=px + rng.normal(0, 0.6, k), y=py + rng.normal(0, 0.6, k),
                           vx=rng.normal(0, 6, k), vy=rng.normal(8, 6, k), drag=3.0,
                           life=rng.uniform(0.25, 0.55, k), r=SPARK[0], g=SPARK[1], b=SPARK[2], bright=0.55)
            # stars
            if len(P):
                P.a["age"] += DT
                P.keep(P.age < P.life)
            if len(P):
                d = np.exp(-P.drag * DT)
                P.a["vx"] = P.vx * d + WIND * (1 - d)
                P.a["vy"] = P.vy * d + G * DT * np.where(P.kind == 3, 1.5, 0.55)  # willows droop
                P.a["x"] = P.x + P.vx * DT
                P.a["y"] = P.y + P.vy * DT
                u = P.age / P.life
                # white-hot for the first instant, then the salt colour; flicker; fade at the end
                hot = np.clip(1 - P.age / 0.12, 0, 1)[:, None]
                col = np.stack([P.r, P.g, P.b], 1) * (1 - hot) + hot * np.array([1.0, 0.95, 0.85])
                env = np.clip((1 - u) / 0.35, 0, 1) ** 1.5
                flick = 0.7 + 0.3 * rng.random(len(P))
                strobe = np.where((P.strobe > 0) & (u > 0.45), (rng.random(len(P)) < 0.35) * 3.0, 1.0)
                strobe_col = np.where(((P.strobe > 0) & (u > 0.45))[:, None], np.array([1.0, 0.97, 0.9]), col)
                w = strobe_col * (P.bright * env * flick * strobe)[:, None] * 1.25 / SUB
                splat(L, P.x, P.y, w)
                # trail sparks shed by chrysanthemum and willow stars
                tr = P.trail * env
                emit = rng.random(len(P)) < np.clip(tr * 0.55, 0, 1)
                if emit.any():
                    k = int(emit.sum())
                    willow = P.kind[emit] == 3
                    sparks.add(x=P.x[emit], y=P.y[emit], vx=P.vx[emit] * 0.15 + rng.normal(0, 3, k),
                               vy=P.vy[emit] * 0.15 + rng.normal(4, 3, k), drag=np.where(willow, 4.0, 2.5),
                               life=np.where(willow, rng.uniform(1.2, 2.0, k), rng.uniform(0.2, 0.45, k)),
                               r=SPARK[0], g=SPARK[1] * np.where(willow, 1.05, 1.0), b=SPARK[2],
                               bright=np.where(willow, 0.42, 0.5))
            # sparks
            if len(sparks):
                sparks.a["age"] += DT
                sparks.keep(sparks.age < sparks.life)
            if len(sparks):
                d = np.exp(-sparks.drag * DT)
                sparks.a["vx"] = sparks.vx * d + WIND * (1 - d)
                sparks.a["vy"] = sparks.vy * d + G * DT * 0.7
                sparks.a["x"] = sparks.x + sparks.vx * DT
                sparks.a["y"] = sparks.y + sparks.vy * DT
                u = sparks.age / sparks.life
                env = (1 - u) ** 2 * (0.6 + 0.4 * rng.random(len(sparks)))
                w = np.stack([sparks.r, sparks.g, sparks.b], 1) * (sparks.bright * env)[:, None] / SUB
                splat(L, sparks.x, sparks.y, w)

        # bloom: tight halo, soft glow, wide haze
        core = gauss(L, 1)
        light = 0.55 * L + 0.9 * core + 0.6 * gauss(core, 3) + 0.45 * gauss(core, 9)
        # smoke: faint drifting puffs, lit by the sky glow
        t = (f + 1) * SUB * DT
        if smoke:
            yy, xx = np.mgrid[0:N, 0:N]
            haze = np.zeros((N, N))
            for (t0, sx, sy, r0) in smoke:
                age = t - t0
                r = r0 * (1 + 0.8 * age)
                cx, cy = sx + 7 * age, sy + 5 * age
                haze += 0.05 * np.exp(-age / 2.5) * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r))
            light += haze[..., None] * (0.35 + 1.5 * sky)
        sky *= 0.86
        # filmic tone curve: hot cores clip to white, dim light keeps its colour
        out = 1 - np.exp(-1.7 * light)
        # fade the whole show out in the last 0.4 s so the final frame is empty
        # (and fade in over the first frames: frame 0 is empty, so before it plays and
        # after it ends the element shows nothing)
        tail = FW_FRAMES - f - 1
        out *= min(1.0, tail / (0.4 * FW_FPS), f / 3)
        a = out.max(axis=2)
        rgb = np.where(a[..., None] > 1e-4, out / np.maximum(a[..., None], 1e-4), 0)
        rgba = np.dstack([rgb, a])
        img = Image.fromarray(np.round(np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")
        frames.append(img)
        if stills_dir is not None:
            img.save(os.path.join(stills_dir, f"fw_{f:03d}.png"))

    frames[0].save(os.path.join(out_dir, "fireworks.webp"), save_all=True, append_images=frames[1:],
                   duration=round(1000 / FW_FPS), loop=1, lossless=False, quality=82, method=6,
                   alpha_quality=90, minimize_size=False, allow_mixed=False)
    print(f"fireworks.webp: {len(frames)} frames at {N}x{N}, "
          f"{os.path.getsize(os.path.join(out_dir, 'fireworks.webp')) / 1e6:.2f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--stills")
    a = ap.parse_args()
    if a.stills:
        os.makedirs(a.stills, exist_ok=True)
    render(a.out, a.stills)
