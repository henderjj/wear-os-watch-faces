"""Generate res/raw/watchface.xml and res/values/strings.xml for New Year Countdown.

Usage: python3 -I make_xml.py <watchface.xml> <strings.xml>

The countdown is worked out on the watch from local-time data sources:

    R = seconds until midnight on 1 January
      = (days in this year - day of year + 1) * 86400 - seconds since midnight

Days in the year is 365 plus a leap-day term built from round(clamp(YEAR % 4, 0, 1)),
which is an integer 0 or 1, so R stays an exact integer. Every digit is an image
chosen by a Condition whose Compares test integer ranges or exact matches, and each
Condition has exactly one true Compare at any moment (checked by check_countdown.py).
"""
import json
import os
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "generated")
sys.path.insert(0, HERE)
from params import (CANVAS, CENTER, MIDNIGHT_SHOW_S, ROW_DATE, ROW_DAYS, ROW_GIANT, ROW_HMS,  # noqa: E402
                    ROW_LABEL, ROW_TIME)

XML_OUT, STRINGS_OUT = sys.argv[1], sys.argv[2]
L = json.load(open(os.path.join(GEN, "text_layout.json")))
M = L["margin"]
C = CENTER
DAY = 86400

LEAP = ("(1 - round(clamp([YEAR] % 4, 0, 1))) - (1 - round(clamp([YEAR] % 100, 0, 1)))"
        " + (1 - round(clamp([YEAR] % 400, 0, 1)))")
R = f"((366 + {LEAP} - [DAY_OF_YEAR]) * 86400 - [SECONDS_IN_DAY])"
R_MAX = 366 * DAY
NEW_YEARS_DAY = "[DAY_OF_YEAR] == 1"
NOT_NEW_YEARS_DAY = "[DAY_OF_YEAR] > 1"

strings = {
    "watch_face_name": "New Year Countdown",
    "cfg_clock": "Clock format (12/24-hour)",
    "clock_12": "12-hour (3:45 PM)",
    "clock_24": "24-hour (15:45)",
}


# ---------------------------------------------------------------- XML helpers
def ind(text, n):
    return "\n".join((" " * n + line) if line else line for line in text.splitlines())


def image(res, x, y, w, h, extra=""):
    return (f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}">{extra}\n'
            f'  <Image resource="{res}" />\n</PartImage>')


def group(name, body, extra="", alpha=None):
    a = f' alpha="{alpha}"' if alpha is not None else ""
    if not body and not extra:
        return f'<Group name="{name}" x="0" y="0" width="{CANVAS}" height="{CANVAS}"{a} />'
    inner = (extra + "\n" if extra else "") + body
    return (f'<Group name="{name}" x="0" y="0" width="{CANVAS}" height="{CANVAS}"{a}>\n'
            f'{ind(inner, 2)}\n</Group>')


def condition(cases):
    """cases: [(expression, single element)]. The expressions must be mutually exclusive
    and cover every case: WFF draws every true Compare, and there is no Default."""
    exprs = "\n".join(f'    <Expression name="c{i}"><![CDATA[{e}]]></Expression>' for i, (e, _) in enumerate(cases))
    comps = "\n".join(f'  <Compare expression="c{i}">\n{ind(el, 4)}\n  </Compare>' for i, (_, el) in enumerate(cases))
    return f"<Condition>\n  <Expressions>\n{exprs}\n  </Expressions>\n{comps}\n</Condition>"


AMBIENT_HIDE = '<Variant mode="AMBIENT" target="alpha" value="0" />'


def ambient(a):
    return f'<Variant mode="AMBIENT" target="alpha" value="{a}" />'


# ---------------------------------------------------------------- digit tests
def int_digit(v, place, k):
    """Digit k at place (1, 10, 100, 1000) of a non-negative integer expression v."""
    if place == 1:
        return f"({v}) % 10 == {k}"
    return f"(({v}) % {10 * place} - ({v}) % {place}) == {k * place}"


def unit_digit(v, unit, place, k, vmax):
    """Digit k at place of floor(v / unit), as an integer range test on v (no division)."""
    span = unit * place
    mod = 10 * span
    x = f"({v})" if mod >= vmax else f"(({v}) % {mod})"
    lo, hi = k * span, (k + 1) * span
    if k == 0:
        return f"{x} < {hi}"
    return f"{x} >= {lo} && {x} < {hi}"


# ---------------------------------------------------------------- rows
def tok_digit(set_name, tests):
    """tests: [(expression, digit k)] covering every value the digit can take."""
    return ("dig", set_name, tests, L["sets"][set_name]["cell"])


def tok_colon(set_name):
    return ("img", f"{set_name}_colon", L["sets"][set_name]["colon"], L["sets"][set_name]["h"])


def tok_word(res):
    w, h = L["words"][res]
    return ("img", res, w - 2 * M, h)


def tok_gap(px):
    return ("gap", px)


