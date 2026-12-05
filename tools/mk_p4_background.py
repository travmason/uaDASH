#!/usr/bin/env python3
"""Makes media_p4/p4_cluster.bin, the background picture of the 1600x720 cluster screen (the ESP32-P4 board),
from the cluster artwork of the p4_production_test project (tools/art/p4_cluster_source.png).

The picture carries everything that does not move - the dial faces with their ticks, numbers and the red line, the
frame of the middle column, the fuel and temperature tracks and their captions - so the dials of that screen are set
to "draw_scale": false and draw only their needles and numbers (tools/mk_default_layout.py, screens_wide).

Changes to the artwork:
  - the telltales are dimmed to their unlit state, as make_assets.py of the original did (there are no lamp signals
    to light them yet);
  - the captions of the middle column (TRIP / TOTAL / TURBO and their units) and the "psi" over the oil can are
    cleared: the readouts there are boost / AFR / battery tiles with their own captions, oil pressure is in bar.

Output: a LVGL .bin, RGB565, 1600x720 (2.3 MB), the format the dash reads from its media partition (www/lvbin.js
documents the header). Needs Pillow.   python tools/mk_p4_background.py
"""
import os
import struct

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "art", "p4_cluster_source.png")
OUT = os.path.join(ROOT, "media_p4", "p4_cluster.bin")

UNLIT = 0.10  # brightness kept by an unlit telltale (make_assets.py)

# Telltale search windows (x0, x1, y0, y1), from make_assets.py
TELLTALES = [
    (650, 720, 85, 135), (760, 840, 85, 135), (870, 940, 85, 135),                      # turn left, headlight, turn right
    (625, 680, 575, 630), (692, 752, 575, 630), (765, 822, 575, 630), (833, 895, 575, 630), (908, 966, 575, 630),
]

# Captions cleared to black (x0, x1, y0, y1), measured from the artwork; 3 px of margin is added.
CLEAR = [
    (776, 821, 195, 209), (787, 811, 261, 275),   # TRIP, km
    (769, 831, 309, 322), (787, 811, 372, 386),   # TOTAL, km
    (766, 832, 434, 447), (787, 811, 497, 516),   # TURBO, psi
    (895, 920, 172, 191),                         # psi over the oil can
]
PAD = 3


def main():
    im = Image.open(SRC).convert("RGB")
    assert im.size == (1600, 720), im.size
    px = im.load()
    for x0, x1, y0, y1 in TELLTALES:
        for y in range(y0, y1):
            for x in range(x0, x1):
                r, g, b = px[x, y]
                if max(r, g, b) > 26:
                    px[x, y] = (int(r * UNLIT), int(g * UNLIT), int(b * UNLIT))
    for x0, x1, y0, y1 in CLEAR:
        for y in range(y0 - PAD, y1 + PAD + 1):
            for x in range(x0 - PAD, x1 + PAD + 1):
                px[x, y] = (0, 0, 0)

    w, h = im.size
    out = bytearray(struct.pack("<BBHHHHH", 0x19, 0x12, 0, w, h, w * 2, 0))  # magic, RGB565, flags, w, h, stride
    for r, g, b in (im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()):
        out += struct.pack("<H", ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(out)
    im.save(os.path.join(ROOT, "tools", "art", "p4_cluster_preview.png"))
    print("%s: %dx%d RGB565, %d bytes" % (os.path.relpath(OUT, ROOT), w, h, len(out)))


if __name__ == "__main__":
    main()
