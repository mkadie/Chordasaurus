# Data — every measurement behind the article (bench webcam, 2026-11-24/25)

Metric definitions: **contrast** = std of grey levels in the inner 28–70 % × 22–80 % of the panel crop (a flat
field ≈ 4–8, a fresh UI or W pattern ≈ 45–61 depending on panel and crop); **ghost** = std of the title band on a
black (or grey) fill (flat < 10; a crisp printed title 55–75); **black mean** = brightness of the "black" fill
(dark ≈ 40–50; a polarised panel renders black BRIGHT, 90–160). Camera exposure: auto (the camera's manual mode
produces black frames — RESULTS 2026-11-25 01:05).

## Units

| unit | UNO Q | primary | panel | notes |
|---|---|---|---|---|
| device 1 (green) | 2 GB | rev3 | 1.8" ST7735 through-hole module | control: different glass and controller |
| device 2 (orange) | 4 GB | rev3, unmodified | HS20HS072RX ribbon (ST7789T3), replacement panel | the original failing unit |
| device 3 | 4 GB (new) | rev3 **modified: backlight from +3V3** | ribbon panels swapped in turn | the test rig |

Firmware 0.3.6 on all (bit-banged SPI with datasheet edge timing, ST7789 init = SLPOUT/COLMOD/MADCTL/INVON/NORON/
DISPON, factory NVM values untouched). Same AAC service build.

## Fade runs (W pattern held, contrast at start → end, then `fill 0000`)

| # | unit / panel | condition | minutes | contrast start → end | loss | black fill after | RESULTS |
|---|---|---|---|---|---|---|---|
| 1 | device 2, orange panel | NVM init | 3 | 43.0 → 28.1 | 35 % | bright (162), crisp reverse UI | 2026-11-24 02:37 |
| 2 | device 2 | generic init, VCOM 0x20 | 3 | 43 → ~27 | ~37 % | bright | 02:37–03:25 |
| 3 | device 2 | column inversion (C6 NLA=7) | 3 | → | 35–43 % | bright | " |
| 4 | device 2 | 39 Hz frame rate | 3 | → | 35–43 % | bright | " |
| 5 | device 2 | VDV ±0.4 V | 3 | 21.5 → 12.6 / 25.9 → 16.0 | 41 / 38 % | bright | 03:15–03:25 |
| 6 | device 2 | backlight OFF during hold | 3 | (judged by ghost) | — | bright (172) | " |
| 7 | device 1, ST7735 module | control | 3 | 81.2 → 80.8 | 0.5 % | none | 03:15 |
| 8 | device 3, used panel | modified plate | 3 | 60.3 → 58.9 | 2 % | dark (47) | 2026-11-24 12:05 |
| 9 | device 3, used panel | " | 10 | 58.2 → 57.9 | 0.5 % | dark (45) | 12:09 |
| 10 | device 3, "best" panel (newer lot) | " | 3 | 61.4 → 54.9 | 11 % | dark (51), title legible | 13:29 |
| 11 | device 3, "best" panel | " | 10 | 54.4 → 15.9 | **71 %** | **bright (89), whole UI printed** | 13:33 |
| 12 | device 3, "best" panel | by-eye run 2, stress 5 min | 5 | 45.0 → 16.0 | 64 % | bright (118), ghost band 59 | 2026-11-25 01:08 |
| 13 | device 3, **virgin panel** (same batch as 10–12, never on a 5 V plate) | qualification | 5 | **60.2 → 60.3** | **0 %** | flat, identical to its first-minute black; grey flat before and after a 10 min rest | 2026-11-25 04:50 |

## Panel histories (user, 2026-11-25 05:05)

| panel | batch | history before its measurements | result |
|---|---|---|---|
| device 2's panels (several) | older purchase | always on an unmodified rev3 primary: backlight from +5V through R21 33 Ω / Q1 | 35–43 % in 3 min, bright black, never recovered across days (but never truly blanked either) |
| "used" panel | older purchase | a few hours on the orange's 5 V plate (measured 35–43 % there), ~8 h rest, then the 3.3 V plate | 0.5–2 % on the 3.3 V plate |
| "best" panel | **newer purchase (a year later)** | time on a 5 V plate before 2026-11-24 | 11 % / 3 min, 71 % / 10 min, 64 % / 5 min on the 3.3 V plate; clean after 10 h rest; polarises again in 5 min |
| virgin panel | **same newer purchase** | never energised before 2026-11-25 04:49; only ever the 3.3 V plate | 0 % / 5 min, flat fills |

