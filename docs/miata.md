# Miata preset — 1600×720 (Olimex ESP32-P4-PC + 10.4" bar panel)

A three-screen layout for a rusEFI-run Miata, with the car's own turn, beam and brake lamps wired in through
optocouplers. It is a **preset**: the built-in layout of the board stays as it is, and this one is loaded from the
layout editor (Screens → *Preset…* → *Miata (rusEFI, lamps)* → check it → **Apply**).

<p align="center">
<img src="img/miata_road.png" width="820" alt="Road"><br>
<img src="img/miata_track.png" width="410" alt="Track"> <img src="img/miata_tune.png" width="410" alt="Tune">
</p>

*Editor previews with sample values (the browser imitates the dash's fonts). AFR is red only because the sample is in
its red zone.*

## The idea

- **Road** is the car's cluster, done the way an NA would have it if it had a 10.4" screen: two big dials with chrome
  rings, white numerals, orange-red needles, the tach's amber and red bands — and everything a Miata driver actually
  watches (oil pressure first) in the middle, between them.
- **Track** is for laps: shift lights you see in the corner of your eye, the gear huge in the middle, the numbers
  that matter on a hot day, and every warning lamp in one row.
- **Tune** is for the laptop days: fourteen engine values from the rusEFI broadcast in a grid.
- The **top corners stay empty** on every screen: the dash curves down there and hides them.
- Warning lamps behave like a real cluster's: unlit they are a faint ghost of the telltale (you know where to look),
  lit they are full colour; the critical ones flash.

## Screens

### 1. Road

| Where | What | Signal |
|---|---|---|
| Left dial | speedometer 0–200 km/h, pointer needle; the speed big in the middle | `speed` |
| Right dial | tachometer 0–8000, amber from 6300, red from 7000; the **gear** big in the middle | `rpm`, `gear` |
| Bottom of the left dial | fuel track (10 lamps, E–F) over the fuel lamp (lit below 12 %) | `fuel_level` |
| Bottom of the right dial | coolant track (60–120 °C, half way at 90) over the coolant lamp (flashing from 105 °C) | `coolant` |
| Middle, top | turn left / headlights / high beam / turn right | optocoupler inputs |
| Middle | oil pressure (bar), oil temperature, AFR, battery | `oil_press`, `oil_temp`, `afr`, `vbat` |
| Middle, bottom | check engine, oil pressure (below 0.7 bar), charge (below 12 V), brake, fan, rev limiter (flashing) | `cel`, `oil_press`, `vbat`, `brake_sw`, `fan`, `rev_limit` |

The dial faces are a picture (`media_p4/miata_road.bin`, made by `tools/mk_miata_assets.py`): the dials draw only
their needles and numbers on it, which costs a fraction of drawing the scales live. 9 live widgets, 12 lamps.

### 2. Track

Shift lights across the top (16 lamps from 4800 rpm, green → amber from 6300 → red from 7000, **all flashing at
7000** — the limiter), an rpm bar with a scale, then speed / **gear** / AFR big, six readouts (oil pressure, oil
temperature, coolant, intake, fuel pressure, battery) and the lamp row: turn, check engine, oil, coolant, charge,
limiter, fan, brake, turn. 11 live widgets, 9 lamps.

### 3. Tune

rpm, MAP, AFR, ignition timing, injector duty, TPS, short-term fuel trim, EGT, knock count, intake, coolant, oil
temperature, fuel pressure, battery — with check engine, limiter and fan on top. 14 live widgets (the limit), 3 lamps.

## Signals

| Signal | From | Notes |
|---|---|---|
| `rpm` `speed` `map` `coolant` `iat` `fuel_level` `oil_press` `oil_temp` `vbat` `afr` `fuel_press` | rusEFI broadcast | as before (CAN page → table) |
| `cel` `rev_limit` `fan` | 0x200 bits 35 / 32 / 38 | check engine, limiter (fuel or spark cut), fan relay |
| `gear` | 0x200 byte 5 | rusEFI's *detected gear*: set the gear ratios in rusEFI (TunerStudio), else it reads 0 |
| `trip` | 0x200 bytes 6–7 × 0.1 km | rusEFI's trip odometer (in the table, not on a screen) |
| `timing` | 0x201 bytes 2–3, signed ÷ 50 | ignition advance, ° |
| `inj_duty` | 0x201 byte 4 ÷ 2 | % |
| `tps` | 0x202 bytes 2–3, signed ÷ 100 | % |
| `knock` | 0x205 bytes 6–7 | knock count (it only grows) |
| `stft` | 0x206 bytes 4–5, signed ÷ 100 | short-term fuel trim, % |
| `egt` | 0x209 byte 0 × 5 | EGT 1, °C |
| `turn_l` `turn_r` `headlights` `high_beam` `brake_sw` | optocoupler inputs | 0 / 1, never "no data" |

The new rusEFI fields come from `firmware/controllers/can/can_verbose.cpp` of rusEFI (verbose broadcast, base 0x200,
11-bit IDs). **A CAN table saved before this change does not have them**: on the CAN page, *rusEFI preset* brings the
preset back (23 of the 24 entries).

## Wiring the lamps

Five inputs on the EXT1 header, one optocoupler channel each (PC817 or a ready "12 V optocoupler isolation" board):

| Lamp | GPIO | EXT1 pin |
|---|---|---|
| Left indicator | 17 | 11 |
| Right indicator | 18 | 12 |
| Headlights | 19 | 13 |
| High beam | 33 | 16 |
| Handbrake / brake warning | 46 | 18 |
| spare | 47, 48 | 19, 20 |

    car side                              dash side
    lamp feed (+12 V when on) --[1 k]--+       +---- GPIO
                                     anode   collector
    chassis ground --------------------+       +---- GND (EXT1 pin 3)
                                    cathode  emitter

The GPIO is pulled up inside and goes low while the lamp is on; sampled every 10 ms, a change has to hold for 30 ms
(enough to follow a flasher exactly and to ignore the spikes of a car's wiring). For a switch that grounds (the
handbrake), put the anode on ignition-switched +12 V through the resistor and the cathode on the switch wire. The
pins are in `common/board/board.h` (`LND_LAMP_INPUTS`). Any lamp can be lit from the web *Bench* page for a test.

## Changing it

- Redline, shift point, speed range, dial geometry, colours: `tools/miata_geometry.py`, then
  `python tools/mk_miata_assets.py` (the dial face and telltales, needs Pillow and numpy) and
  `python tools/mk_default_layout.py` (the layout, `www/presets/miata_1600x720.json`). The tach's bands are painted
  into the face, so after changing `SHIFT_RPM` / `REDLINE` run both.
- Warning thresholds (oil 70 kPa, 12 V, 105 °C, 12 % fuel) and the zones of the numbers: in the layout editor (lamp:
  *Lit at or above / at or below*; *Signals* tab for the zones), or in `screens_miata()` / `SIGNALS_MIATA`.
- Imperial units: MAP follows the pressure units of the Home page; for mph change the factor of `speed` in the CAN
  table (× 0.621) and `SPEED_MAX`, and the `km/h` caption in `mk_miata_assets.py`.

The preset is 13.7 KB of JSON; the dash stores up to 16 KB, so there is room for your own changes.
