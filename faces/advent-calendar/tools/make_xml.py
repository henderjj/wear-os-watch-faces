"""Generate res/raw/watchface.xml and res/values/strings.xml for Advent Calendar.

Usage: python3 -I make_xml.py <watchface.xml> <strings.xml>

Today's door is chosen with one test per door: a Transform moves today's door onto the
canvas (the others wait off it), and a Condition picks the always-on outline. The tests
use the numeric [MONTH] and [DAY] with exact matches, and exactly one is true on every
date:

    door 1    1 December, and January to November (the calendar is waiting to start)
    door n    n December, for n = 2 ... 23
    door 24   24 to 31 December (the last door stays up until the new year)
"""
import json
import os
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "generated")
sys.path.insert(0, HERE)
from params import (ANIM_H, ANIM_W, ANIM_X, ANIM_Y, CANVAS, CENTER, DOOR_H, DOOR_W, DOOR_X, DOOR_Y,  # noqa: E402
                    SHADOW_OFFSET)

XML_OUT, STRINGS_OUT = sys.argv[1], sys.argv[2]
HANDS = json.load(open(os.path.join(GEN, "hands.json")))

strings = {
    "watch_face_name": "Advent Calendar",
    "cfg_seconds": "Second hand",
}


def ind(text, n):
    return "\n".join((" " * n + line) if line else line for line in text.splitlines())


def ambient(a):
    return f'<Variant mode="AMBIENT" target="alpha" value="{a}" />'


def image(res, x, y, w, h, extra="", alpha=None):
    a = f' alpha="{alpha}"' if alpha is not None else ""
    inner = f"\n  {extra}" if extra else ""
    return f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}"{a}>{inner}\n  <Image resource="{res}" />\n</PartImage>'


def group(name, body, extra=""):
    inner = (extra + "\n" if extra else "") + body
    return f'<Group name="{name}" x="0" y="0" width="{CANVAS}" height="{CANVAS}">\n{ind(inner, 2)}\n</Group>'


def condition(cases):
    """cases: [(expression, single element)]. The expressions must be mutually exclusive
    and cover every case: WFF draws every true Compare, and there is no Default."""
    exprs = "\n".join(f'    <Expression name="c{i}"><![CDATA[{e}]]></Expression>' for i, (e, _) in enumerate(cases))
    comps = "\n".join(f'  <Compare expression="c{i}">\n{ind(el, 4)}\n  </Compare>' for i, (_, el) in enumerate(cases))
    return f"<Condition>\n  <Expressions>\n{exprs}\n  </Expressions>\n{comps}\n</Condition>"


def door_test(n):
    if n == 1:
        return "[MONTH] < 12 || ([MONTH] == 12 && [DAY] == 1)"
    if n == 24:
        return "[MONTH] == 12 && [DAY] >= 24"
    return f"[MONTH] == 12 && [DAY] == {n}"


OFF_SCREEN = 1000      # x of every door except today's: off the canvas, so it can't be tapped


def door(n):
    """Day n's door. All 24 are always in the scene; every one but today's sits off the
    canvas. (Inside a Condition, the watch carried the open/closed state over to the next
    day's door, so the new day started open.) Off the canvas, a door gets no taps, so it
    is still closed when its day comes.

    An AnimatedImages container switches to its next animation on every tap, and the tap
    plays it. The first is the closing animation, shown as its thumbnail (the closed
    door) until the first tap, so taps alternate: open, close, open ... THUMBNAIL after
    playing holds each animation's end state: the open door on the picture, or the
    closed door."""
    return (f'<PartAnimatedImage name="door_{n:02d}" x="{OFF_SCREEN}" y="{ANIM_Y}" width="{ANIM_W}" height="{ANIM_H}">\n'
            f'  <Transform target="x" value="{escape(f"({door_test(n)}) ? {ANIM_X} : {OFF_SCREEN}")}" />\n'
            f'  <AnimationController play="TAP" beforePlaying="THUMBNAIL" afterPlaying="THUMBNAIL" />\n'
            f'  <AnimatedImages change="TAP">\n'
            f'    <AnimatedImage resource="door_{n:02d}_close" format="WEBP" thumbnail="door_{n:02d}_closed" />\n'
            f'    <AnimatedImage resource="door_{n:02d}_open" format="WEBP" thumbnail="door_{n:02d}_opened" />\n'
            f'  </AnimatedImages>\n'
            f'</PartAnimatedImage>')


def ambient_door(n):
    return image(f"amb_{n:02d}", DOOR_X, DOOR_Y, DOOR_W, DOOR_H, ambient(255), alpha=0)


def hand(tag, res, info, dx=0, dy=0, extra=""):
    x, y = round(CENTER - info["px"]) + dx, round(CENTER - info["py"]) + dy
    px, py = (CENTER - x + dx) / info["w"], (CENTER - y + dy) / info["h"]
    inner = f"\n  {extra}\n" if extra else ""
    end = f"{inner}</{tag}>" if extra else f"</{tag}>"
    return (f'<{tag} resource="{res}" x="{x}" y="{y}" width="{info["w"]}" height="{info["h"]}" '
            f'pivotX="{px:.6f}" pivotY="{py:.6f}">{end}')


def clock():
    sx, sy = SHADOW_OFFSET
    h, m = HANDS["hour"], HANDS["minute"]
    hands = "\n".join([
        hand("HourHand", "hour_shadow", h, sx, sy, ambient(0)),
        hand("MinuteHand", "minute_shadow", m, sx, sy, ambient(0)),
        hand("HourHand", "hour", h),
        hand("MinuteHand", "minute", m),
    ])
    return f'<AnalogClock x="0" y="0" width="{CANVAS}" height="{CANVAS}">\n{ind(hands, 2)}\n</AnalogClock>'


def seconds():
    sx, sy = SHADOW_OFFSET
    s = HANDS["second"]
    sweep = '<Sweep frequency="15" />'
    hands = "\n".join([
        hand("SecondHand", "second_shadow", s, sx, sy, sweep),
        hand("SecondHand", "second", s, 0, 0, sweep),
    ])
    clk = (f'<AnalogClock x="0" y="0" width="{CANVAS}" height="{CANVAS}">\n  {ambient(0)}\n'
           f'{ind(hands, 2)}\n</AnalogClock>')
    return (f'<BooleanConfiguration id="seconds">\n  <BooleanOption id="TRUE">\n{ind(clk, 4)}\n'
            f'  </BooleanOption>\n</BooleanConfiguration>')


c = HANDS["cap"]
scene = "\n".join([
    image("board", 0, 0, CANVAS, CANVAS, ambient(0)),
    image("amb_markers", 0, 0, CANVAS, CANVAS, ambient(255), alpha=0),
    group("doors", "\n".join(door(n) for n in range(1, 25)), ambient(0)),
    condition([(door_test(n), ambient_door(n)) for n in range(1, 25)]),
    clock(),
    seconds(),
    image("cap", CENTER - c["w"] // 2, CENTER - c["h"] // 2, c["w"], c["h"]),
])

xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Generated by tools/make_xml.py. Edit the scripts and run tools/build.py; don't edit this file. -->
<WatchFace width="{CANVAS}" height="{CANVAS}">
  <Metadata key="CLOCK_TYPE" value="ANALOG" />
  <Metadata key="PREVIEW_TIME" value="10:08:32" />
  <UserConfigurations>
    <BooleanConfiguration id="seconds" displayName="cfg_seconds" defaultValue="TRUE" />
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
