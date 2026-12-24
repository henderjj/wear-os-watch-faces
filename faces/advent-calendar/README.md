# Advent Calendar

An analogue watch face that looks like a real advent calendar, zoomed in on today's door. Tap the door and it swings open to show a small Christmas picture. It stays open until you tap it again to close it. The hands are red-and-white candy-cane sticks, with a gold second hand carrying a little red bauble.

![The face at key moments](images/moments.png)

- **Version:** 1.2.0 (versionCode 3)
- **Package:** `io.github.henderjj.watchface.adventcalendar`
- **Watch Face Format:** version 1, so it runs on Wear OS 4 and later. Built for the Galaxy Watch 6.

**[GUIDE.md](GUIDE.md)** explains how the face works and how to change and rebuild it.

## Install
Open this folder (`faces/advent-calendar`) in Android Studio, then follow [docs/install-on-galaxy-watch.md](../../docs/install-on-galaxy-watch.md).

## What you'll see
- **Today's door** in the middle, numbered in gold. The doors around it are part of the same calendar, painted over a snowy village at night, and they're softly out of focus so today's door stands out.
- **Which door:** door 1 on 1 December, door 2 on the 2nd, and so on to door 24 on Christmas Eve. Door 24 stays up until New Year's Eve, and from January to November the face shows door 1, waiting for December.
- **Tap the door** to open it. It swings open on its left hinge in about a quarter of a second and stays open on the picture. Tap it again to close it. Each new day's door starts closed, so a single tap opens it.
- **Hour markers:** small gold baubles, with a red one at 12.
- **Always-on display:** black, with grey hour dots, the outline of today's door with its number, and the hands. The calendar and the second hand are off to save battery.

Every day has its own picture, and none of them are religious: a snowflake, a bauble, a candy cane, a stocking, mittens, a gingerbread man, holly, a snowman, a present, hot chocolate, bells, a toy soldier, a Santa hat, a robin, a wreath, a snow globe, a teddy bear, a penguin, a cracker, a gingerbread house, a sledge, a reindeer, a drum and, on Christmas Eve, a decorated tree with presents.

![Every door, open](images/doors.png)

## Customising it
Long-press the face and tap **Customise**, or use the Galaxy Wearable app on your phone.

| Setting | Options |
|---|---|
| Second hand | On (default) or off. |

## Testing the change of day
You don't have to wait for midnight. On the watch:
1. Open today's door with a tap and leave it open.
2. Go to **Settings > General > Date and time**, turn off **Automatic date and time**, and set a date that shows a different door. From 1 to 23 December that's the next day. From 24 to 31 December door 24 stays up, so go back a day to 23 December instead.
3. Go back to the face. That date's door should be closed, and one tap should open it.
4. Turn **Automatic date and time** back on.

The next real change of door is at midnight on 1 January, from door 24 back to door 1.

## Rebuild after changing something
From this folder, run:
```bash
pip install -r ../../tools/requirements.txt
python tools/build.py
python ../../tools/validate_wff.py watchface/src/main/res/raw/watchface.xml --version 1
```
The build takes about two minutes. Then increase `versionCode` in `watchface/build.gradle.kts` and install.

## Version history
- **1.2.0** (versionCode 3): each new day's door starts closed. Before, the open or closed state carried over at midnight, so the new door could appear already open and need two taps.
- **1.1.0** (versionCode 2): tapping now toggles the door: it stays open until the next tap closes it. The door opens and closes faster (40 ms a frame, with even timing).
- **1.0.0** (versionCode 1): first release. Today's door with a tap-to-open animation and 24 pictures, candy-cane hands, second hand setting.

## Credits
- Door numbers: Mountains of Christmas by Font Diner (Tart Workshop), Apache License 2.0, from the [Fontsource](https://fontsource.org) package of the Google Fonts release. The font is in `inputs/`; the face itself contains only pre-rendered images.
- Pictures, calendar, door and hands: drawn by the scripts in `tools/`.
- Gradle setup and wrapper: Google's Wear OS Watch Face Format samples (Apache License 2.0).
