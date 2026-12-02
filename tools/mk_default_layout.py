#!/usr/bin/env python3
"""Generates common/config/layout_default.h (the layouts used until a saved one exists: 800x480 for the S3 boards,
1600x720 for the ESP32-P4 board) and adds the "boost" entry to the CAN preset in common/config/can_map_default.h.

The layout is described here, in one place, with the palette and the helpers; the header is generated. Run it after
changing the design:   python tools/mk_default_layout.py

The limits of the firmware are checked here as well (14 live widgets and 2 dials on a screen, 16 signals).
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYOUT_H = os.path.join(ROOT, "common", "config", "layout_default.h")
CAN_H = os.path.join(ROOT, "common", "config", "can_map_default.h")

# ---- palette ---------------------------------------------------------------------------------------
BG = "#000000"
PANEL = "#15191e"       # the background of a tile
EDGE = "#2b323b"        # its border
TEXT = "#f4f6f8"        # the numbers
DIM = "#8b97a6"         # titles and units
RED = "#ff2a2a"
AMBER = "#ffb000"
# style B
B_PANEL = "#05080c"
B_EDGE = "#00cfe8"
B_TEXT = "#d8faff"
B_DIM = "#4fb3c4"
B_BEZEL = "#0a3a44"
B_TICK = "#aef3ff"
# the accent bar of a tile says what group the signal is from
ACC_NEUTRAL = "#d5dbe3"   # speed, rpm
ACC_TEMP = "#2f9bff"      # temperatures
ACC_PRESS = "#ff9f1a"     # pressures, boost
ACC_ELEC = "#3ddc84"      # battery, fuel level
ACC_MIX = "#b36bff"       # mixture


def zone(a, b, color, fill=True):
    """fill: a tile with "zone_bg" paints its panel with this zone; False - only the number takes the colour"""
    z = {"from": a, "to": b, "color": color}
    if not fill:
        z["fill"] = False
    return z


ATM = 101.325
# kPa signals with a "pressure" kind show in the units of the settings (units.h)
# Warnings (amber) colour the number, limits (red) fill the panel of a tile.
SIGNALS = [
    dict(name="rpm", title="RPM", unit="rpm", min=0, max=8000, decimals=0,
         zones=[zone(6000, 6500, AMBER, False), zone(6500, 8000, RED)]),
    dict(name="speed", title="SPEED", unit="km/h", min=0, max=240, decimals=0),
    dict(name="map", title="MAP", unit="kPa", pressure="abs", min=0, max=250, decimals=0),
    # the same MAP shown against the atmosphere; the range starts at -1 bar so that the dial labels are round numbers
    dict(name="boost", title="BOOST", unit="bar", pressure="boost", min=round(ATM - 100, 3), max=round(ATM + 150, 3),
         decimals=2, zones=[zone(round(ATM + 100, 3), round(ATM + 130, 3), AMBER, False), zone(round(ATM + 130, 3), round(ATM + 150, 3), RED)]),
    dict(name="coolant", title="COOLANT", unit="°C", min=0, max=140, decimals=0,
         zones=[zone(95, 102, AMBER, False), zone(102, 140, RED)]),
    dict(name="oil_press", title="OIL PRESS", unit="kPa", min=0, max=600, decimals=0,
         zones=[zone(0, 100, RED), zone(100, 180, AMBER, False)]),
    dict(name="oil_temp", title="OIL TEMP", unit="°C", min=0, max=160, decimals=0,
         zones=[zone(100, 110, AMBER, False), zone(110, 160, RED)]),
    dict(name="iat", title="INTAKE", unit="°C", min=-40, max=120, decimals=0,
         zones=[zone(45, 60, AMBER, False), zone(60, 120, RED)]),
    dict(name="fuel_press", title="FUEL PRESS", unit="kPa", min=0, max=600, decimals=0,
         zones=[zone(0, 200, RED), zone(200, 250, AMBER, False)]),
    dict(name="afr", title="AFR", unit="", min=10, max=20, decimals=1,
         zones=[zone(10, 11, AMBER, False), zone(15.5, 20, RED)]),
    dict(name="vbat", title="BATTERY", unit="V", min=8, max=16, decimals=1,
         zones=[zone(8, 11.5, RED), zone(11.5, 12.4, AMBER, False), zone(15, 16, RED)]),
    dict(name="fuel_level", title="FUEL", unit="%", min=0, max=100, decimals=0,
         zones=[zone(0, 10, RED), zone(10, 20, AMBER, False)]),
]

BAR_UNIT = dict(unit="bar", div=100, decimals=1)   # kPa pressures of the sensors in bar


# Style A (graphite, Orbitron): the panel is filled by a red zone, the amber one colours the number;
# the accent bar says what group the signal is from, on the outer edge of its column.
def tile_a(x, y, w, h, signal, accent, side, **extra):
    t = dict(type="tile", x=x, y=y, w=w, h=h, signal=signal, font="orbitron_36", color=TEXT, bg_color=PANEL,
             border_w=1, border_color=EDGE, radius=10, accent=side, accent_w=5, accent_color=accent,
             title_color=DIM, unit_color=DIM, zone_color=True, zone_bg=True)
    t.update(extra)
    return t


# Style B (neon HUD, Michroma and Jura): a cyan outline, the zone colours the number and the border.
def tile_b(x, y, signal, w=190, h=93, **extra):
    t = dict(type="tile", x=x, y=y, w=w, h=h, signal=signal, font="michroma_36", color=B_TEXT, bg_color=B_PANEL,
             border_w=1, border_color=B_EDGE, radius=4, accent="none", title_font="jura_24", unit_font="jura_24",
             title_color=B_DIM, unit_color=B_DIM, zone_color=True, zone_border=True)
    t.update(extra)
    return t


def dial_b(x, y, signal, **extra):
    d = dict(type="dial", x=x, y=y, w=380, signal=signal, bg_color="#03080c", bezel_color=B_BEZEL, tick_color=B_TICK,
             minor_color="#4a6f78", label_color=B_TICK, label_font="jura_24",
             needle_image="neon", needle_scale=256, show_hub=False, bezel_w=10, zone_w=14, needle_margin=60, center_value=True,
             cv_font="michroma_36", cv_color=B_TEXT, ct_font="jura_24", ct_color=B_DIM)
    d.update(extra)
    return d


def screens():
    s = []

    # 1. Main (style A): a tachometer with a picture needle in the middle, a shift light on top, five tiles on each side.
    # Left: what to watch while driving, right: the engine. 12 live widgets.
    left = [("speed", ACC_NEUTRAL, {}), ("coolant", ACC_TEMP, {}), ("oil_temp", ACC_TEMP, {}),
            ("oil_press", ACC_PRESS, BAR_UNIT), ("fuel_level", ACC_ELEC, {})]
    right = [("boost", ACC_PRESS, {}), ("afr", ACC_MIX, {}), ("iat", ACC_TEMP, {}),
             ("fuel_press", ACC_PRESS, BAR_UNIT), ("vbat", ACC_ELEC, {})]
    w = [dict(type="segments", x=0, y=4, w=800, h=22, signal="rpm", count=14, gap=4, start=3000, end=8000, zone_color=True),
         dict(type="dial", x=180, y=32, w=440, signal="rpm", label_div=1000, bg_color="#101214", bezel_color=EDGE,
              tick_color=TEXT, minor_color="#808a96", label_color=TEXT, ct_color=DIM, bg_image="bg_carbon.bin",
              needle_image="classic", needle_scale=290, show_hub=False, zone_w=20, center_text="RPM", ct_dy=60)]
    for i, (sig, acc, ex) in enumerate(left):
        w.append(tile_a(4, 34 + 88 * i, 168, 82, sig, acc, "left", **ex))
    for i, (sig, acc, ex) in enumerate(right):
        w.append(tile_a(628, 34 + 88 * i, 168, 82, sig, acc, "right", **ex))
    s.append(dict(bg_color=BG, widgets=w))

    # 2. Tuning (style B): boost and mixture gauges with picture needles on a plain dark disc (no background picture: it was 14 fps with two), four tiles.
    # The boost scale is -1.0 .. 1.5 bar from the bottom clockwise (the number in the free bottom right quarter); the
    # mixture scale 10 .. 20 is turned so that 15 stands straight up (the number at the bottom centre).
    w = [dial_b(10, 8, "boost", ticks=26, major_every=5, center_text="BOOST", cv_dx=70, cv_dy=75, ct_dx=70, ct_dy=118),
         dial_b(410, 8, "afr", rotation=135, ticks=21, major_every=2, center_text="AFR", cv_dy=95, ct_dy=138)]
    # the rpm tile shows hundreds: the last digits of a fast signal would only flicker
    for i, (sig, ex) in enumerate([("rpm", dict(round=100)), ("map", {}), ("fuel_press", BAR_UNIT), ("coolant", {})]):
        w.append(tile_b(10 + 197 * i, 396, sig, h=80, title_font="14", unit_font="14", **ex))   # small captions: the number is the point
    s.append(dict(bg_color=BG, widgets=w))

    # 3. Drive (style B): the rpm bar on top, the speed in big digits in the centre of the screen, five identical tiles
    # pressed to the bottom right corner: three in the right column, two in the bottom row. 7 live widgets.
    # The speed block (the digits 98 px, a gap, "km/h" 37 px) is centred on the screen, 800 x 480: x 400, y 240. The
    # digits are a value widget 400 px wide centred on x 400; "km/h" is a text and cannot be centred by itself, so its
    # x is set by hand from the width of the label (about 84 px in jura_36).
    gap = 14
    y0 = 240 - (98 + gap + 37) // 2
    w = [dict(type="bar", x=10, y=8, w=780, h=72, signal="rpm", color="#35d07f", bg_color="#0a1118", border_w=2,
              border_color=B_EDGE, radius=6, bg_opa=255, zone_color=True, mark_step=1000, mark_div=1000,
              mark_font="jura_24", mark_color=B_DIM, mark_gap=8),
         dict(type="value", x=200, y=y0, w=400, signal="speed", font="seg7_120", color=B_TEXT),
         dict(type="text", x=358, y=y0 + 98 + gap, text="km/h", font="jura_36", color=B_DIM)]
    for i, sig in enumerate(["coolant", "fuel_level", "vbat"]):
        w.append(tile_b(600, 173 + 103 * i, sig))
    for i, (sig, ex) in enumerate([("oil_press", BAR_UNIT), ("oil_temp", {})]):
        w.append(tile_b(200 + 200 * i, 379, sig, **ex))
    s.append(dict(bg_color=BG, widgets=w))
    return s


# ---- 1600x720 (the ESP32-P4 board's HDMI bar panel) ----------------------------------------------------------
# After the cluster first built for this panel in the p4_production_test project: amber on black, two big dials with
# a 240-degree sweep (speed 0-160, rpm 0-8 with the red line from 7000), the middle column between them, and its
# "track" and "data" screens. Kept cheap to draw, as the 800x480 screens are:
#  - the cluster screen sits on the original's artwork (media_p4/p4_cluster.bin, made by tools/mk_p4_background.py):
#    dial faces, ticks, numbers, the red line, the frames and captions are in the picture, so its dials are
#    "draw_scale": false and draw only their needles and numbers. A screen picture is drawn unscaled and unmasked,
#    so redrawing it under a moving needle is a plain copy - unlike a dial's own disc picture, which is masked to
#    the circle on every redraw (the 800x480 tuning screen ran at 14 fps with two of those);
#  - line needles, not pictures: a rotated picture costs a transform per pixel (the original swept an arc instead);
#  - no text or value over a dial (the firmware refuses that, see layout_check);
#  - fast numbers rounded (rpm to 50, as the original's RPM_STEP); 9 / 7 / 13 live widgets, under the 14 limit.
W_AMBER = "#ffa320"     # the original's COL_AMBER: scales, captions
W_VALUE = "#f5c542"     # COL_VALUE: the smaller numbers
W_BIG = "#ffe9a8"       # COL_BIG: the dial numbers, needles
W_DIM = "#6b6b6b"       # COL_DIM
W_RULE = "#8a6a2a"      # COL_RULE: rings, frames, minor ticks
W_RED = "#ff0000"       # the red line of the artwork
W_PANEL = "#0b0906"
W_OFF = "#241a0a"       # unlit lamps / the empty part of a bar

# The signals of the wide layout: the same as above, but the rpm zones and the speed range of the original cluster.
SIGNALS_WIDE = [dict(g) for g in SIGNALS]
for g in SIGNALS_WIDE:
    if g["name"] == "rpm":
        g["zones"] = [zone(6500, 7000, "#ff7060", False), zone(7000, 8000, W_RED)]
    if g["name"] == "speed":
        g["max"] = 160


def dial_w(x, signal, caption, **extra):
    """One of the two cluster dials: 604 px across, centred at y 376 as in the original."""
    d = dict(type="dial", x=x, y=74, w=604, signal=signal, bg_color="#000000", angle=240, rotation=150,
             ticks=17, major_every=2, label_font="russo_40", label_color=W_AMBER, tick_color=W_AMBER,
             minor_color=W_RULE, major_len=20, minor_len=10, major_w=5, minor_w=3, label_gap=4,
             bezel_w=3, bezel_color=W_RULE, needle_color=W_BIG, needle_width=6, needle_margin=24, needle_image="",
             show_hub=True, hub_d=26, zone_w=12, zone_offset=0, zone_opa=255,
             center_value=True, cv_font="russo_64", cv_color=W_BIG, cv_dy=95,
             center_text=caption, ct_font="russo_28", ct_color=W_AMBER, ct_dy=160)
    d.update(extra)
    return d


def tile_w(x, y, w, h, signal, **extra):
    """A plain amber readout: dark panel, thin bronze frame, the zone colours the number (red fills the panel)."""
    t = dict(type="tile", x=x, y=y, w=w, h=h, signal=signal, font="russo_40", color=W_VALUE, bg_color=W_PANEL,
             border_w=1, border_color=W_RULE, radius=4, accent="none", title_font="20", unit_font="20",
             title_color=W_AMBER, unit_color=W_DIM, zone_color=True, zone_bg=True)
    t.update(extra)
    return t


def vbar_w(x, signal):
    return dict(type="bar", x=x, y=248, w=34, h=230, signal=signal, vertical=True, color=W_AMBER, bg_color=W_OFF,
                bg_opa=255, border_w=1, border_color=W_RULE, radius=2, zone_color=True, mark_step=0)


def segs_w(x, signal):
    """The original's 12-segment fuel / temperature tracks, under the dials (outside the discs)."""
    return dict(type="segments", x=x, y=690, w=300, h=20, signal=signal, count=12, gap=3, radius=2,
                color=W_AMBER, off_color=W_OFF, zone_color=True)


