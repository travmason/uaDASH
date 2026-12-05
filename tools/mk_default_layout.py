#!/usr/bin/env python3
"""Generates common/config/layout_default.h (the layouts used until a saved one exists: 800x480 for the S3 boards,
1600x720 for the ESP32-P4 board) and adds the "boost" entry to the CAN preset in common/config/can_map_default.h.

The layout is described here, in one place, with the palette and the helpers; the header is generated. Run it after
changing the design:   python tools/mk_default_layout.py

The limits of the firmware are checked here as well (14 live widgets and 2 dials on a screen, 16 signals).
"""
import copy
import json
import os
import re
import sys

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


# ---- the Miata preset (1600x720, the ESP32-P4 board) ---------------------------------------------------------
# Not built in: written to www/presets/ and loaded from the layout editor ("Preset"). Its pictures are in
# media_p4/ (tools/mk_miata_assets.py), its geometry in tools/miata_geometry.py.
#   1. Road   twin NA-style dials on a pre-rendered face (chrome rings, ticks, amber / red bands), pointer
#             needles; speed in the speedometer, gear in the tachometer; fuel and coolant tracks in the dials'
#             bottom gaps, each over its warning lamp; the middle column: turn and beam lamps, oil pressure,
#             oil temperature, AFR and battery, then the warning lamps. 9 live widgets, 12 lamps.
#   2. Track  shift lights across the top (flashing at the limiter), an rpm bar, gear, speed and AFR big,
#             six readouts, a lamp row. 11 live widgets, 9 lamps.
#   3. Tune   fourteen engine values in a grid and the ECU's status lamps. 14 live widgets, 3 lamps.
# The top corners stay empty: the dash curves down there and hides them.
# rusEFI fields: see the CAN preset (main(), "extra"); turn_l / turn_r / headlights / high_beam / brake_sw are the
# board's optocoupler inputs (common/board/board.h, LND_LAMP_INPUTS).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import miata_geometry as MG  # noqa: E402

M_WHITE, M_DIM, M_NEEDLE = MG.hexc(MG.WHITE), MG.hexc(MG.DIM), MG.hexc(MG.NEEDLE)
M_AMBER, M_RED, M_BLUE = MG.hexc(MG.AMBER), MG.hexc(MG.RED), MG.hexc(MG.BLUE)
M_BG, M_PANEL, M_EDGE, M_OFF = "#050607", "#0b0d11", "#1e232a", "#1a1e24"


def onoff(name, title):
    return dict(name=name, title=title, unit="", min=0, max=1, decimals=0)


SIGNALS_MIATA = [
    dict(name="rpm", title="RPM", unit="rpm", min=0, max=MG.RPM_MAX, decimals=0,
         zones=[zone(MG.SHIFT_RPM, MG.REDLINE, AMBER, False), zone(MG.REDLINE, MG.RPM_MAX, RED)]),
    dict(name="speed", title="SPEED", unit="km/h", min=0, max=MG.SPEED_MAX, decimals=0),
    dict(name="gear", title="GEAR", unit="", min=0, max=6, decimals=0),
    dict(name="afr", title="AFR", unit="", min=10, max=20, decimals=1,
         zones=[zone(10, 11, AMBER, False), zone(15.5, 20, RED)]),
    dict(name="map", title="MAP", unit="kPa", pressure="abs", min=0, max=250, decimals=0),
    dict(name="coolant", title="COOLANT", unit="°C", min=40, max=120, decimals=0,
         zones=[zone(100, 105, AMBER, False), zone(105, 120, RED)]),
    dict(name="oil_press", title="OIL PRESS", unit="kPa", min=0, max=700, decimals=0,
         zones=[zone(0, 100, RED), zone(100, 150, AMBER, False)]),
    dict(name="oil_temp", title="OIL TEMP", unit="°C", min=40, max=150, decimals=0,
         zones=[zone(120, 130, AMBER, False), zone(130, 150, RED)]),
    dict(name="iat", title="INTAKE", unit="°C", min=-20, max=80, decimals=0,
         zones=[zone(50, 60, AMBER, False), zone(60, 80, RED)]),
    dict(name="fuel_level", title="FUEL", unit="%", min=0, max=100, decimals=0,
         zones=[zone(0, 10, RED), zone(10, 20, AMBER, False)]),
    dict(name="vbat", title="BATTERY", unit="V", min=8, max=16, decimals=1,
         zones=[zone(8, 12, RED), zone(12, 12.8, AMBER, False), zone(15, 16, RED)]),
    dict(name="fuel_press", title="FUEL PRESS", unit="kPa", min=0, max=600, decimals=0,
         zones=[zone(0, 200, RED), zone(200, 250, AMBER, False)]),
    dict(name="timing", title="TIMING", unit="°", min=-10, max=50, decimals=1),
    dict(name="inj_duty", title="INJ DUTY", unit="%", min=0, max=100, decimals=0,
         zones=[zone(80, 90, AMBER, False), zone(90, 100, RED)]),
    dict(name="tps", title="TPS", unit="%", min=0, max=100, decimals=0),
    dict(name="stft", title="FUEL TRIM", unit="%", min=-25, max=25, decimals=1,
         zones=[zone(-25, -10, AMBER, False), zone(10, 25, AMBER, False)]),
    dict(name="egt", title="EGT", unit="°C", min=0, max=1100, decimals=0,
         zones=[zone(850, 950, AMBER, False), zone(950, 1100, RED)]),
    dict(name="knock", title="KNOCK", unit="", min=0, max=1000, decimals=0),
    onoff("cel", "CHECK ENGINE"), onoff("rev_limit", "REV LIMIT"), onoff("fan", "FAN"),
    onoff("turn_l", "TURN LEFT"), onoff("turn_r", "TURN RIGHT"), onoff("headlights", "HEADLIGHTS"),
    onoff("high_beam", "HIGH BEAM"), onoff("brake_sw", "BRAKE"),
]


