#!/usr/bin/env python3
"""Pictures of the Miata preset (1600x720, the ESP32-P4 board), written to media_p4/ (flashed with P4 builds):

  miata_road.bin   the background of the Road screen: the faces of the speedometer and the tachometer (chrome
                   rings, ticks, numbers, the amber and red bands of the tach), the captions and the marks of the
                   fuel and coolant tracks. The dials of that screen draw only their pointers and numbers on it
                   ("draw_scale": false), which is far cheaper than drawing the scales live.
  tt_*.bin         telltales for the lamp widgets, lifted from the cluster artwork of the p4_production_test
                   project (tools/art/p4_cluster_source.png), each made a single colour with an alpha channel:
                   turn arrows, low / high beam, brake, check engine, charge, fuel, coolant, oil pressure.

Geometry and palette: tools/miata_geometry.py (shared with tools/mk_default_layout.py, which places the live
widgets). Fonts: Michroma and Jura (tools/art/fonts, OFL), the families the dash shows its numbers in.
Needs Pillow and numpy.   python tools/mk_miata_assets.py
"""
import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import miata_geometry as G  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "tools", "art")
OUT = os.path.join(ROOT, "media_p4")
FONTS = os.path.join(ART, "fonts")
SS = 2  # supersampling of the background


def font(name, px, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), px * SS)
    if weight:
        f.set_variation_by_name(weight)
    return f


def write_bin(path, img):
    """LVGL .bin: RGB565 for an opaque picture, ARGB8888 (B, G, R, A) with alpha (www/lvbin.js documents it)."""
    w, h = img.size
    a = np.asarray(img)
    if img.mode == "RGBA":
        hdr = struct.pack("<BBHHHHH", 0x19, 0x10, 0, w, h, w * 4, 0)
        data = a[:, :, [2, 1, 0, 3]].astype(np.uint8).tobytes()
    else:
        hdr = struct.pack("<BBHHHHH", 0x19, 0x12, 0, w, h, w * 2, 0)
        a = a.astype(np.uint16)
        data = (((a[:, :, 0] & 0xF8) << 8) | ((a[:, :, 1] & 0xFC) << 3) | (a[:, :, 2] >> 3)).astype("<u2").tobytes()
    with open(path, "wb") as f:
        f.write(hdr + data)
    return len(hdr) + len(data)


# ---- the Road background ------------------------------------------------------------------------------------
def pt(cx, cy, r, ang):
    return cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))


def text_c(d, xy, s, f, fill):
    d.text(xy, s, font=f, fill=fill, anchor="mm")