def text_w(x, y, text, font="20", color=W_AMBER):
    return dict(type="text", x=x, y=y, text=text, font=font, color=color)


def screens_wide():
    s = []

    # 1. Cluster, on the original's artwork: the dials draw only their needles and numbers (the faces are in the
    # picture, geometry measured from it: centres 372 / 1228, 376, radius 302). The readouts sit in the three cells of
    # the middle column, label on top as in the original; the oil temperature / pressure bars beside the column under
    # their icons; fuel and coolant lamps on the tracks under FUEL and TEMP. 9 live widgets.
    # The needle is a short pointer riding the scale (radius 190..288), as the original's sweep arc rode the outer ring:
    # it leaves the number in the middle alone and only a small box is redrawn as it moves.
    face = dict(draw_scale=False, needle_start=190, needle_margin=14, needle_width=8, show_hub=False,
                cv_font="48", cv_dy=-30, center_text="")
    w = [dial_w(70, "speed", "", **face),
         dial_w(926, "rpm", "", round=50, **face),
         dict(vbar_w(678, "oil_temp"), h=248), dict(vbar_w(886, "oil_press"), h=248),
         text_w(897, 172, "bar", "14"),   # oil pressure is in bar: the artwork's "psi" is cleared
         dict(segs_w(275, "fuel_level"), y=526, w=190, h=22),
         dict(segs_w(1131, "coolant"), y=526, w=190, h=22)]
    for sig, title, y, h in [("boost", "BOOST", 192, 94), ("afr", "AFR", 300, 100), ("vbat", "BATTERY", 416, 96)]:
        tw = len(title) * 14 * 0.62   # the caption centred over the number, as the original's TRIP / TOTAL / TURBO
        w.append(tile_w(720, y, 158, h, sig, text=title, bg_color="#000000", border_w=0, radius=0, pad=6,
                        title_font="14", unit_font="14", unit_color=W_AMBER,
                        title_dx=int((158 - tw) / 2) - 6, title_dy=-(h - 26), value_dy=(h - 48) // 2))
    s.append(dict(bg_color="#000000", bg_image="p4_cluster.bin", widgets=w))

    # 2. Track (the original's Ford GT style): an rpm band across the top with its number in a box at the end, the
    # speed big underneath, boost and oil pressure beside it, coolant and fuel in the bottom corners. The top corners
    # stay empty: the original notes the dash curves down there. 7 live widgets.
    w = [dict(type="bar", x=140, y=150, w=1170, h=70, signal="rpm", color=W_AMBER, bg_color=W_OFF, bg_opa=255,
              border_w=2, border_color=W_RULE, radius=4, zone_color=True, mark_step=1000, mark_div=1000,
              mark_font="russo_28", mark_color=W_AMBER, mark_gap=8),
         tile_w(1348, 150, 196, 104, "rpm", font="russo_40", color=W_BIG, round=50, border_w=2, border_color=W_AMBER),
         dict(type="value", x=400, y=330, w=440, signal="speed", font="speed160", color=W_BIG),
         text_w(585, 500, "km/h", "russo_28"),
         tile_w(960, 330, 260, 100, "boost"), tile_w(960, 442, 260, 100, "oil_press", **BAR_UNIT),
         tile_w(60, 580, 280, 110, "coolant"), tile_w(1260, 580, 280, 110, "fuel_level")]
    s.append(dict(bg_color="#000000", widgets=w))

    # 3. Data: speed and rpm as bars across the top (as the original), then the signals as numbers in a
    # 4-column grid. Manifold pressure is left out: boost is the same sensor. 13 live widgets.
    w = [text_w(120, 70, "SPEED", "26"), text_w(120, 138, "RPM", "26"),
         dict(type="bar", x=330, y=64, w=1090, h=46, signal="speed", color=W_AMBER, bg_color=W_OFF, bg_opa=255,
              border_w=1, border_color=W_RULE, radius=3, mark_step=0),
         dict(type="bar", x=330, y=132, w=1090, h=46, signal="rpm", color=W_AMBER, bg_color=W_OFF, bg_opa=255,
              border_w=1, border_color=W_RULE, radius=3, zone_color=True, mark_step=0)]
    grid = [("speed", {}), ("rpm", dict(round=50)), ("boost", {}), ("afr", {}),
            ("coolant", {}), ("oil_temp", {}), ("oil_press", BAR_UNIT), ("iat", {}),
            ("fuel_press", BAR_UNIT), ("vbat", {}), ("fuel_level", {})]
    for i, (sig, ex) in enumerate(grid):
        r, c = divmod(i, 4)
        x0 = 120 if r < 2 else 120 + 345 // 2   # the last row (3 tiles) is centred
        w.append(tile_w(x0 + 345 * c, 250 + 150 * r, 330, 134, sig, **ex))
    s.append(dict(bg_color="#000000", widgets=w))
    return s


LAYOUT_C = os.path.join(ROOT, "common", "config", "layout.c")


def check(doc, scr_w=800, scr_h=480):
    # every key must be one the firmware reads (layout.c), or it is silently ignored there
    known = set(re.findall(r'"([a-z_0-9]+)"', open(LAYOUT_C, encoding="utf-8").read())) | {"version", "signals", "screens", "widgets", "zones"}
    keys = {k for g in doc["signals"] for k in g} | {k for sc in doc["screens"] for k in sc} | \
        {k for sc in doc["screens"] for x in sc["widgets"] for k in x}
    assert keys <= known, sorted(keys - known)
    assert len(doc["signals"]) <= 16
    names = {g["name"] for g in doc["signals"]}
    for n, sc in enumerate(doc["screens"], 1):
        live = [x for x in sc["widgets"] if x["type"] not in ("text",)]
        dials = [x for x in sc["widgets"] if x["type"] == "dial"]
        assert len(live) <= 14, (n, len(live))
        assert len(dials) <= 2, n
        if sc.get("bg_image"):
            assert any(os.path.exists(os.path.join(ROOT, d, sc["bg_image"])) for d in ("media", "media_p4")), sc["bg_image"]
        for x in sc["widgets"]:
            # text / caption fields are char[24] in the firmware (layout.h)
            assert len(x.get("text", "")) <= 23 and len(x.get("center_text", "")) <= 23, (n, x)
            if x.get("signal"):
                assert x["signal"] in names, (n, x["signal"])
            h = x.get("w", 0) if x["type"] == "dial" else x.get("h", 0)
            if x["type"] != "text":
                assert x.get("x", 0) + x.get("w", 0) <= scr_w and x.get("y", 0) + h <= scr_h, (n, x)
        print("screen %d: %d live widgets, %d dials" % (n, len(live), len(dials)))


def c_define(name, text, comment):
    raw = json.dumps(text, ensure_ascii=False, separators=(",", ":"))
    chunks = [raw[i:i + 100] for i in range(0, len(raw), 100)]
    esc = [c.replace("\\", "\\\\").replace('"', '\\"') for c in chunks]
    return comment + "#define %s \\\n" % name + " \\\n".join('    "%s"' % c for c in esc) + "\n"


def main():
    doc = {"version": 1, "signals": SIGNALS, "screens": screens()}
    check(doc)
    wide = {"version": 1, "signals": SIGNALS_WIDE, "screens": screens_wide()}
    check(wide, 1600, 720)
    comment = """#pragma once

// The layout used until a saved one exists (and after "reset to built-in"). Generated by tools/mk_default_layout.py:
// change the design there, not here.
//   1. Main   (style A) a tachometer with a picture needle and a shift light, five tiles on each side
//   2. Tuning (style B) two analog gauges (boost, mixture) with neon needles and four tiles
//   3. Drive  (style B) the rpm bar, the speed in big digits, five identical tiles in the bottom right corner
// Colour zones are examples: set the limits of the engine on the "Signals" tab of the editor. A red zone fills the
// panel of a tile, an amber one ("fill": false) colours the number.
// Pressures: MAP and boost follow the pressure units of the settings; the sensors are shown in bar (value / 100).
//
// LND_LAYOUT_DEFAULT_JSON_WIDE is the one for the 1600x720 panel of the ESP32-P4 board (layout.c picks it there),
// after the cluster of the p4_production_test project:
//   1. Cluster  on the original's artwork (media_p4/p4_cluster.bin): needles and numbers of the speed and rpm
//               dials, oil temperature / pressure bars, three readouts in the middle column, fuel and coolant lamps
//   2. Track    an rpm band across the top, the speed in big digits, four readouts
//   3. Data     speed and rpm bars, the signals as numbers in a grid
"""
    text = c_define("LND_LAYOUT_DEFAULT_JSON", doc, comment) + "\n" + c_define("LND_LAYOUT_DEFAULT_JSON_WIDE", wide, "")
    for d in (doc, wide):
        assert len(json.dumps(d, ensure_ascii=False, separators=(",", ":"))) < 16384
    open(LAYOUT_H, "w", encoding="utf-8", newline="\n").write(text)
    print("layout_default.h: %d + %d bytes of JSON" % tuple(len(json.dumps(d, ensure_ascii=False, separators=(",", ":"))) for d in (doc, wide)))

    # CAN preset: boost is the MAP frame field again (the same signal under another name)
    s = open(CAN_H, encoding="utf-8").read()
    head, body = s.split("#define LND_CAN_MAP_DEFAULT_JSON", 1)
    lits = re.findall(r'"((?:[^"\\]|\\.)*)"', body)
    can = json.loads("".join(lits).replace('\\"', '"'))
    ents = can["entries"]
    if not any(e["signal"] == "boost" for e in ents):
        m = next(e for e in ents if e["signal"] == "map")
        ents.insert(ents.index(m) + 1, {**m, "signal": "boost"})
    assert len(json.dumps(can, separators=(",", ":"))) < 4096
    head = head.replace("Pressures are kPa", "\"boost\" is the field of \"map\" again (the display subtracts the atmosphere).\n// Pressures are kPa") \
        if "\"boost\"" not in head else head
    open(CAN_H, "w", encoding="utf-8", newline="\n").write(
        head + c_define("LND_CAN_MAP_DEFAULT_JSON", can, "").replace("", "", 0))
    print("can_map_default.h: %d entries" % len(ents))


if __name__ == "__main__":
    main()
