"""Regenerate every image and the watch face XML, then run the checks.

Usage (from faces/advent-calendar):
    python tools/build.py [--skip-checks]

Needs Python 3.9+ with numpy and Pillow at the versions in ../../tools/requirements.txt.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
RES = os.path.join(PROJECT, "watchface", "src", "main", "res")
DRAWABLE = os.path.join(RES, "drawable-nodpi")
GEN = os.path.join(HERE, "generated")
SHARED = os.path.normpath(os.path.join(PROJECT, "..", "..", "tools"))  # repo-level shared tools
FONT = os.path.join(PROJECT, "inputs", "MountainsOfChristmas-Bold.woff")
ASSETS = os.path.join(GEN, "drawable")


def run(script, *args, where=HERE):
    print(f"> {script} {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, "-I", os.path.join(where, script), *args], check=True, cwd=HERE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-checks", action="store_true")
    a = ap.parse_args()

    shutil.rmtree(GEN, ignore_errors=True)
    os.makedirs(ASSETS)
    run("background.py", FONT, ASSETS)
    run("hands.py", ASSETS)
    run("door.py", FONT, ASSETS)

    for f in glob.glob(os.path.join(DRAWABLE, "*")):
        os.remove(f)
    for f in glob.glob(os.path.join(ASSETS, "*")):
        shutil.copy(f, DRAWABLE)

    xml = os.path.join(RES, "raw", "watchface.xml")
    run("make_xml.py", xml, os.path.join(RES, "values", "strings.xml"))

    # Preview in the watch-face picker: 10:08:32 (PREVIEW_TIME) on 24 December, with the
    # door swinging open
    sys.path.insert(0, SHARED)
    sys.path.insert(0, HERE)
    import wff_sim
    from PIL import Image, ImageDraw
    from params import PREVIEW_FRAME
    img, _ = wff_sim.run(xml, DRAWABLE, "2026-12-24T10:08:32", 0, {"seconds": "TRUE"},
                         anim_frame=PREVIEW_FRAME, tapped=True)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, img.width - 1, img.height - 1], fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    out.save(os.path.join(DRAWABLE, "preview.png"), optimize=True)

    run("wff_lint.py", xml, RES, where=SHARED)
    if not a.skip_checks:
        os.makedirs(os.path.join(GEN, "previews"), exist_ok=True)
        run("check_face.py", xml, DRAWABLE, os.path.join(GEN, "previews"))
    print("Done. Validate with:  python ../../tools/validate_wff.py watchface/src/main/res/raw/watchface.xml --version 1")


if __name__ == "__main__":
    main()
