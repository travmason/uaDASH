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