def m_tile(x, y, w, h, signal, font="michroma_36", **extra):
    t = dict(type="tile", x=x, y=y, w=w, h=h, signal=signal, font=font, color=M_WHITE, bg_color=M_PANEL,
             border_w=1, border_color=M_EDGE, radius=8, title_font="jura_24", unit_font="jura_24",
             title_color=M_DIM, unit_color=M_DIM, zone_color=True, zone_bg=True)
    t.update(extra)
    return t


def m_tile_plain(x, y, w, h, signal, font="michroma_36", **extra):
    """Track / Tune: no border, white title, amber unit (the firmware's tile defaults: shorter JSON)."""
    t = dict(type="tile", x=x, y=y, w=w, h=h, signal=signal, font=font, color=M_WHITE, bg_color=M_PANEL,
             border_w=0, title_font="jura_24", unit_font="jura_24", zone_color=True, zone_bg=True)
    t.update(extra)
    return t


def m_lamp(x, y, signal, image=None, text=None, w=64, h=56, **extra):
    l = dict(type="lamp", x=x, y=y, w=w, h=h, signal=signal)   # unlit at the firmware's off_opa (30)
    if image:
        l["image"] = image + ".bin"
    if text:
        l.update(text=text, font="jura_24", color=M_RED, bg_color=M_PANEL, border_w=2, radius=6)
    l.update(extra)
    return l


def m_text(x, y, text, font="jura_24", color=M_DIM):
    return dict(type="text", x=x, y=y, text=text, font=font, color=color)


def m_dial(centre, signal, **extra):
    cx, cy = centre
    d = dict(type="dial", x=cx - MG.R, y=cy - MG.R, w=2 * MG.R, signal=signal, draw_scale=False,
             angle=MG.SWEEP, rotation=MG.START, needle_image="", needle_color=M_NEEDLE, needle_width=8,
             needle_start=MG.NEEDLE_START, needle_margin=MG.NEEDLE_MARGIN, show_hub=False, center_value=False)
    d.update(extra)
    return d


def m_track(centre, signal, start, end):
    cx, cy = centre
    return dict(type="segments", x=cx - MG.TRACK_W // 2, y=cy + MG.TRACK_DY, w=MG.TRACK_W, h=MG.TRACK_H,
                signal=signal, count=10, gap=4, radius=2, start=start, end=end, color=M_WHITE, off_color=M_OFF,
                zone_color=True)


# Values the firmware takes anyway (layout.c: widget_defaults, parse_signal, parse_lamp): left out of the preset
# to keep it well inside LND_LAYOUT_JSON_MAX (16 KB), so it can still be edited and saved.
FW_DEFAULTS = {
    "tile": dict(w=240, h=104, font="48", title_font="14", unit_font="14", border_w=2, border_color="#5a5a5a",
                 radius=8),
    "lamp": dict(w=64, h=48, color="#f5b800", bg_color="#000000", font="20", off_opa=30, radius=6, border_w=0,
                 flash=False),
    "value": dict(w=150, font="48"),
    "text": dict(font="20", color="#ffffff"),
    "segments": dict(count=14, gap=4, radius=3),
}


