#!/usr/bin/env python3
"""Pictures of the Miata preset (1600x720, the ESP32-P4 board), written to media_p4/ (flashed with P4 builds):

  miata_road.bin   the background of the Road screen: the faces of the speedometer and the tachometer (chrome
                   rings, ticks, numbers, the amber and red bands of the tach), the captions and the marks of the
                   fuel and coolant tracks. The dials of that screen draw only their pointers and numbers on it
                   ("draw_scale": false), which is far cheaper than drawing the scales live.
  miata_yellow.bin the middle of the "yellow tach" screen (668x668, placed with the screen's bg_x / bg_y): the yellow
                   face of the rev counter, its ticks, numbers and red band, the gear window, the hub.
  miata_ring.bin   the middle of the "ring" screen (640x640, placed): the metal ring, the face, ticks and numbers.
                   Both are only as big as the instrument (the rest of those screens is black): a full screen picture
                   is 2.3 MB of the media partition, these are 0.9 and 0.8 MB.
  tt_*.bin         telltales for the lamp widgets, lifted from the cluster artwork of the p4_production_test
                   project (tools/art/p4_cluster_source.png), each made a single colour with an alpha channel:
                   turn arrows, low / high beam, brake, check engine, charge, fuel, coolant, oil pressure.

Geometry and palette: tools/miata_geometry.py (shared with tools/mk_default_layout.py, which places the live
widgets). Fonts: Michroma and Jura (the families the dash shows its numbers in), Barlow Condensed and Saira, all
in tools/art/fonts (OFL).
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


def disc(size, cx, cy, r):
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    return np.hypot(xx - cx, yy - cy), yy, xx


def paint(img, mask, rgb):
    """Fill the pixels of mask with rgb (an array of the image's shape, or a colour)."""
    a = np.asarray(img).copy()
    a[mask] = (rgb[mask] if isinstance(rgb, np.ndarray) else np.array(rgb)).astype(np.uint8)
    img.paste(Image.fromarray(a))


def gradient(t, stops):
    """Colours of t (0..1) along stops [(offset, (r, g, b)), ...]."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    for (o0, c0), (o1, c1) in zip(stops, stops[1:]):
        m = (t >= o0) & (t <= o1)
        k = ((t - o0) / max(o1 - o0, 1e-6))[..., None]
        out[m] = (np.array(c0) * (1 - k) + np.array(c1) * k)[m]
    return out


def ticks_at(d, cx, cy, r, a0, sweep, n, style):
    for i in range(n + 1):
        st = style(i)
        if not st:
            continue
        ln, wd, col = st
        a = a0 + sweep * i / n
        d.line([pt(cx, cy, r, a), pt(cx, cy, r - ln * SS, a)], fill=col, width=round(wd * SS))


def crop(img, box):
    x, y, w, h = box
    return img.resize((G.W, G.H), Image.LANCZOS).crop((x, y, x + w, y + h))


def yellow_background():
    img = Image.new("RGB", (G.W * SS, G.H * SS), (0, 0, 0))
    cx, cy, r = G.YT_C[0] * SS, G.YT_C[1] * SS, G.YT_R * SS
    dist, yy, _ = disc(img.size, cx, cy, 1)
    d = ImageDraw.Draw(img)
    cut = G.YT_CUT * SS
    d.ellipse([cx - cut, cy - cut, cx + cut, cy + cut], outline=G.YT_EDGE, width=2 * SS)
    # chrome rim: light on top, dark at the bottom
    rim = dist <= r + 12 * SS
    t = ((yy - (cy - r)) / (2 * r))
    paint(img, rim, gradient(t, [(0, (154, 161, 170)), (0.5, (48, 52, 58)), (1, (11, 12, 14))]))
    paint(img, dist <= r + 3 * SS, (10, 10, 10))
    face = dist <= r
    paint(img, face, gradient(dist / r, [(0, G.YT_YELLOW_IN), (0.75, (246, 195, 0)), (1, G.YT_YELLOW_OUT)]))
    d = ImageDraw.Draw(img)
    ang = lambda v: G.YT_START + G.YT_SWEEP * v / G.RPM_MAX
    rr = r - 12 * SS
    d.arc([cx - rr - 10 * SS, cy - rr - 10 * SS, cx + rr + 10 * SS, cy + rr + 10 * SS], ang(G.REDLINE), ang(G.RPM_MAX),
          fill=G.YT_RED, width=20 * SS)
    ticks_at(d, cx, cy, r - 6 * SS, G.YT_START, G.YT_SWEEP, 40,
             lambda i: (34, 6, (17, 17, 17)) if i % 5 == 0 else (16, 3, (34, 34, 34)))
    fnum = font("BarlowCondensed-Bold.ttf", 70)
    for k in range(9):
        text_c(d, pt(cx, cy, r - 78 * SS, G.YT_START + G.YT_SWEEP * k / 8), str(k), fnum, (12, 12, 12))
    text_c(d, (cx, cy - 108 * SS), "x1000 r/min", font("BarlowCondensed-SemiBold.ttf", 22), (58, 47, 0))
    gx, gy, gw, gh = (v * SS for v in G.YT_GEAR)
    d.rounded_rectangle([gx, gy, gx + gw, gy + gh], radius=14 * SS, fill=(11, 11, 11), outline=(43, 43, 43), width=3 * SS)
    h = G.YT_HUB * SS
    d.ellipse([cx - h, cy - h, cx + h, cy + h], fill=(17, 17, 17), outline=(51, 51, 51), width=3 * SS)
    d.ellipse([cx - 10 * SS, cy - 10 * SS, cx + 10 * SS, cy + 10 * SS], fill=G.YT_RED)
    return crop(img, G.YT_BOX)


def ring_background():
    img = Image.new("RGB", (G.W * SS, G.H * SS), (0, 0, 0))
    cx, cy = G.RG_C[0] * SS, G.RG_C[1] * SS
    ro, ri = G.RG_RO * SS, G.RG_RI * SS
    dist, yy, xx = disc(img.size, cx, cy, 1)
    # the machined ring: a metal gradient running a little off vertical, so it catches the light at the top left
    t = ((xx - (cx - ro)) * 0.3 + (yy - (cy - ro))) / (2 * ro * 1.3)
    paint(img, dist <= ro, gradient(t, [(0, (233, 237, 241)), (0.18, (141, 148, 156)), (0.42, (60, 65, 72)),
                                         (0.55, (185, 192, 200)), (0.75, (74, 80, 88)), (1, (22, 25, 28))]))
    d = ImageDraw.Draw(img)
    hr = ro - 5 * SS
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], outline=(120, 124, 128), width=round(1.5 * SS))
    paint(img, dist <= ri + 6 * SS, gradient((yy - (cy - ri)) / (2 * ri), [(0, (42, 46, 51)), (1, (12, 13, 15))]))
    paint(img, dist <= ri, gradient(dist / ri, [(0, (13, 16, 20)), (1, (5, 6, 8))]))
    d = ImageDraw.Draw(img)
    white, mid, minor = (242, 244, 246), (137, 148, 160), (61, 69, 79)
    red, red_dim = G.RG_RED, (138, 37, 32)
    def st(i):
        hot = i >= 70
        if i % 10 == 0:
            return 22, 3, red if hot else white
        if i % 5 == 0:
            return 13, 2, red if hot else mid
        return 7, 1.2, red_dim if hot else minor
    ticks_at(d, cx, cy, ri - 14 * SS, G.RG_START, G.RG_SWEEP, 80, st)
    fnum = font("Saira[wdth,wght].ttf", 40, b"Light")
    for k in range(9):
        text_c(d, pt(cx, cy, ri - 62 * SS, G.RG_START + G.RG_SWEEP * k / 8), str(k), fnum, red if k >= 7 else white)
    fcap = font("Saira[wdth,wght].ttf", 17, b"Regular")
    text_c(d, (cx, cy + 186 * SS), "K M / H", fcap, (109, 120, 132))
    text_c(d, (cx, cy + 220 * SS), "x 1 0 0 0   r / m i n", fcap, (109, 120, 132))
    return crop(img, G.RG_BOX)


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
    for name, fn in (("miata_yellow", yellow_background), ("miata_ring", ring_background)):
        im = fn()
        n = write_bin(os.path.join(OUT, name + ".bin"), im)
        im.save(os.path.join(ART, name + "_preview.png"))
        print("media_p4/%s.bin: %dx%d RGB565, %d bytes" % (name, im.width, im.height, n))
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
