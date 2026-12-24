"""Check which door shows on every date, and render previews.

Usage: python3 -I check_face.py <watchface.xml> <drawable_dir> <out_dir>

1. For every day of a normal year and a leap year, checks that each Condition has
   exactly one true Compare and that the right door is on the canvas (door 1 from
   January to 1 December, then one door a day, and door 24 from Christmas Eve to New
   Year's Eve). The other 23 must wait off the canvas, so they get no taps and are
   still closed when their day comes.
2. Checks that taps alternate: closed, opening, open, closing, closed.
3. Writes preview PNGs and contact sheets: sheet.png (key moments), opening.png (the
   door swinging open and shut, frame by frame) and doors.png (every door open).
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "tools")))
import wff_sim  # noqa: E402
from params import CANVAS, CLOSE_STEPS, OPEN_STEPS, T_FRAME  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

XML, D, OUT = sys.argv[1:4]


def expected_door(day):
    if day.month < 12:
        return 1
    return min(day.day, 24)


def check_dates():
    n = 0
    for year in (2026, 2028):
        day = dt.date(year, 1, 1)
        while day.year == year:
            for amb in (False, True):
                _, sim = wff_sim.run(XML, D, f"{day.isoformat()}T12:00:00", 0, {}, amb, draw=False)
                assert all(h == 1 for h in sim.condition_hits), f"{day}: Compares true per Condition {sim.condition_hits}"
                want = expected_door(day)
                on = sorted({r for r, x, y, a in sim.placed if r.startswith(("door_", "amb_"))
                             and not r.startswith("amb_markers") and x < CANVAS})
                exp = [f"amb_{want:02d}"] if amb else [f"door_{want:02d}_closed"]
                assert on == exp, f"{day} ambient={amb}: drew {on}, expected {exp}"
                if not amb:
                    # every other door waits off the canvas, where it can't be tapped
                    off = {r for r, x, y, a in sim.placed if r.startswith("door_") and x >= CANVAS}
                    assert len(off) == 23, f"{day}: {len(off)} doors off the canvas, expected 23"
                n += 1
            day += dt.timedelta(days=1)
    print(f"check_face: the right door, and only one, on all {n // 2} dates (active and always-on)")


def check_taps():
    """Each tap switches animation: (taps, frame or None for 'finished') -> what's drawn."""
    cases = [(0, None, "door_23_closed"), (1, 2, "door_23_open#2"), (1, None, "door_23_opened"),
             (2, 1, "door_23_close#1"), (2, None, "door_23_closed"), (3, None, "door_23_opened")]
    for taps, frame, want in cases:
        _, sim = wff_sim.run(XML, D, "2026-12-23T10:08:32", 0, {}, False, draw=False, tapped=taps, anim_frame=frame)
        shown = [r for r, x, *_ in sim.placed if r.startswith("door_") and x < CANVAS]
        assert shown == [want], f"after {taps} taps (frame {frame}): drew {shown}, expected {want}"
    print("check_face: taps alternate open and closed")


def label(img, text):
    ImageDraw.Draw(img).text((10, img.height - 22), text, fill=(220, 220, 220, 255), font=ImageFont.load_default())
    return img


def sheet(tiles, cols, name):
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    s = Image.new("RGB", (w * cols, h * rows), (24, 24, 28))
    for i, t in enumerate(tiles):
        s.paste(t, ((i % cols) * w, (i // cols) * h))
    s.save(os.path.join(OUT, name))


SCENES = [
    ("closed", "2026-12-23T10:08:32", {}, {}),
    ("opening", "2026-12-23T10:08:32", {}, {"anim_frame": 3, "tapped": 1}),
    ("open", "2026-12-23T10:08:32", {}, {"tapped": 1}),
    ("no_seconds", "2026-12-01T19:42:10", {"seconds": "FALSE"}, {"tapped": 1}),
    ("ambient", "2026-12-23T10:08:32", {}, {"ambient": True}),
    ("november", "2026-11-14T15:50:00", {}, {}),
    ("christmas_day", "2026-12-25T08:20:45", {}, {"tapped": 3}),
    ("first_door", "2026-12-01T02:35:20", {}, {}),
]


def main():
    check_dates()
    check_taps()
    tiles = []
    for name, iso, cfg, kw in SCENES:
        kw = dict(kw)
        amb = kw.pop("ambient", False)
        img, sim = wff_sim.run(XML, D, iso, 0, cfg, amb, **kw)
        assert all(h == 1 for h in sim.condition_hits), name
        img.save(os.path.join(OUT, f"{name}.png"))
        tiles.append(label(img.convert("RGB"), f"{name}  {iso[5:16].replace('T', ' ')}"))
    sheet(tiles, 4, "sheet.png")

    tiles = []
    for taps, steps, what in ((1, OPEN_STEPS, "opening"), (2, CLOSE_STEPS, "closing")):
        for f in range(len(steps)):
            img, _ = wff_sim.run(XML, D, "2026-12-23T10:08:32", 0, {}, False, anim_frame=f, tapped=taps)
            tiles.append(label(img.convert("RGB"), f"tap {taps}, {what} frame {f} ({T_FRAME} ms)"))
    sheet(tiles, 6, "opening.png")

    tiles = []
    for day in range(1, 25):
        img, _ = wff_sim.run(XML, D, f"2026-12-{day:02d}T10:08:32", 0, {"seconds": "FALSE"}, False,
                             tapped=1)
        tiles.append(label(img.convert("RGB").resize((300, 300), Image.LANCZOS), f"{day} December"))
    sheet(tiles, 6, "doors.png")
    print(f"check_face: previews in {OUT}")


if __name__ == "__main__":
    main()
