# Advent Calendar: how it works

## 1. Watch Face Format only
Wear OS installs only Watch Face Format (WFF) faces, which contain no code. So the door is an animated WebP that the watch's renderer plays when you tap it, and the choice of door is a `Condition` on the date. Everything is version 1 of the format.

## 2. Choosing today's door
Each door has a test on the numeric `[MONTH]` and `[DAY]`, with exact matches:

| Door | When |
|---|---|
| 1 | `[MONTH] < 12 \|\| ([MONTH] == 12 && [DAY] == 1)` |
| 2 to 23 | `[MONTH] == 12 && [DAY] == n` |
| 24 | `[MONTH] == 12 && [DAY] >= 24` |

Exactly one test is true on every date.

**All 24 doors are always in the scene**, and each one's position is set by a `Transform`: `x` is the door's place when its test is true, and 1000 (off the canvas) otherwise. Version 1.1.0 put the doors in a `Condition` instead, and on the watch the open or closed state carried over at midnight: door 24 appeared open after door 23 was left open. A door off the canvas can't be tapped, so it's still closed when its day comes.

Each door keeps its own state while the face is loaded, so a door left open is still open the next time its day comes round: door 1 if it was opened in November, or any door a year later. Reloading the face (switching faces, reinstalling or restarting the watch) closes them all.

The always-on outlines (`amb_NN.png`) are still chosen by a `Condition`. WFF draws every true `Compare`, so the tests are mutually exclusive and cover every date, with no `Default`.

`tools/check_face.py` checks every day of 2026 and of the leap year 2028, active and always-on. It fails if any `Condition` has other than one true `Compare`, the wrong door is on the canvas, or any of the other 23 is not off it.

## 3. The door
WFF v1 has no variables, so a tap can't flip a stored "open" flag. What it does have is `AnimatedImages`: a container of animations that switches to the next one on every tap. Each door is a `PartAnimatedImage` holding two:

```xml
<AnimationController play="TAP" beforePlaying="THUMBNAIL" afterPlaying="THUMBNAIL" />
<AnimatedImages change="TAP">
  <AnimatedImage resource="door_23_close" format="WEBP" thumbnail="door_23_closed" />
  <AnimatedImage resource="door_23_open" format="WEBP" thumbnail="door_23_opened" />
</AnimatedImages>
```

- Before the first tap, the closing animation is current and shows its thumbnail, the closed door.
- Each tap switches to the other animation and plays it, so taps alternate: open, close, open …
- After playing, `THUMBNAIL` holds that animation's end state: the open door on the picture, or the closed door.
- The tap area is the animation's box, which covers the door and the space to its left where it swings open. The door is never hidden, so it can always be tapped.
- Opening has 7 frames (closed to 104°) and closing 5, all 40 ms each. Version 1.0.0 used one animation with a 12-second frame for the hold, and on the watch the whole animation played very slowly, so the frames now have equal durations.
- `tools/door.py` draws the door face (card colour, gold border, holly, the number in Mountains of Christmas), its plain back, and the hole behind it with the day's picture. Each frame maps the face (or the back, past 90°) onto the door's position in 3D with a perspective transform, hinged on the left edge and seen from the middle of the watch. The open door casts a soft shadow, and the cut in the board shows as a thin dark line.
- The number sits 24 px above the door's centre so the hands' hub covers less of it.

The documentation doesn't say whether a tap switches and then plays the new animation, or plays the current one and switches afterwards. The face assumes the first. If instead the door flashes open and closes on the first tap, swap the two `AnimatedImage` lines in `make_xml.py`.

**Memory.** Google's memory-footprint check counts every frame of every animation (width × height × 4 bytes), including all 24 days even though only one shows. Each day has 12 animation frames and 2 thumbnails: 212 × 212 × 4 × 14 × 24 ≈ 60 MB, under the 100 MB active-mode limit. The box size, frame list and timing are in `params.py`, and `door.py` prints the total. Check it before adding frames or making the door bigger.

## 4. Layers
From the back: `board.png` (the calendar, with the hour markers), the doors (today's on the canvas), the hour and minute hands with their shadows, the second hand (inside a `BooleanConfiguration`), and the holly cap.

The board is drawn sharp, blurred, and blended by distance from the centre: sharp around today's door and soft and slightly darker towards the edge, like a camera focused on one door. The neighbouring doors are fixed, so their numbers are blurred enough not to compete with today's.

Always-on: the board, door animation, hand shadows and second hand have an `AMBIENT` alpha of 0. `amb_markers.png` and the day's `amb_NN.png` (door outline and number in grey) have alpha 0 and an `AMBIENT` alpha of 255.

## 5. Scripts
| Script | Makes |
|---|---|
| `params.py` | sizes, door geometry, animation timing, colours, hand sizes |
| `pictures.py` | the 24 pictures, as flat shapes with outlines (`python3 -I pictures.py <dir> sheet.png` for a contact sheet). `PICTURES` lists them by day. |
| `door.py` | `door_NN_open.webp`, `door_NN_close.webp`, the `door_NN_closed.png` and `door_NN_opened.png` thumbnails, and `amb_NN.png` for every day (`--stills <dir>` saves every frame, `--days 23-24` limits the days) |
| `background.py` | `board.png`, `amb_markers.png` |
| `hands.py` | `hour.png`, `minute.png`, `second.png`, their shadows, `cap.png`, `generated/hands.json` |
| `make_xml.py` | `res/raw/watchface.xml`, `res/values/strings.xml` |
| `check_face.py` | the date check above, a check that taps alternate open and closed, and previews in `tools/generated/previews/`: `sheet.png`, `opening.png` (every frame, opening then closing), `doors.png` (every door open) |
| `build.py` | runs all of the above and writes `preview.png` (24 December, door half open) |

To change a picture, edit its function in `pictures.py` and rebuild. To change the order, reorder `PICTURES`.

## 6. Things to check on the watch
The simulator follows the documentation, but these can only be confirmed on a real watch:
- each new day's door starts closed even if the day before was left open (see the README for testing it by changing the watch's date)
- the door stays in whichever state you left it when the screen dims and wakes

If something fails, capture `logcat` as described in [docs/install-on-galaxy-watch.md](../../docs/install-on-galaxy-watch.md).
