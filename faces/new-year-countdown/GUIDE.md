# New Year Countdown: how it works

## 1. Why Watch Face Format, not a Kotlin service
Since January 2026 Wear OS installs only Watch Face Format (WFF) faces, which contain no code. Everything here is therefore images plus an XML scene that the watch's own renderer draws. WFF v1 already has what this face needs:

- `PartAnimatedImage` plays an animated WebP. Its `AnimationController` can start on `TAP` or `ON_VISIBLE`, and can repeat.
- Local-time data sources (`[DAY_OF_YEAR]`, `[SECONDS_IN_DAY]`, `[YEAR]` …) and integer arithmetic are enough to work out the countdown.

## 2. The countdown
The seconds left until midnight on 1 January are

```
R = (days in this year - [DAY_OF_YEAR] + 1) * 86400 - [SECONDS_IN_DAY]
```

Days in the year is `365 + leap`, where `leap` is built from `1 - round(clamp([YEAR] % 4, 0, 1))` and the same for 100 and 400. `round()` returns an integer in WFF, so `R` stays an exact integer with no division or floats.

Every digit is its own image, chosen by a `Condition`. The digit tests are integer ranges, so nothing is divided. For example, the tens digit of the hours is 1 when `R % 86400` is from 36000 up to (but not including) 72000. WFF draws every true `Compare`, so the tests in each `Condition` are mutually exclusive and cover every value, and there's no `Default`.

The rows switch on `R` and the day of the year:

| When | Time row | Countdown rows |
|---|---|---|
| 2 Jan to 31 Dec, more than 10 s left | the time | UNTIL 2027 · N DAYS / 1 DAY / NEW YEAR'S EVE · HH:MM:SS |
| last 10 seconds | a large 10 … 1 | as above |
| 1 January | the time | HAPPY NEW YEAR · 2027 |

## 3. The fireworks
`tools/fireworks.py` simulates every rocket, star and spark with drag and gravity, at six sub-steps per frame. Each sub-step is splatted into a floating-point light buffer, which gives motion blur for free. A tone curve burns bright cores to white, and three blur levels add the halo, glow and haze. The buffer becomes colour plus alpha (alpha is the brightest channel), so over the dark sky the watch shows the same additive light.

- 144 frames at 24 fps (6 seconds), 340 × 340 px, scaled up to the 450 px canvas. Google's memory-footprint check counts every frame (340 × 340 × 4 bytes × 144 ≈ 67 MB), under its 100 MB active-mode limit. The file is about 3.7 MB.
- The first and last frames are empty. Both fireworks elements use `beforePlaying`/`afterPlaying="FIRST_FRAME"` rather than `HIDE`, so they're invisible but still drawn, and the whole screen keeps answering taps.
- **On tap:** `play="TAP"`, played once.
- **At midnight:** a second copy inside a `Condition` that's true for the first 15 minutes of 1 January, with `play="ON_VISIBLE" repeat="TRUE"`.
- Both sit in a group that is hidden in always-on mode.

The show itself is the `SHOW` list in `fireworks.py`: burst time, position, kind (`peony`, `chrysanthemum`, `willow`, `ring`, `double`, `crackle`), colours and size. The random seed is in `params.py`.

## 4. Layers
From the back: `sky.png` (gradient and stars), the fireworks, `skyline.png` (so rockets rise from behind the buildings), the date, the time (a `ListConfiguration` for 12/24-hour, with the final-ten-seconds `Condition` inside each option; the 12-hour option adds AM/PM just right of the minutes, outside the centred row), then the countdown or the New Year's Day greeting.

## 5. Scripts
| Script | Makes |
|---|---|
| `params.py` | sizes, colours, row positions, fireworks settings |
| `background.py` | `sky.png`, `skyline.png` |
| `text_assets.py` | digits, words, weekdays and months, with a soft shadow; the 12h/24h option icons; `generated/text_layout.json` |
| `fireworks.py` | `fireworks.webp` (add `--stills <dir>` to save every frame as PNG) |
| `make_xml.py` | `res/raw/watchface.xml`, `res/values/strings.xml` |
| `check_countdown.py` | checks the date, time and countdown at about 9,000 moments, including every second around midnight in leap and non-leap years, and that each `Condition` has exactly one true `Compare` |
| `check_faces.py` | preview renders in `tools/generated/previews/` |
| `build.py` | runs all of the above and writes `preview.png` |

`tools/wff_sim.py` (shared) renders `PartAnimatedImage` too: pass `anim_frame=n` (and `tapped=True` for the tap animation) to see frame `n`. Its `draw=False` mode skips the pixels and only records what would be drawn, which keeps the countdown check fast.

## 6. Things to check on the watch
The simulator follows the documentation, but these points can only be confirmed on a real watch:
- tapping starts the show (the element is transparent until it plays)
- the midnight show starts by itself when the screen is on at midnight, and when you raise your wrist in the first 15 minutes
- `[SECONDS_IN_DAY]` and `[DAY_OF_YEAR]` follow local time, including the clocks changing

If something fails, capture `logcat` as described in [docs/install-on-galaxy-watch.md](../../docs/install-on-galaxy-watch.md).