def strip_defaults(doc):
    # (signal fields stay: the layout editor reads min / max / decimals / unit of every signal)
    lay = doc.get("defaults", {})
    for sc in doc["screens"]:
        for x in sc["widgets"]:
            for k, v in FW_DEFAULTS.get(x["type"], {}).items():
                if x.get(k) == v and k not in lay.get(x["type"], {}):
                    del x[k]
    return doc


# Keys that say what a widget is and where, not how it looks: never a layout default.
OWN_KEYS = {"type", "x", "y", "signal", "text", "unit", "above", "below", "image", "div", "decimals", "round"}


def factor_defaults(doc):
    """The layout's own defaults ("defaults": {type: {key: value}}, layout.c parse_widget): for each widget type
    the most common value of every style key that all the widgets of that type set, when two or more share it;
    the widgets then leave those values out. Only keys every widget sets: a widget that left a key out relies on
    the firmware's default, which a layout default would change under it."""
    ws = [x for sc in doc["screens"] for x in sc["widgets"]]
    defs = {}
    for t in sorted({x["type"] for x in ws}):
        group = [x for x in ws if x["type"] == t]
        if len(group) < 3:
            continue
        d = {}
        for k in sorted(set.intersection(*(set(x) for x in group)) - OWN_KEYS):
            vals = [json.dumps(x[k]) for x in group]
            best = max(sorted(set(vals)), key=vals.count)
            if vals.count(best) >= 2:
                d[k] = json.loads(best)
        if d:
            defs[t] = d
    before = copy.deepcopy(ws)
    for x in ws:
        for k, v in defs.get(x["type"], {}).items():
            if x.get(k) == v:
                del x[k]
    # every widget still comes out the same: its own keys, else the layout's defaults; nothing new from them
    for a, b in zip(before, ws):
        d = defs.get(a["type"], {})
        assert {k: b.get(k, d.get(k)) for k in set(a) | set(b) | set(d)} == {k: a.get(k) for k in set(a) | set(b) | set(d)}, a
    if defs:
        doc["defaults"] = defs
    return doc


