# Advent Calendar: how it works

## 1. Watch Face Format only
Wear OS installs only Watch Face Format (WFF) faces, which contain no code. So the door is an animated WebP that the watch's renderer plays when you tap it, and the choice of door is a `Condition` on the date. Everything is version 1 of the format.

## 2. Choosing today's door
One `Condition` has a `Compare` for each door, using the numeric `[MONTH]` and `[DAY]` with exact matches:

| Door | When |
|---|---|
| 1 | `[MONTH] < 12 \|\| ([MONTH] == 12 && [DAY] == 1)` |
| 2 to 23 | `[MONTH] == 12 && [DAY] == n` |
| 24 | `[MONTH] == 12 && [DAY] >= 24` |

WFF draws every true `Compare`, so these are mutually exclusive and cover every date, with no `Default`. `tools/check_face.py` checks every day of 2026 and of the leap year 2028, active and always-on, and fails if any `Condition` has other than one true `Compare` or the wrong door is drawn.

## 3. The door
Each door is a `PartAnimatedImage` with an `AnimationController`:

```xml
<AnimationController play="TAP" beforePlaying="FIRST_FRAME" afterPlaying="FIRST_FRAME" />
```

- Frame 0 is the closed door, so that's what you see before and after a tap. `FIRST_FRAME` (not `HIDE`) keeps the door drawn, so it can always be tapped.
- The tap area is the animation's box, which covers the door and the space to its left where it swings open.
- The animation has 13 frames: closed, 8 frames opening (to 104°), the open door, and 4 frames closing. WebP frames each have their own duration: 55 ms for the moving frames and 12 seconds for the open one. So the door is held open without storing extra frames.
- `tools/door.py` draws the door face (card colour, gold border, holly, the number in Mountains of Christmas), its plain back, and the hole behind it with the day's picture. Each frame maps the face (or the back, past 90°) onto the door's position in 3D with a perspective transform, hinged on the left edge and seen from the middle of the watch. The open door casts a soft shadow, and the cut in the board shows as a thin dark line.
- The number sits 24 px above the door's centre so the hands' hub covers less of it.

**Memory.** Google's memory-footprint check counts every frame of every animation (width × height × 4 bytes), including all 24 doors even though only one shows: 212 × 212 × 4 × 13 × 24 ≈ 56 MB, under the 100 MB active-mode limit. The box size, frame list and timing are in `params.py`, and `door.py` prints the total. Check it before adding frames or making the door bigger.

## 4. Layers
From the back: `board.png` (the calendar, with the hour markers), today's door, the hour and minute hands with their shadows, the second hand (inside a `BooleanConfiguration`), and the holly cap.

The board is drawn sharp, blurred, and blended by distance from the centre: sharp around today's door and soft and slightly darker towards the edge, like a camera focused on one door. The neighbouring doors are fixed, so their numbers are blurred enough not to compete with today's.

Always-on: the board, door animation, hand shadows and second hand have an `AMBIENT` alpha of 0. `amb_markers.png` and the day's `amb_NN.png` (door outline and number in grey) have alpha 0 and an `AMBIENT` alpha of 255.

## 5. Scripts
| Script | Makes |
|---|---|
| `params.py` | sizes, door geometry, animation timing, colours, hand sizes |
| `pictures.py` | the 24 pictures, as flat shapes with outlines (`python3 -I pictures.py <dir> sheet.png` for a contact sheet). `PICTURES` lists them by day. |
| `door.py` | `door_NN.webp` and `amb_NN.png` for every day (`--stills <dir>` saves every frame, `--days 23-24` limits the days) |
| `background.py` | `board.png`, `amb_markers.png` |
| `hands.py` | `hour.png`, `minute.png`, `second.png`, their shadows, `cap.png`, `generated/hands.json` |
| `make_xml.py` | `res/raw/watchface.xml`, `res/values/strings.xml` |
| `check_face.py` | the date check above, and previews in `tools/generated/previews/`: `sheet.png`, `opening.png` (every frame), `doors.png` (every door open) |
| `build.py` | runs all of the above and writes `preview.png` (24 December, door half open) |

To change a picture, edit its function in `pictures.py` and rebuild. To change the order, reorder `PICTURES`.

## 6. Things to check on the watch
The simulator follows the documentation, but these can only be confirmed on a real watch:
- tapping the door plays the animation, and tapping again replays it
- the open frame really is held for 12 seconds (per-frame WebP durations)
- the door changes at midnight

If something fails, capture `logcat` as described in [docs/install-on-galaxy-watch.md](../../docs/install-on-galaxy-watch.md).
