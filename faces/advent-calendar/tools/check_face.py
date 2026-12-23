"""Check which door shows on every date, and render previews.

Usage: python3 -I check_face.py <watchface.xml> <drawable_dir> <out_dir>

1. For every day of a normal year and a leap year, checks that each Condition has
   exactly one true Compare and that the right door is drawn (door 1 from January to
   1 December, then one door a day, and door 24 from Christmas Eve to New Year's Eve).
2. Writes preview PNGs and contact sheets: sheet.png (key moments), opening.png (the
   door swinging open, frame by frame) and doors.png (every door open on its picture).
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "tools")))
import wff_sim  # noqa: E402
from door import durations  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

XML, D, OUT = sys.argv[1:4]
HOLD = durations().index(max(durations()))     # the frame where the door is held open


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
                shown = sorted({r for r, *_ in sim.placed if r.startswith(("door_", "amb_"))
                                and not r.startswith("amb_markers")})
                exp = [f"amb_{want:02d}"] if amb else [f"door_{want:02d}#0"]
                assert shown == exp, f"{day} ambient={amb}: drew {shown}, expected {exp}"
                n += 1
            day += dt.timedelta(days=1)
    print(f"check_face: the right door, and only one, on all {n // 2} dates (active and always-on)")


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
    ("opening", "2026-12-23T10:08:32", {}, {"anim_frame": 4, "tapped": True}),
    ("open", "2026-12-23T10:08:32", {}, {"anim_frame": HOLD, "tapped": True}),
    ("no_seconds", "2026-12-01T19:42:10", {"seconds": "FALSE"}, {"anim_frame": HOLD, "tapped": True}),
    ("ambient", "2026-12-23T10:08:32", {}, {"ambient": True}),
    ("november", "2026-11-14T15:50:00", {}, {}),
    ("christmas_day", "2026-12-25T08:20:45", {}, {"anim_frame": HOLD, "tapped": True}),
    ("first_door", "2026-12-01T02:35:20", {}, {}),
]


def main():
    check_dates()
    tiles = []
    for name, iso, cfg, kw in SCENES:
        kw = dict(kw)
        amb = kw.pop("ambient", False)
        img, sim = wff_sim.run(XML, D, iso, 0, cfg, amb, **kw)
        assert all(h == 1 for h in sim.condition_hits), name
        img.save(os.path.join(OUT, f"{name}.png"))
        tiles.append(label(img.convert("RGB"), f"{name}  {iso[5:16].replace('T', ' ')}"))
    sheet(tiles, 4, "sheet.png")

    frames = len(durations())
    tiles = []
    for f in range(frames):
        img, _ = wff_sim.run(XML, D, "2026-12-23T10:08:32", 0, {}, False, anim_frame=f, tapped=True)
        tiles.append(label(img.convert("RGB"), f"frame {f} ({durations()[f]} ms)"))
    sheet(tiles, 5, "opening.png")

    tiles = []
    for day in range(1, 25):
        img, _ = wff_sim.run(XML, D, f"2026-12-{day:02d}T10:08:32", 0, {"seconds": "FALSE"}, False,
                             anim_frame=HOLD, tapped=True)
        tiles.append(label(img.convert("RGB").resize((300, 300), Image.LANCZOS), f"{day} December"))
    sheet(tiles, 6, "doors.png")
    print(f"check_face: previews in {OUT}")


if __name__ == "__main__":
    main()