def row(name, tokens, cy, extra="", alpha=None):
    widths = [t[-1] if t[0] == "gap" else (t[3] if t[0] == "dig" else t[2]) for t in tokens]
    x = round(C - sum(widths) / 2)
    parts = []
    for t, w in zip(tokens, widths):
        if t[0] == "img":
            h = t[3]
            parts.append(image(t[1], x - M, round(cy - h / 2), w + 2 * M, h))
        elif t[0] == "dig":
            s = L["sets"][t[1]]
            h = s["h"]
            parts.append(condition([(e, image(f"{t[1]}_{k}", x - M, round(cy - h / 2), w + 2 * M, h))
                                    for e, k in t[2]]))
        elif t[0] == "fixed":
            parts.append(t[1](x))
        x += w
    return group(name, "\n".join(parts), extra, alpha)


def clock_digits(set_name, v, place, krange):
    return tok_digit(set_name, [(int_digit(v, place, k), k) for k in krange])


def countdown_digits(set_name, v, unit, place, krange, vmax):
    return tok_digit(set_name, [(unit_digit(v, unit, place, k, vmax), k) for k in krange])


# ---------------------------------------------------------------- date: MON 7 DEC
def date_row():
    wd_w, mo_w = L["weekday_w"], L["month_w"]
    h = L["sets"]["date"]["h"]
    y = round(ROW_DATE - h / 2)

    def weekday(x):
        return condition([(f"[DAY_OF_WEEK] == {i}", image(f"wd_{i}", x - M, y, wd_w + 2 * M, h)) for i in range(1, 8)])

    def month(x):
        return condition([(f"[MONTH] == {i}", image(f"mon_{i}", x - M, y, mo_w + 2 * M, h)) for i in range(1, 13)])

    gap = 7
    one = [("fixed", weekday, wd_w), tok_gap(gap), clock_digits("date", "[DAY]", 1, range(1, 10)),
           tok_gap(gap), ("fixed", month, mo_w)]
    two = [("fixed", weekday, wd_w), tok_gap(gap), clock_digits("date", "[DAY]", 10, range(1, 4)),
           clock_digits("date", "[DAY]", 1, range(10)), tok_gap(gap), ("fixed", month, mo_w)]
    # centre on the number: pad the shorter side so weekday and month boxes are symmetric
    return group("date", condition([("[DAY] < 10", row("date_1", one, ROW_DATE)),
                                    ("[DAY] >= 10", row("date_2", two, ROW_DATE))]), ambient(170))


# ---------------------------------------------------------------- time, or the final ten seconds
def giant():
    cases = []
    for k in range(1, 11):
        w, h = L["giant"][str(k)]
        cases.append((f"{R} == {k}", image(f"giant_{k}", round(C - w / 2), round(ROW_GIANT - h / 2), w, h)))
    return group("final_ten", condition(cases))


def am_pm(x):
    """AM/PM after the minutes in 12-hour mode, top-aligned with the digits. It sits
    outside the row's width, so the time itself stays centred."""
    w, h = L["words"]["w_am"]
    y = round(ROW_TIME - L["sets"]["time"]["cap"] / 2) - M
    return condition([("[HOUR_0_23] < 12", image("w_am", x + 6 - M, y, w, h)),
                      ("[HOUR_0_23] >= 12", image("w_pm", x + 6 - M, y, *L["words"]["w_pm"]))])


def time_opt(hour_src, two_digit_only):
    hh_tens = clock_digits("time", hour_src, 10, range(0, 3) if two_digit_only else range(1, 2))
    hh_units = clock_digits("time", hour_src, 1, range(10))
    mm = [clock_digits("time", "[MINUTE]", 10, range(6)), clock_digits("time", "[MINUTE]", 1, range(10))]
    colon = tok_colon("time")
    suffix = [] if two_digit_only else [("fixed", am_pm, 0)]
    long_row = row("time_hhmm", [hh_tens, hh_units, colon] + mm + suffix, ROW_TIME)
    if two_digit_only:
        normal = [(f"{R} > 10", long_row)]
    else:
        short_row = row("time_hmm", [hh_units, colon] + mm + suffix, ROW_TIME)
        normal = [(f"{R} > 10 && {hour_src} < 10", short_row), (f"{R} > 10 && {hour_src} >= 10", long_row)]
    return condition([(f"{R} <= 10", giant())] + normal)


def clock():
    opts = [("12", time_opt("[HOUR_1_12]", False)), ("24", time_opt("[HOUR_0_23]", True))]
    body = "\n".join(f'<ListOption id="{i}">\n{ind(el, 2)}\n</ListOption>' for i, el in opts)
    return f'<ListConfiguration id="clock">\n{ind(body, 2)}\n</ListConfiguration>'


