"""Check the date, time and countdown the face shows against Python's own clock.

Usage: python3 -I check_countdown.py <watchface.xml> <drawable_dir>

Runs the simulator in logic-only mode (no pixels) at several thousand moments:
every second around midnight on New Year's Eve (including leap years and 2100,
which isn't one), every day of four years, and random moments up to 2100. At each
it checks that every Condition has exactly one true Compare, then reads the digits
and words that would be drawn, row by row, and compares them with the expected text.
"""
import datetime as dt
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "tools")))
sys.path.insert(0, HERE)
import wff_sim  # noqa: E402
from params import DAYS, MIDNIGHT_SHOW_S, MONTHS  # noqa: E402

XML, D = sys.argv[1], sys.argv[2]
WORD = {"w_until": "UNTIL", "w_days": "DAYS", "w_day": "DAY", "w_eve": "EVE", "w_happy": "HAPPY",
        "w_am": "AM", "w_pm": "PM"}
ROWS = {"date": "date", "wd": "date", "mon": "date", "time": "time", "giant": "time", "label": "label",
        "w_until": "label", "days": "days", "w_days": "days", "w_day": "days", "w_eve": "days",
        "w_happy": "days", "hms": "hms", "w_am": "time", "w_pm": "time"}
STATIC = {"sky", "skyline"}


def read(sim):
    rows, fireworks = {}, 0
    for res, x, y, a in sim.placed:
        if res in STATIC:
            continue
        if res.startswith("fireworks#"):
            fireworks += 1
            continue
        head, _, tail = res.rpartition("_")
        key = res if res in WORD else head
        if key == "w":
            key = res
        if res.startswith("giant_"):
            tok = f"G{tail}"
        elif res in WORD:
            tok = WORD[res]
        elif head == "wd":
            tok = DAYS[int(tail) - 1]
        elif head == "mon":
            tok = MONTHS[int(tail) - 1]
        else:
            tok = ":" if tail == "colon" else tail
        rows.setdefault(ROWS[key], []).append((x, tok))
    out = {}
    for name, items in rows.items():
        toks = []
        for _, t in sorted(items):
            if toks and (t.isdigit() or t == ":") and (toks[-1][-1].isdigit() or toks[-1][-1] == ":"):
                toks[-1] += t
            else:
                toks.append(t)
        out[name] = toks
    return out, fireworks


def expected(t, clock, ambient):
    nxt = dt.datetime(t.year + 1, 1, 1)
    R = int((nxt - t).total_seconds())
    doy = t.timetuple().tm_yday
    e = {"date": [DAYS[t.isoweekday() % 7], str(t.day), MONTHS[t.month - 1]]}
    if doy > 1 and 1 <= R <= 10:
        e["time"] = [f"G{R}"]
    elif clock == "12":
        e["time"] = [f"{(t.hour - 1) % 12 + 1}:{t.minute:02d}", "AM" if t.hour < 12 else "PM"]
    else:
        e["time"] = [f"{t.hour:02d}:{t.minute:02d}"]
    if doy == 1:
        e["days"] = ["HAPPY"]
        e["hms"] = [str(t.year)]
    else:
        e["label"] = ["UNTIL", str(t.year + 1)]
        days = R // 86400
        e["days"] = ["EVE"] if days == 0 else [str(days), "DAY" if days == 1 else "DAYS"]
        T = R % 86400
        hms = f"{T // 3600:02d}:{T % 3600 // 60:02d}"
        e["hms"] = [hms if ambient else hms + f":{T % 60:02d}"]
    show = doy == 1 and t.hour * 3600 + t.minute * 60 + t.second < MIDNIGHT_SHOW_S
    return e, 0 if ambient else (2 if show else 1)


def moments():
    for y in (2026, 2027, 2028, 2099, 2100):            # 2028 is a leap year; 2100 isn't
        start = dt.datetime(y, 12, 31, 23, 59, 40)
        for s in range(45):
            yield start + dt.timedelta(seconds=s)
        for s in (14 * 60 + 58, 14 * 60 + 59, 15 * 60, 15 * 60 + 1):  # end of the midnight show
            yield dt.datetime(y + 1, 1, 1) + dt.timedelta(seconds=s)
    for y in (2026, 2027, 2028, 2029):
        d = dt.datetime(y, 1, 1)
        while d.year == y:
            for hms in ((0, 0, 0), (0, 0, 1), (9, 5, 7), (12, 0, 0), (23, 59, 59)):
                yield d.replace(hour=hms[0], minute=hms[1], second=hms[2])
            d += dt.timedelta(days=1)
    rng = random.Random(7)
    base = dt.datetime(2026, 1, 1)
    for _ in range(1500):
        yield base + dt.timedelta(seconds=rng.randrange(0, 75 * 365 * 86400))


def main():
    n = 0
    bad = []
    for i, t in enumerate(moments()):
        clock = "12" if i % 2 else "24"
        ambient = i % 7 == 0
        sim = wff_sim.Sim(XML, D, t, 0, {"clock": clock}, ambient, draw=False)
        sim.render()
        if any(h != 1 for h in sim.condition_hits):
            bad.append(f"{t} clock={clock}: a Condition had {sorted(set(sim.condition_hits))} true Compares")
        got, fw = read(sim)
        want, want_fw = expected(t, clock, ambient)
        if got != want or fw != want_fw:
            bad.append(f"{t} clock={clock} ambient={ambient}: shows {got} fireworks={fw}, expected {want} fireworks={want_fw}")
        n += 1
    if bad:
        print("\n".join(bad[:25]))
        sys.exit(f"check_countdown: {len(bad)} of {n} moments wrong")
    print(f"check_countdown: {n} moments correct (date, time, countdown, final ten, New Year's Day, fireworks)")


if __name__ == "__main__":
    main()
