"""Render preview images of the face at key moments.

Usage: python3 -I check_faces.py <watchface.xml> <drawable_dir> <out_dir>
Writes one PNG per scene and contact sheets (sheet.png, fireworks.png).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "tools")))
import wff_sim  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

XML, D, OUT = sys.argv[1:4]
SCENES = [
    ("countdown", "2026-12-07T22:08:32", {}, {}),
    ("tap_fireworks", "2026-12-07T10:08:32", {}, {"anim_frame": 66, "tapped": True}),
    ("24_hour", "2026-12-07T22:08:32", {"clock": "24"}, {}),
    ("one_day", "2026-12-30T09:15:00", {}, {}),
    ("new_years_eve", "2026-12-31T22:30:00", {}, {}),
    ("final_ten", "2026-12-31T23:59:53", {}, {}),
    ("midnight_show", "2027-01-01T00:00:04", {}, {"anim_frame": 96}),
    ("new_years_day", "2027-01-01T15:20:00", {}, {}),
    ("ambient", "2026-12-07T10:08:32", {}, {"ambient": True}),
    ("long_countdown", "2027-01-02T08:00:00", {}, {}),
]


def label(img, text):
    d = ImageDraw.Draw(img)
    d.text((10, img.height - 22), text, fill=(200, 200, 200, 255), font=ImageFont.load_default())
    return img


def main():
    tiles = []
    for name, iso, cfg, kw in SCENES:
        kw = dict(kw)
        amb = kw.pop("ambient", False)
        img, sim = wff_sim.run(XML, D, iso, 0, cfg, amb, **kw)
        assert all(h == 1 for h in sim.condition_hits), name
        img.save(os.path.join(OUT, f"{name}.png"))
        tiles.append(label(img.convert("RGB"), f"{name}  {iso[5:16].replace('T', ' ')}"))
    w = tiles[0].width
    sheet = Image.new("RGB", (w * 5, w * 2), (24, 24, 28))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 5) * w, (i // 5) * w))
    sheet.save(os.path.join(OUT, "sheet.png"))
    # the fireworks show over the face, every 12th frame
    fw = []
    for f in range(12, 144, 12):
        img, _ = wff_sim.run(XML, D, "2026-12-07T10:08:32", 0, {}, False, anim_frame=f, tapped=True)
        fw.append(label(img.convert("RGB"), f"frame {f}"))
    sheet = Image.new("RGB", (w * 4, w * 3), (24, 24, 28))
    for i, t in enumerate(fw):
        sheet.paste(t, ((i % 4) * w, (i // 4) * w))
    sheet.save(os.path.join(OUT, "fireworks.png"))
    print(f"check_faces: {len(SCENES)} scenes and the fireworks sheet in {OUT}")


if __name__ == "__main__":
    main()
