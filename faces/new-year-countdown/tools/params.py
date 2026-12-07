"""Shared constants for the New Year Countdown watch face."""
CANVAS = 450            # WFF canvas size
CENTER = CANVAS // 2

# Fireworks animation (animated WebP, scaled up to fill the canvas on the watch).
# Google's memory-footprint check counts every frame as width x height x 4 bytes and
# allows 100 MB in active mode: 340 x 340 x 4 x 144 frames is about 67 MB.
FW_SIZE = 340
FW_FPS = 24
FW_FRAMES = 144         # 6 seconds
FW_SEED = 2027

# Midnight show: the fireworks play on repeat for this long after midnight on 1 January.
MIDNIGHT_SHOW_S = 15 * 60

# Text: (font size px, colour, extra letter spacing px) for each digit set
WARM_WHITE = (255, 247, 230)
SILVER = (212, 220, 238)
GOLD = (244, 204, 124)
SETS = {
    "date": (25, SILVER, 1.5),
    "time": (112, WARM_WHITE, 0),
    "label": (21, GOLD, 2.5),
    "days": (33, GOLD, 1.0),
    "hms": (56, WARM_WHITE, 0),
    "giant": (136, GOLD, 0),
}
DAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]          # DAY_OF_WEEK 1..7
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
# drawable: (text, digit set whose size and colour it uses)
WORDS = {
    "w_until": ("UNTIL", "label"),
    "w_days": ("DAYS", "days"),
    "w_day": ("DAY", "days"),
    "w_eve": ("NEW YEAR’S EVE", "days"),
    "w_happy": ("HAPPY NEW YEAR", "days"),
    "w_am": ("AM", "label"),
    "w_pm": ("PM", "label"),
}
# Icons for the Clock options in Customise: drawable -> text
OPTION_ICONS = {"opt_clock_12": "12h", "opt_clock_24": "24h"}
ICON_SIZE = 96

# Vertical centres of the rows (canvas px)
ROW_DATE = 92
ROW_TIME = 162
ROW_LABEL = 232
ROW_DAYS = 264
ROW_HMS = 308
ROW_GIANT = 164
SKYLINE_TOP = 352       # tallest building
PREVIEW_FRAME = 66          # fireworks frame shown in the picker preview