def screens_miata():
    s = []
    sx, sy = MG.SPEEDO
    tx, ty = MG.TACHO
    lamp_y = sy + MG.TRACK_DY + MG.TRACK_H + 8

    # 1. Road
    w = [m_dial(MG.SPEEDO, "speed", center_value=True, cv_font="orbitron_96", cv_color=M_WHITE, cv_dy=-14),
         m_dial(MG.TACHO, "rpm"),
         # the gear in the middle of the tachometer (the tach has no scale of its own to redraw under it)
         dict(type="value", x=tx - 110, y=ty - 110, w=220, signal="gear", font="speed160", color=M_NEEDLE),
         m_track(MG.SPEEDO, "fuel_level", 0, 100),
         m_track(MG.TACHO, "coolant", 60, 120),   # half way at 90 deg C
         m_lamp(sx - 32, lamp_y, "fuel_level", "tt_fuel", below=12, off_opa=60),
         m_lamp(tx - 32, lamp_y, "coolant", "tt_coolant", above=105, flash=True, off_opa=60),
         # the middle column: turn and beam lamps on top
         m_lamp(660, 16, "turn_l", "tt_turn_l"), m_lamp(736, 16, "headlights", "tt_low_beam", w=60),
         m_lamp(804, 16, "high_beam", "tt_high_beam", w=60), m_lamp(876, 16, "turn_r", "tt_turn_r")]
    for i, (sig, ex) in enumerate([("oil_press", dict(text="OIL", **BAR_UNIT)), ("oil_temp", {}), ("afr", {}), ("vbat", {})]):
        w.append(m_tile(670, 96 + 102 * i, 260, 92, sig, **ex))
    for i, (sig, img, txt, ex) in enumerate([
            ("cel", "tt_cel", None, {}), ("oil_press", "tt_oil", None, dict(below=70)),
            ("vbat", "tt_charge", None, dict(below=12)), ("brake_sw", "tt_brake", None, {}),
            ("fan", None, "FAN", dict(color=M_BLUE)), ("rev_limit", None, "LIMIT", dict(flash=True))]):
        r, c = divmod(i, 3)
        w.append(m_lamp(668 + 94 * c, 512 + 92 * r, sig, img, txt, w=84, h=80, **ex))
    s.append(dict(bg_color=M_BG, bg_image="miata_road.bin", widgets=w))

    # 2. Track
    w = [dict(type="segments", x=240, y=22, w=1120, h=40, signal="rpm", count=16, gap=6, radius=4,
              start=4800, end=MG.REDLINE, color=MG.hexc(MG.GREEN), off_color=M_OFF, zone_color=True,
              flash_above=MG.REDLINE),
         dict(type="bar", x=240, y=80, w=1120, h=50, signal="rpm", color=M_WHITE, bg_color=M_PANEL, bg_opa=255,
              border_w=1, border_color=M_EDGE, radius=4, zone_color=True, mark_step=1000, mark_div=1000,
              mark_font="jura_24", mark_color=M_DIM, mark_gap=6),
         dict(type="value", x=690, y=186, w=220, signal="gear", font="speed160", color=M_NEEDLE),
         m_text(771, 368, "GEAR"),
         dict(type="value", x=370, y=230, w=300, signal="speed", font="orbitron_96", color=M_WHITE),
         m_text(491, 352, "km/h"),
         dict(type="value", x=930, y=230, w=300, signal="afr", font="orbitron_96", color=M_WHITE, zone_color=True),
         m_text(1062, 352, "AFR")]
    for i, (sig, ex) in enumerate([("oil_press", dict(text="OIL", **BAR_UNIT)), ("oil_temp", {}), ("coolant", {}),
                                   ("iat", {}), ("fuel_press", dict(text="FUEL", **BAR_UNIT)), ("vbat", {})]):
        w.append(m_tile_plain(240 + 190 * i, 420, 178, 120, sig, **ex))
    lamps = [("turn_l", "tt_turn_l", None, {}), ("cel", "tt_cel", None, {}), ("oil_press", "tt_oil", None, dict(below=70)),
             ("coolant", "tt_coolant", None, dict(above=105, flash=True)), ("vbat", "tt_charge", None, dict(below=12)),
             ("rev_limit", None, "LIMIT", dict(flash=True)), ("fan", None, "FAN", dict(color=M_BLUE)),
             ("brake_sw", "tt_brake", None, {}), ("turn_r", "tt_turn_r", None, {})]
    for i, (sig, img, txt, ex) in enumerate(lamps):
        w.append(m_lamp(240 + 132 * i, 590, sig, img, txt, w=96, h=80, **ex))
    s.append(dict(bg_color=M_BG, widgets=w))

    # 3. Tune
    w = [m_lamp(608, 24, "cel", "tt_cel", w=120, h=60), m_lamp(740, 24, "rev_limit", None, "LIMIT", w=120, h=60, flash=True),
         m_lamp(872, 24, "fan", None, "FAN", w=120, h=60, color=M_BLUE)]
    grid = [("rpm", dict(round=50)), ("map", {}), ("afr", {}), ("timing", {}), ("inj_duty", {}),
            ("tps", {}), ("stft", {}), ("egt", {}), ("knock", {}), ("iat", {}),
            ("coolant", {}), ("oil_temp", {}), ("fuel_press", BAR_UNIT), ("vbat", {})]
    for i, (sig, ex) in enumerate(grid):
        r, c = divmod(i, 5)
        x0 = 46 if r < 2 else 46 + (292 + 12) // 2   # the last row (4 tiles) centred
        w.append(m_tile_plain(x0 + 304 * c, 110 + 196 * r, 292, 180, sig, font="orbitron_56", **ex))
    s.append(dict(bg_color=M_BG, widgets=w))
    return s


# ---- the other Miata presets: three looks of famous clusters, each with the race logger and Tune ----------------
M_GREEN = MG.hexc(MG.GREEN)
Y_PANEL, Y_EDGE, Y_ACC = MG.hexc(MG.YT_PANEL), MG.hexc(MG.YT_EDGE), "#f6c300"


