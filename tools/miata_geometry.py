"""Shared geometry and palette of the Miata preset (1600x720): used by tools/mk_miata_assets.py, which renders the
static parts into pictures, and by tools/mk_default_layout.py, which places the live widgets over them. Change a
number here and run both."""

W, H = 1600, 720

# The two dials of the Road screen. 260 degrees of sweep from the lower left (LVGL angles: 0 = 3 o'clock,
# clockwise), so the bottom 100 degrees stay free for the fuel / coolant tracks.
R = 300
SPEEDO = (330, 380)
TACHO = (1270, 380)
START, SWEEP = 140, 260

SPEED_MAX = 200          # km/h
RPM_MAX = 8000
SHIFT_RPM = 6300         # amber from here (the shift lights, the tach face)
REDLINE = 7000           # red from here; the rev limiter flashes the shift lights

# Pointer needles riding the scale (the numbers in the middle are left alone)
NEEDLE_START = 200
NEEDLE_MARGIN = 8

# The tracks in the bottom gap of the dials (fuel under the speedometer, coolant under the tach)
TRACK_W, TRACK_H, TRACK_DY = 200, 20, 196

# The middle column between the dials
COL_X0, COL_X1 = 650, 950

# Palette
BG = (5, 6, 7)
FACE_IN = (14, 17, 21)
FACE_OUT = (7, 9, 11)
RING_HI = (72, 78, 88)
RING_LO = (20, 23, 27)
WHITE = (242, 242, 242)
MINOR = (120, 128, 138)
DIM = (139, 151, 166)
NEEDLE = (255, 90, 31)        # the orange-red of the NA's needles
AMBER = (255, 176, 0)
RED = (227, 38, 27)
GREEN = (52, 208, 88)
BLUE = (47, 123, 255)


def hexc(c):
    return "#%02x%02x%02x" % c


# ---- "Yellow tach": the big yellow rev counter in the middle, two panels of readouts beside it -------------
YT_C = (800, 372)
YT_R = 290                        # the yellow face
YT_START, YT_SWEEP = 125, 290     # 0 at about 7 o'clock, 8 at about 5 o'clock
YT_CUT = 330                      # the black surround: the side panels stay outside it
YT_BOX = (466, 38, 668, 668)      # the picture (x, y, w, h): only the tach, the rest of the screen is black
YT_GEAR = (730, 472, 140, 136)    # the gear window (x, y, w, h)
YT_HUB = 34                       # the hub; the needle starts at its edge
YT_YELLOW_IN, YT_YELLOW_OUT = (255, 216, 58), (217, 166, 0)
YT_RED = (208, 2, 27)
YT_PANEL, YT_EDGE = (11, 15, 20), (42, 48, 56)

# ---- "Ring": one metal ring around a digital rev counter with a light for a needle ---------------------------
RG_C = (800, 372)
RG_RO, RG_RI = 300, 258           # outer edge of the ring, edge of the face
RG_START, RG_SWEEP = 150, 240     # 0 at 8 o'clock, 8 at 4 o'clock
RG_BOX = (480, 62, 640, 640)      # the picture (x, y, w, h)
RG_LIGHT = (255, 174, 66)         # the needle of light
RG_RED = (255, 59, 48)
