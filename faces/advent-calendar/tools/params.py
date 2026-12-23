"""Shared constants for the Advent Calendar watch face."""
CANVAS = 450            # WFF canvas size
CENTER = CANVAS // 2
SS = 4                  # artwork is drawn at 4x and scaled down for clean edges

# Today's door, in canvas pixels, centred on the dial. It's hinged on its left edge.
DOOR_W, DOOR_H = 150, 176
DOOR_X, DOOR_Y = CENTER - DOOR_W // 2, CENTER - DOOR_H // 2
NUMBER_RAISE = 24       # the number sits this far above the door's centre, clear of the hands' hub
PIC_INSET = 8           # the picture behind the door sits this far inside the opening

# The door animations (animated WebPs, two per day). The opened door swings out to the
# left of the opening and grows a little in perspective, so the animation's box is
# bigger than the door. Google's memory-footprint check counts every frame as
# width x height x 4 bytes, summed over all 48 animations and their thumbnails, against
# a 100 MB limit.
OPEN_DEG = 104          # how far the door swings open
EYE = 1000              # viewer distance in canvas px, for the perspective
ANIM_PAD_L, ANIM_PAD_R, ANIM_PAD_Y = 58, 4, 18
ANIM_X, ANIM_Y = DOOR_X - ANIM_PAD_L, DOOR_Y - ANIM_PAD_Y
ANIM_W, ANIM_H = DOOR_W + ANIM_PAD_L + ANIM_PAD_R, DOOR_H + 2 * ANIM_PAD_Y
# Each door has two animations: opening (closed -> open) and closing (open -> closed).
# Each tap switches to the other one. Every frame shows for T_FRAME ms.
OPEN_STEPS = [0.0, 0.14, 0.33, 0.54, 0.74, 0.90, 1.0]   # fraction of OPEN_DEG, per frame
CLOSE_STEPS = [1.0, 0.80, 0.54, 0.26, 0.0]
T_FRAME = 40

# Door colours, cycling through the days: (card, darker edge, border line)
DOOR_STYLES = [
    ((178, 34, 42), (120, 18, 26), (236, 196, 110)),    # red
    ((28, 102, 62), (16, 66, 40), (236, 206, 128)),     # green
    ((30, 52, 102), (18, 32, 70), (222, 200, 140)),     # midnight blue
    ((128, 24, 54), (84, 14, 34), (236, 192, 120)),     # berry
]
GOLD = (240, 196, 92)
GOLD_DARK = (150, 100, 30)
CREAM = (250, 240, 218)

# Hands, in canvas px from the centre
HOUR_LEN, HOUR_TAIL, HOUR_W = 112, 20, 14
MIN_LEN, MIN_TAIL, MIN_W = 172, 24, 10
SEC_LEN, SEC_TAIL, SEC_W = 186, 44, 3
SHADOW_OFFSET = (3, 5)

SEED = 1224

# The picker preview shows 24 December with the door part-way open (this opening frame)
PREVIEW_FRAME = 4