def shift_lights(x, y, w, h, count, gap):
    """Round lamps from 4800 rpm, green, amber from SHIFT_RPM, red from REDLINE; all flash at the limiter."""
    return dict(type="segments", x=x, y=y, w=w, h=h, signal="rpm", count=count, gap=gap, radius=h // 2, start=4800,
                end=MG.REDLINE, color=M_GREEN, off_color=M_OFF, zone_color=True, flash_above=MG.REDLINE)


def y_tile(x, y, w, h, signal, font="michroma_36", **extra):
    t = dict(type="tile", x=x, y=y, w=w, h=h, signal=signal, font=font, color=M_WHITE, bg_color=Y_PANEL, border_w=1,
             border_color=Y_EDGE, radius=0, title_font="jura_24", unit_font="jura_24", title_color=M_DIM,
             unit_color=M_DIM, zone_color=True, zone_bg=True)
    t.update(extra)
    return t


def screen_yellow():
    """The Italian supercar cluster: the yellow rev counter in the middle (media_p4/miata_yellow.bin, only as big as
    the tach), the shift lights over it, two panels of readouts beside it."""
    cx, cy = MG.YT_C
    r = MG.YT_R
    gx, gy, gw, gh = MG.YT_GEAR
    w = [shift_lights(610, 8, 380, 22, 15, 5),
         dict(type="dial", x=cx - r, y=cy - r, w=2 * r, signal="rpm", draw_scale=False, angle=MG.YT_SWEEP,
              rotation=MG.YT_START, needle_image="", needle_color=MG.hexc(MG.YT_RED), needle_width=12,
              needle_start=MG.YT_HUB + 2, needle_margin=22, show_hub=False, center_value=False),
         dict(type="value", x=gx, y=gy + 6, w=gw, signal="gear", font="orbitron_96", color=M_WHITE),
         # the left panel: speed, fuel, water
         y_tile(40, 176, 410, 300, "speed", font="speed160", value_dy=46, text="SPEED"),
         y_tile(40, 488, 200, 152, "fuel_level", font="orbitron_56", value_dy=22),
         y_tile(250, 488, 200, 152, "coolant", font="orbitron_56", value_dy=22, text="WATER")]
    # the right panel: a list, the name on the left and the number on the right
    for i, (sig, ex) in enumerate([("oil_press", dict(text="OIL", **BAR_UNIT)), ("oil_temp", dict(text="OIL")),
                                   ("afr", {}), ("vbat", dict(text="BATT")), ("iat", {})]):
        w.append(y_tile(1140, 176 + 76 * i, 424, 74, sig, align="right", value_dx=-64, value_dy=12, unit_dy=-12,
                        title_dy=-12, **ex))
    w += [m_text(1196, 588, "ROAD", "jura_36", Y_ACC), m_text(1316, 588, "TRACK", "jura_36", "#4f5a66"),
          m_text(1452, 588, "TUNE", "jura_36", "#4f5a66")]
    for x, sig, img, ex in [(160, "brake_sw", "tt_brake", {}), (230, "high_beam", "tt_high_beam", {}),
                            (300, "headlights", "tt_low_beam", {}), (380, "turn_l", "tt_turn_l", {}),
                            (1156, "turn_r", "tt_turn_r", {}), (1236, "cel", "tt_cel", {}),
                            (1306, "oil_press", "tt_oil", dict(below=70)), (1376, "vbat", "tt_charge", dict(below=12))]:
        w.append(m_lamp(x, 108, sig, img, **ex))
    bx, by, _, _ = MG.YT_BOX
    return dict(bg_color="#000000", bg_image="miata_yellow.bin", bg_x=bx, bg_y=by, widgets=w)