The variable that separates the virgin panel from its batch-mate is exposure to the 5 V-backlight plate.
Hypothesis under test: that plate damages the panel progressively (leaving a fast, reversible sticking response);
the 3.3 V plate does not. Tonight: 8 h soak of the virgin panel on the 3.3 V plate with haptics (`soak2.sh`).
The 5 V arm needs no further run: the user reports **5 of 5 panels from the batch failed on 5 V plates**. The 3.3 V arm is tonight's soak (n = 1); the last never-energised panel is reserved for another project.

## Overnight soak, virgin panel on the 3.3 V plate with haptics (2026-11-25 05:06–13:26, `soak2.sh`)

Per ~27-min cycle: fresh UI → 10 min static UI with a haptic every 20 s → black → W pattern 5 min with haptics →
black, grey → 10 min full rest → grey. 19 cycles, 855 haptic events. Room dark and constant 05:40–12:15, lit after.

| cycle | time | W 0 → 5 min | ghost on black after the hold (title band) | black mean |
|---|---|---|---|---|
| 2 | 05:59 | 69.6 → 69.1 | 3.8 (flat) | 4 |
| 6 | 07:44 | 59.8 → 59.7 | 9.7 | 5 |
| 11 | 09:56 | 54.0 → 53.5 | 21.1 (legible) | 7 |
| 16 | 12:07 | 48.8 → 48.6 | 30.7 (crisp) | 9 |
| 19 | 13:26 | 48.0 → 48.5 | 47.8 lit (lit clean baseline 12.7) | 105 lit |

No fade inside any 5-minute window; fresh contrast drifts −31 % over 7 h; the UI ghost accumulates through the
10-minute rests from nothing to crisp (`soak-c2-c6-c11.jpg`, `soak-c15-c17-c19.jpg`). The 3.3 V plate removes the
fast fade of the 5 V-exposed panels but not the sticking: ~10× slower, same end state. Haptics: no visible effect.
Post-soak rest curve (10/30/60 min) and repeat fade test: see RESULTS 2026-11-25 13:26 onward.

## Recovery

| what | before | after | RESULTS |
|---|---|---|---|
| 10 h 24 min full rest (DISPOFF+SLPIN+backlight off), old frame re-lit | 71 % lost, UI printed on black (13:43) | "looks clean" by eye | 2026-11-25 00:34 |
| 10 min full rest after a 5-min stress | contrast 16.0, ghost band 59 | grey field flat (band 1.1), fresh UI 44.7 (= start 45.0) | 01:08–01:25 |
| 10 min backlight off, picture still driven (protocol A) | 51.1 → 26.5 | fresh UI 21.7, black band 59.9 — **no recovery** | 01:42 (recover.log) |
| protocol round 1 (5 min stress, 10 min protocol; ghost band on black / fresh UI) | | A backlight off, driven 30.6 / 29.6 · B black fill lit 4.1 / 48.1 · C full rest 4.1 / 39.9 · D complement 18.6 / 36.2 · E white fill 0.3 / 31.7 (grey ghost 13.1) · F reset+rest 4.0 / 42.9 | 01:49–04:24 (recover-round1.log) |
| virgin panel after the 19-cycle soak: 10 / 60 min full rest | ghost band 45.7 (lit) | 45.2 after 10 min; **34.0 after 60 min — still legible**; repeat 5-min fade 42.5 → 42.6 (no fade) but fresh contrast −29 % vs qualification | 2026-11-25 13:26–14:33 |
| 4-day low-duty run (one qualification every 6 h, rest between) | | running from 2026-11-25 14:33 | longsoak.log |

## Figures

- fig1: device 2 orange panel, NVM init: W pattern at 0/60/120/180 s, then black fill.
- fig2: device 1 ST7735 control, same sequence.
- fig3: device 3 used panel, 10 min: start, end, black fill, grey field.
- fig4: device 3 "best" panel, 10 min: start, end, black fill (the whole UI printed bright), grey field.
- fig5: the stress/rest cycle: W fresh, W at 5 min, black, grey, grey after 10 min rest, fresh UI after rest.