# ---------------------------------------------------------------- countdown
def countdown():
    year = "[YEAR] + 1"
    label = row("until", [tok_word("w_until"), tok_gap(7)] +
                [clock_digits("label", year, p, range(10)) for p in (1000, 100, 10, 1)], ROW_LABEL)

    def days(digits):
        places = [100, 10, 1][3 - digits:]
        toks = [countdown_digits("days", R, DAY, p, range(1, 10) if i == 0 else range(10), R_MAX)
                for i, p in enumerate(places)]
        return row(f"days_{digits}", toks + [tok_gap(6), tok_word("w_days")], ROW_DAYS)

    days_row = condition([
        (f"{R} >= {100 * DAY}", days(3)),
        (f"{R} >= {10 * DAY} && {R} < {100 * DAY}", days(2)),
        (f"{R} >= {2 * DAY} && {R} < {10 * DAY}", days(1)),
        (f"{R} >= {DAY} && {R} < {2 * DAY}",
         row("days_one", [countdown_digits("days", R, DAY, 1, [1], R_MAX), tok_gap(6), tok_word("w_day")], ROW_DAYS)),
        (f"{R} < {DAY}", row("eve", [tok_word("w_eve")], ROW_DAYS)),
    ])
    T = f"{R} % 86400"
    hh = [countdown_digits("hms", T, 3600, 10, range(3), DAY), countdown_digits("hms", T, 3600, 1, range(10), DAY)]
    mm = [countdown_digits("hms", f"{R} % 3600", 60, 10, range(6), 3600),
          countdown_digits("hms", f"{R} % 3600", 60, 1, range(10), 3600)]
    ss = [countdown_digits("hms", f"{R} % 60", 1, 10, range(6), 60),
          countdown_digits("hms", f"{R} % 60", 1, 1, range(10), 60)]
    colon = tok_colon("hms")
    # Always-on updates once a minute, so it shows hours and minutes only
    active = row("hms", hh + [colon] + mm + [colon] + ss, ROW_HMS, AMBIENT_HIDE)
    dim = row("hm_ambient", hh + [colon] + mm, ROW_HMS, ambient(255), alpha=0)
    return group("countdown", "\n".join([label, days_row, active, dim]), ambient(200))


def celebration():
    happy = row("happy", [tok_word("w_happy")], ROW_DAYS)
    year = row("year", [clock_digits("hms", "[YEAR]", p, range(10)) for p in (1000, 100, 10, 1)], ROW_HMS)
    return group("happy_new_year", happy + "\n" + year, ambient(200))


# ---------------------------------------------------------------- fireworks
def fireworks_part(name, play, extra_ctl=""):
    return (f'<PartAnimatedImage name="{name}" x="0" y="0" width="{CANVAS}" height="{CANVAS}">\n'
            f'  <AnimationController play="{play}" beforePlaying="FIRST_FRAME" afterPlaying="FIRST_FRAME"{extra_ctl} />\n'
            f'  <AnimatedImage resource="fireworks" format="WEBP" />\n'
            f'</PartAnimatedImage>')


def fireworks():
    # The first and last frames are empty, so the element is invisible until it plays.
    # It stays drawn (not HIDE) so its whole area keeps answering taps.
    tap = fireworks_part("fireworks_tap", "TAP")
    show = f"{NEW_YEARS_DAY} && [SECONDS_IN_DAY] < {MIDNIGHT_SHOW_S}"
    no_show = f"{NOT_NEW_YEARS_DAY} || [SECONDS_IN_DAY] >= {MIDNIGHT_SHOW_S}"
    midnight = condition([
        (show, group("midnight_show", fireworks_part("fireworks_midnight", "ON_VISIBLE", ' repeat="TRUE"'))),
        (no_show, group("no_show", "")),
    ])
    return group("fireworks", tap + "\n" + midnight, AMBIENT_HIDE)


# ---------------------------------------------------------------- assemble
scene = "\n".join([
    image("sky", 0, 0, CANVAS, CANVAS, "\n  " + AMBIENT_HIDE),
    fireworks(),
    image("skyline", 0, 0, CANVAS, CANVAS, "\n  " + AMBIENT_HIDE),
    date_row(),
    clock(),
    condition([(NOT_NEW_YEARS_DAY, countdown()), (NEW_YEARS_DAY, celebration())]),
])

xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Generated by tools/make_xml.py. Edit the scripts and run tools/build.py; don't edit this file. -->
<WatchFace width="{CANVAS}" height="{CANVAS}">
  <Metadata key="CLOCK_TYPE" value="DIGITAL" />
  <Metadata key="PREVIEW_TIME" value="22:08:32" />
  <UserConfigurations>
    <ListConfiguration id="clock" displayName="cfg_clock" defaultValue="12">
      <ListOption id="12" displayName="clock_12" icon="opt_clock_12" />
      <ListOption id="24" displayName="clock_24" icon="opt_clock_24" />
    </ListConfiguration>
  </UserConfigurations>
  <Scene backgroundColor="#ff000000">
{ind(scene, 4)}
  </Scene>
</WatchFace>
"""
with open(XML_OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(xml)

body = "\n".join(f'  <string name="{k}">{v}</string>' for k, v in strings.items())
with open(STRINGS_OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(f'<?xml version="1.0" encoding="utf-8"?>\n<!-- Generated by tools/make_xml.py -->\n<resources>\n{body}\n</resources>\n')
print(f"{XML_OUT}: {len(xml) / 1024:.0f} KB")