def screen_ring():
    """The Japanese V10 supercar cluster: one metal ring (media_p4/miata_ring.bin, only as big as the ring) around
    the rev counter, a short needle of light, the gear huge in the middle; everything else thin, off to the sides."""
    cx, cy = MG.RG_C
    ri = MG.RG_RI
    w = [dict(type="dial", x=cx - ri, y=cy - ri, w=2 * ri, signal="rpm", draw_scale=False, angle=MG.RG_SWEEP,
              rotation=MG.RG_START, needle_image="", needle_color=MG.hexc(MG.RG_LIGHT), needle_width=8,
              needle_start=ri - 100, needle_margin=6, show_hub=False, center_value=False),
         dict(type="value", x=cx - 120, y=cy - 122, w=240, signal="gear", font="speed160", color=M_WHITE),
         dict(type="value", x=cx - 100, y=cy + 96, w=200, signal="speed", font="orbitron_56", color=M_WHITE)]
    rows = [(180, [("WATER  °C", "coolant", {}, True), ("OIL TEMP  °C", "oil_temp", {}, True),
                   ("OIL PRESS  bar", "oil_press", BAR_UNIT, True)]),
            (1180, [("FUEL  %", "fuel_level", {}, True), ("AFR", "afr", {}, False), ("BATTERY  V", "vbat", {}, True)])]
    for x, col in rows:
        for i, (lbl, sig, ex, bar) in enumerate(col):
            y = 200 + 130 * i
            w.append(m_text(x, y, lbl))
            w.append(dict(type="value", x=x, y=y + 30, w=240, signal=sig, font="orbitron_56", color=M_WHITE,
                          zone_color=True, **ex))
            if bar:
                w.append(dict(type="bar", x=x, y=y + 106, w=240, h=4, signal=sig, color=M_WHITE, bg_color="#20262d",
                              bg_opa=255, border_w=0, radius=0, zone_color=True))
    for x, y, sig, img, ex in [(400, 112, "turn_l", "tt_turn_l", {}), (1136, 112, "turn_r", "tt_turn_r", {}),
                               (180, 600, "headlights", "tt_low_beam", {}), (252, 600, "high_beam", "tt_high_beam", {}),
                               (324, 600, "brake_sw", "tt_brake", {}), (1180, 600, "cel", "tt_cel", {}),
                               (1252, 600, "oil_press", "tt_oil", dict(below=70)),
                               (1324, 600, "vbat", "tt_charge", dict(below=12))]:
        w.append(m_lamp(x, y, sig, img, **ex))
    bx, by, _, _ = MG.RG_BOX
    return dict(bg_color="#000000", bg_image="miata_ring.bin", bg_x=bx, bg_y=by, widgets=w)