def dial_face(img, d, centre, top, major, minor_per_major, label_of, bands, captions):
    cx, cy = centre[0] * SS, centre[1] * SS
    r = G.R * SS
    # the face: a radial gradient inside the ring
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    dist = np.hypot(xx - cx, yy - cy) / r
    inside = dist < 1.0
    t = np.clip(dist, 0, 1)[..., None]
    face = (np.array(G.FACE_IN) * (1 - t) + np.array(G.FACE_OUT) * t)
    arr = np.asarray(img).copy()
    arr[inside] = face[inside].astype(np.uint8)
    img.paste(Image.fromarray(arr))
    d = ImageDraw.Draw(img)
    # chrome ring: light on top, dark at the bottom (a nod to the NA's chrome gauge rings)
    for i in range(7 * SS):
        k = i / (7 * SS)
        for half, col in ((0, G.RING_HI), (1, G.RING_LO)):
            c = tuple(int(col[j] * (1 - 0.5 * k)) for j in range(3))
            rr = r + 6 * SS - i
            d.arc([cx - rr, cy - rr, cx + rr, cy + rr], 180 + 180 * half, 360 + 180 * half, fill=c, width=1)
    # coloured bands on the outer edge of the scale
    for v0, v1, col, wd in bands:
        a0 = G.START + G.SWEEP * v0 / top
        a1 = G.START + G.SWEEP * v1 / top
        rr = r - 4 * SS
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], a0, a1, fill=col, width=wd * SS)
    # ticks and numbers
    n = major * minor_per_major
    fnum = font("Jura[wght].ttf", 44, b"Bold")
    for i in range(n + 1):
        ang = G.START + G.SWEEP * i / n
        is_major = i % minor_per_major == 0
        half = minor_per_major % 2 == 0 and i % (minor_per_major // 2) == 0
        ln = 26 if is_major else (17 if half else 11)
        wd = 6 if is_major else 3
        col = G.WHITE if is_major else G.MINOR
        p0 = pt(cx, cy, r - 6 * SS, ang)
        p1 = pt(cx, cy, r - (6 + ln) * SS, ang)
        d.line([p0, p1], fill=col, width=wd * SS)
        if is_major:
            text_c(d, pt(cx, cy, r - 72 * SS, ang), label_of(i // minor_per_major), fnum, G.WHITE)
    for s, dy, px, col in captions:
        text_c(d, (cx, cy + dy * SS), s, font("Jura[wght].ttf", px, b"SemiBold"), col)


def track_marks(d, centre, left, right):
    cx, cy = centre
    y = (cy + G.TRACK_DY + G.TRACK_H // 2) * SS
    f = font("Jura[wght].ttf", 24, b"Bold")
    text_c(d, ((cx - G.TRACK_W // 2 - 22) * SS, y), left, f, G.DIM)
    text_c(d, ((cx + G.TRACK_W // 2 + 22) * SS, y), right, f, G.DIM)


def road_background():
    img = Image.new("RGB", (G.W * SS, G.H * SS), G.BG)
    d = ImageDraw.Draw(img)
    dial_face(img, d, G.SPEEDO, G.SPEED_MAX, G.SPEED_MAX // 20, 2, lambda k: str(k * 20), [],
              [("km/h", 70, 26, G.DIM)])
    d = ImageDraw.Draw(img)
    dial_face(img, d, G.TACHO, G.RPM_MAX, G.RPM_MAX // 1000, 4, lambda k: str(k),
              [(G.SHIFT_RPM, G.REDLINE, G.AMBER, 10), (G.REDLINE, G.RPM_MAX, G.RED, 14)],
              [("x1000 r/min", -128, 22, G.DIM), ("GEAR", 84, 22, G.DIM)])
    d = ImageDraw.Draw(img)
    track_marks(d, G.SPEEDO, "E", "F")
    track_marks(d, G.TACHO, "C", "H")
    # hairlines framing the middle column
    for x in (G.COL_X0, G.COL_X1):
        d.line([(x * SS, 96 * SS), (x * SS, 690 * SS)], fill=(24, 28, 34), width=2 * SS)
    return img.resize((G.W, G.H), Image.LANCZOS)


# ---- telltales ----------------------------------------------------------------------------------------------
# (name, search window x0, x1, y0, y1 in the artwork, colour, mirror)
ICONS = [
    ("tt_turn_l", 650, 720, 85, 135, G.GREEN),
    ("tt_turn_r", 870, 940, 85, 135, G.GREEN),
    ("tt_low_beam", 760, 840, 85, 135, G.GREEN),
    ("tt_high_beam", 760, 840, 85, 135, G.BLUE),
    ("tt_brake", 692, 752, 575, 630, G.RED),
    ("tt_cel", 833, 895, 575, 630, G.AMBER),
    ("tt_charge", 908, 966, 575, 630, G.RED),
    ("tt_fuel", 330, 410, 555, 615, G.AMBER),
    ("tt_coolant", 1190, 1270, 555, 615, G.RED),
    ("tt_oil", 878, 930, 198, 232, G.RED),
]
ICON_SCALE = 1.4
ICON_SCALE_OF = {"tt_turn_l": 1.9, "tt_turn_r": 1.9}  # the turn arrows are the ones to see at a glance
LIT = 40  # pixels darker than this in every channel are background


def icon(src, x0, x1, y0, y1, colour, scale):
    crop = np.asarray(src.crop((x0, y0, x1, y1)).convert("RGB")).astype(np.float32)
    lum = crop.max(axis=2)
    ys, xs = np.nonzero(lum > LIT)
    crop = crop[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    lum = crop.max(axis=2)
    alpha = np.clip((lum - LIT) / max(1.0, lum.max() - LIT), 0, 1)
    a = Image.fromarray((alpha * 255).astype(np.uint8), "L")
    a = a.resize((round(a.width * scale), round(a.height * scale)), Image.LANCZOS)
    out = Image.new("RGBA", a.size, colour + (0,))
    out.putalpha(a)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    bg = road_background()
    n = write_bin(os.path.join(OUT, "miata_road.bin"), bg)
    bg.save(os.path.join(ART, "miata_road_preview.png"))
    print("media_p4/miata_road.bin: %dx%d RGB565, %d bytes" % (bg.width, bg.height, n))
    src = Image.open(os.path.join(ART, "p4_cluster_source.png"))
    sheet = Image.new("RGBA", (len(ICONS) * 80, 80), G.BG + (255,))
    for i, (name, x0, x1, y0, y1, col) in enumerate(ICONS):
        im = icon(src, x0, x1, y0, y1, col, ICON_SCALE_OF.get(name, ICON_SCALE))
        n = write_bin(os.path.join(OUT, name + ".bin"), im)
        sheet.alpha_composite(im, (i * 80 + (80 - im.width) // 2, (80 - im.height) // 2))
        print("media_p4/%s.bin: %dx%d ARGB8888, %d bytes" % (name, im.width, im.height, n))
    sheet.save(os.path.join(ART, "miata_icons_preview.png"))


if __name__ == "__main__":
    main()