def screen_race():
    """The motorsport data logger: shift lights, the rpm bar, the gear as big as it gets, tiles that take the colour
    of their zone, the mixture, and an alarm box: one text lamp per alarm stacked in it (unlit ones hidden), so it
    shows what is wrong in words, the most serious on top."""
    w = [shift_lights(470, 22, 660, 34, 16, 12),
         dict(type="bar", x=240, y=78, w=1120, h=46, signal="rpm", color=M_GREEN, bg_color=M_PANEL, bg_opa=255,
              border_w=1, border_color=M_EDGE, radius=4, zone_color=True, mark_step=1000, mark_div=1000,
              mark_font="jura_24", mark_color=M_DIM, mark_gap=4),
         m_tile_plain(640, 176, 320, 380, "gear", font="speed160", value_dy=48, show_unit=False, border_w=1,
                      border_color=M_EDGE, bg_color="#05080b"),
         dict(type="value", x=670, y=410, w=180, signal="speed", font="orbitron_56", color=M_WHITE),
         m_text(852, 440, "km/h")]
    for i, (sig, ex) in enumerate([("oil_press", dict(text="OIL", **BAR_UNIT)), ("oil_temp", {}), ("coolant", {}),
                                   ("iat", {}), ("vbat", {}), ("fuel_press", dict(text="FUEL", **BAR_UNIT))]):
        w.append(m_tile_plain(40 + 292 * (i % 2), 176 + 130 * (i // 2), 280, 118, sig, font="orbitron_56", **ex))
    w += [m_tile_plain(1000, 176, 560, 196, "afr", font="orbitron_96", value_dy=30),
          dict(type="bar", x=1000, y=384, w=560, h=28, signal="afr", color=M_WHITE, bg_color=M_PANEL, bg_opa=255,
               border_w=0, radius=4, zone_color=True, mark_step=2, mark_font="jura_24", mark_color=M_DIM, mark_gap=4),
          m_tile_plain(1000, 456, 274, 118, "fuel_level", font="orbitron_56"),
          m_tile_plain(1286, 456, 274, 118, "map", font="orbitron_56"),
          m_text(232, 616, "NO ALARMS", "jura_36", "#1f6b3a")]
    for sig, txt, col, ex in [("cel", "CHECK ENGINE", M_AMBER, {}), ("fuel_level", "FUEL LOW", M_AMBER, dict(below=10)),
                              ("vbat", "BATTERY LOW", M_RED, dict(below=12)),
                              ("coolant", "COOLANT HOT", M_RED, dict(above=105)),
                              ("oil_temp", "OIL TEMP HIGH", M_RED, dict(above=130)),
                              ("oil_press", "OIL PRESSURE LOW", M_RED, dict(below=100))]:
        w.append(dict(type="lamp", x=40, y=588, w=572, h=96, signal=sig, text=txt, font="jura_36", color=col,
                      bg_color="#160d00", border_w=2, radius=8, off_opa=0, flash=True, **ex))
    for x, sig, img in [(650, "turn_l", "tt_turn_l"), (722, "headlights", "tt_low_beam"),
                        (794, "high_beam", "tt_high_beam"), (886, "turn_r", "tt_turn_r")]:
        w.append(m_lamp(x, 608, sig, img))
    w += [m_lamp(1000, 596, "brake_sw", "tt_brake", w=176, h=80),
          m_lamp(1192, 596, "fan", None, "FAN", w=176, h=80, color=M_BLUE),
          m_lamp(1384, 596, "rev_limit", None, "LIMIT", w=176, h=80, flash=True)]
    return dict(bg_color=M_BG, widgets=w)


LAYOUT_C = os.path.join(ROOT, "common", "config", "layout.c")


def check(doc, scr_w=800, scr_h=480):
    # every key must be one the firmware reads (layout.c), or it is silently ignored there
    known = set(re.findall(r'"([a-z_0-9]+)"', open(LAYOUT_C, encoding="utf-8").read())) | {"version", "signals", "screens", "widgets", "zones", "defaults"}
    keys = {k for g in doc["signals"] for k in g} | {k for sc in doc["screens"] for k in sc} | \
        {k for sc in doc["screens"] for x in sc["widgets"] for k in x}
    assert keys <= known, sorted(keys - known)
    assert len(doc["signals"]) <= 32                         # LND_LAYOUT_MAX_SIGNALS
    names = {g["name"] for g in doc["signals"]}
    for n, sc in enumerate(doc["screens"], 1):
        live = [x for x in sc["widgets"] if x["type"] not in ("text", "lamp")]
        dials = [x for x in sc["widgets"] if x["type"] == "dial"]
        lamps = [x for x in sc["widgets"] if x["type"] == "lamp"]
        assert len(sc["widgets"]) <= 32, (n, len(sc["widgets"]))   # LND_LAYOUT_MAX_WIDGETS
        assert len(live) <= 14, (n, len(live))               # LND_LAYOUT_MAX_LIVE
        assert len(dials) <= 2, n                            # LND_LAYOUT_MAX_DIALS
        assert len(lamps) <= 14, (n, len(lamps))             # LND_LAYOUT_MAX_LAMPS
        for x in sc["widgets"]:
            if x["type"] == "lamp" and x.get("image"):
                assert any(os.path.exists(os.path.join(ROOT, d, x["image"])) for d in ("media", "media_p4")), x["image"]
            # no number or text over a dial that draws its own scale (layout.c, label_touches_dial)
            if x["type"] in ("value", "text"):
                px = int(re.search(r"(\d+)$", x.get("font", "48" if x["type"] == "value" else "20")).group(1))
                tw = x.get("w", 150) if x["type"] == "value" else len(x["text"]) * px * 0.6
                for dl in dials:
                    if dl.get("draw_scale", True) is False:
                        continue
                    r = dl.get("w", 460) / 2
                    cx, cy = dl["x"] + r, dl["y"] + r
                    nx, ny = min(max(cx, x["x"]), x["x"] + tw), min(max(cy, x["y"]), x["y"] + px * 1.25)
                    assert (nx - cx) ** 2 + (ny - cy) ** 2 >= r * r, (n, "over a dial", x)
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
        print("screen %d: %d live widgets, %d dials, %d lamps" % (n, len(live), len(dials), len(lamps)))


def c_define(name, text, comment):
    raw = json.dumps(text, ensure_ascii=False, separators=(",", ":"))
    chunks = [raw[i:i + 100] for i in range(0, len(raw), 100)]
    esc = [c.replace("\\", "\\\\").replace('"', '\\"') for c in chunks]
    return comment + "#define %s \\\n" % name + " \\\n".join('    "%s"' % c for c in esc) + "\n"


PRESETS = os.path.join(ROOT, "www", "presets")


def write_presets(presets):
    """www/presets/<file> and the index the layout editor lists them from (www/editor.js, "Preset")."""
    os.makedirs(PRESETS, exist_ok=True)
    index = []
    for fname, title, doc in presets:
        raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
        assert len(raw.encode("utf-8")) < 16384, (fname, len(raw))   # LND_LAYOUT_JSON_MAX
        open(os.path.join(PRESETS, fname), "w", encoding="utf-8", newline="\n").write(raw)
        media = sorted({v for sc in doc["screens"] for x in [sc] + sc["widgets"]
                        for k, v in x.items() if k in ("bg_image", "image", "needle_image") and v.endswith(".bin")})
        index.append(dict(file=fname, name=title, w=1600, h=720, media=media))
        print("www/presets/%s: %d bytes of JSON" % (fname, len(raw)))
    open(os.path.join(PRESETS, "index.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(index, indent=1) + "\n")


def main():
    doc = {"version": 1, "signals": SIGNALS, "screens": screens()}
    check(doc)
    wide = {"version": 1, "signals": SIGNALS_WIDE, "screens": screens_wide()}
    check(wide, 1600, 720)
    road, track, tune = screens_miata()
    presets = []
    for fname, title, scr in [("miata_1600x720.json", "Miata classic: Road, Track, Tune", [road, track, tune]),
                              ("miata_yellow_1600x720.json", "Miata yellow tach: Yellow, Race, Tune",
                               [screen_yellow(), screen_race(), tune]),
                              ("miata_ring_1600x720.json", "Miata ring: Ring, Race, Tune", [screen_ring(), screen_race(), tune]),
                              ("miata_race_1600x720.json", "Miata race logger: Race, Road, Tune",
                               [screen_race(), road, tune])]:
        pdoc = {"version": 1, "signals": SIGNALS_MIATA, "screens": copy.deepcopy(scr)}
        print(fname)
        check(pdoc, 1600, 720)
        presets.append((fname, title, strip_defaults(factor_defaults(pdoc))))
    write_presets(presets)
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
    # More of the rusEFI broadcast (firmware/controllers/can/can_verbose.cpp, base 0x200, Intel):
    #   0x200 Status: bits 32 revLimit, 35 checkEngine, 38 fan; byte 5 detected gear; bytes 6-7 trip, 0.1 km
    #   0x201 Speeds: bytes 2-3 timing, int16 / 50 (deg); byte 4 injector duty / 2 (%)
    #   0x202 PedalAndTps: bytes 2-3 TPS1, int16 / 100 (%)
    #   0x205 Fueling: bytes 6-7 knock count
    #   0x206 Fueling2: bytes 4-5 short-term fuel trim bank 1, int16 / 100 (%)
    #   0x209 Egts: byte 0 EGT1 / 5 (deg C)
    def ent(sig, fid, start, length, factor=1, offset=0, signed=False):
        return {"signal": sig, "id": fid, "ext": False, "start": start, "len": length, "order": "intel",
                "signed": signed, "factor": factor, "offset": offset, "timeout": 2000}
    extra = [ent("cel", "0x200", 35, 1), ent("rev_limit", "0x200", 32, 1), ent("fan", "0x200", 38, 1),
             ent("gear", "0x200", 40, 8), ent("trip", "0x200", 48, 16, 0.1),
             ent("timing", "0x201", 16, 16, 0.02, signed=True), ent("inj_duty", "0x201", 32, 8, 0.5),
             ent("tps", "0x202", 16, 16, 0.01, signed=True), ent("knock", "0x205", 48, 16),
             ent("stft", "0x206", 32, 16, 0.01, signed=True), ent("egt", "0x209", 0, 8, 5)]
    for e in extra:
        if not any(x["signal"] == e["signal"] for x in ents):
            ents.append(e)
    assert len(ents) <= 24, len(ents)   # LND_CAN_MAP_MAX
    assert len(json.dumps(can, separators=(",", ":"))) < 8192   # LND_CAN_MAP_JSON_MAX
    head = head.replace("Pressures are kPa", "\"boost\" is the field of \"map\" again (the display subtracts the atmosphere).\n// Pressures are kPa") \
        if "\"boost\"" not in head else head
    open(CAN_H, "w", encoding="utf-8", newline="\n").write(
        head + c_define("LND_CAN_MAP_DEFAULT_JSON", can, "").replace("", "", 0))
    print("can_map_default.h: %d entries" % len(ents))


if __name__ == "__main__":
    main()
