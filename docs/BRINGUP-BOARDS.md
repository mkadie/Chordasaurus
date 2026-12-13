# Board bring-up — rev3 primary + bottom boards on the UNO Q (written 2026-11-17)

Phase 3 of the 2026-11-15 brief. **Everything physical here is the user's; everything after
power is reached is scripted.** Read §0 first: the as-built schematics say four things the
design documents do not, and two of them change what you should expect to see.

Source of truth for every pin, net and value below: `hw/as-built/rev3/fusion/*.sch` (the
boards as ordered 2026-10-28), read on 2026-11-17 with the same XML walk that generates
`hw/pinmap.csv`. Coordinates are the board's **top-view frame** in mm, origin at the
lower-left, the same axes as `hw/as-built/rev3/fusion/{primary,bottom}_silk.png`. Seen from
below, x is mirrored (x_below = 110 − x).

Every "expected" number in this file is **reasoned from the schematic, not measured**.
The bench replaces each one; write what you measured into RESULTS.md with the date.

## 0. What the as-built boards say that the docs did not (2026-11-17)

| # | as built | what the docs said | consequence |
|---|---|---|---|
| 1 | **U4 (DRV2605L) is on +3V3** (VDD net = +3V3, EN tied to +3V3 through R31 0 Ω). | DECISIONS "Haptics" and the pin-map +5V note: DRV2605L on +5V. | Up to 85–95 mA of ERM current lands on the UNO Q's **3.3 V regulator**, whose budget is unmeasured. Watch the 3V3 rail during a click (§6.5). I²C thresholds are no longer a question. |
| 2 | **I²C4 pull-ups R15/R16 (4.7 kΩ) are DNP on purpose.** The JLC order notes (`hw/as-built/rev3/jlc/scripts/make_pack.py`) say the UNO Q already pulls these lines up with **2.2 kΩ (R2666/R2667)**. The UNO Q schematic is not on this machine, so that is a claim until §2 measures it. | pin-map note "board has 2.2k pull-ups" (right); my first draft of this row said to fit them (wrong, corrected 2026-11-17 after you asked). | Do **not** fit R15/R16. Firmware 0.1.1+ also enables the STM32's internal pull-ups (harmless in parallel) and runs the bus at 100 kHz until the §2 row "SCL1 → 3V3" reads ≈ 2.2 kΩ with the stack assembled; then 400 kHz. If the screen says "haptics: not found" with the stack on, measure that row first. |
| 3 | **Two display options share the bus.** Answered 2026-11-17: **the 12-pin FPC panel (HS20HS072RX, ST7789V2) is fitted** in DISP3; the 14-pin header is empty. DISP3 = 12-way 0.5 mm FPC for the HS20HS072RX (ST7789V2, top side). `ALI_TOUCHSCREEN` = 14-pin 2.54 mm header on the **bottom** side (1 VCC 2 GND 3 CS 4 RESET 5 DC 6 MOSI 7 SCK 8 LED 9 MISO 10 T_CLK 11 T_CS 12 T_DIN 13 T_DO 14 T_IRQ — the common 2.4" ILI9341 + XPT2046 module pinout). MISO and touch exist **only** on the 14-pin header. | pin map: XPT2046 "on the display FPC". | The FPC panel has **no MISO and no touch** (tail: 1 GND 2 CS 3 RS 4 SCL 5 SDA 6 RST 7 NC 8 IOVCC 9 VCC 10 LEDA 11 LEDK 12 GND), so the firmware cannot read its id; firmware **0.1.2** tries (ILI9341 RDID4, ST7789 RDDID) and, when nothing answers, uses the **ST7789V2 init** — which is this panel. `get_info` and the screen's second line say so ("ST7789? id=000000" is the expected, healthy reading on this build). Its backlight is +5V → R21 33 Ω → LEDA, LEDK → Q1 under TFT_BL, so the `backlight` command works and the backlight lighting *is* t_screen. (A 14-pin module in the other position would be detected and run as ILI9341; its backlight is hard-wired to +3V3 through the "BACKLIGHT" 0 Ω jumper.) |
| 4 | The sketch's `sketch.yaml` does not set the **Startup mode**, so the core default "Wait for Linux" applies. | DECISIONS: STM32 owns the screen from power-on (Immediate mode). | Expect the status screen **~15–25 s after power**, when Linux raises its ready line (RESULTS 2026-10-07: 15.4 s), not within a second. §7 tries Immediate mode once §6 passes. |

Also already known and still true: **PA8 carries MCO1** (12 MHz) from boot until the firmware
switches it off; it reaches the touch IRQ only through R37 1 kΩ, so nothing is at risk, but
§6.5 checks the clock is really gone.

### Designators → signals (for the checklists below)

| primary switch | signal | position (top view) | | bottom switch | signal |
|---|---|---|---|---|---|
| SW1 | DOT1 | left column, lowest | | SW11 | DOT1 |
| SW2 | DOT2 | left column, middle | | SW12 | DOT2 |
| SW3 | DOT3 | left column, top | | SW13 | DOT3 |
| SW4 | DOT7 backspace (left pinky) | top-left corner | | SW14 | DOT4 |
| SW5 | DOT4 | right column, lowest | | SW15 | DOT5 |
| SW6 | DOT5 | right column, middle | | SW16 | DOT6 |
| SW7 | DOT6 | right column, top | | SW17 | DOT7 backspace |
| SW8 | DOT8 enter (right pinky) | top-right corner | | SW18 | DOT8 enter |
| SW9 / SW10 | SPACE_L / SPACE_R (thumbs) | bottom row | | | |

Bottom board, header pin per key: D4 DOT1 · D5 DOT2 · D6 DOT3 · D7 DOT4 · D9 DOT5 · A2 DOT6 ·
A3 DOT7 · A4 DOT8. Every key is one switch to GND with a 100 kΩ pull-up and 100 nF.

### Probe points on the primary (top side unless stated)

| name | (x, y) | net | use |
|---|---|---|---|
| TP9 | (38.9, 37.2) | GND | the ground clip for everything |
| 3V3_SWITCHED1 | (38.9, 22.0) | +3V3 (through R31 0 Ω) | 3.3 V in / measure |
| SCL1 / SDA1 | (38.9, 33.4) / (38.9, 29.6) | I2C4_SCL / SDA | scope the bus |
| INT1 | (38.9, 25.8) | DRV2605L IN/TRIG (R18 4.7 kΩ to GND) | unused in v1 |
| TP1 / TP6 | (54.7, 27.1) / (54.7, 32.1) | MOTOR+ / MOTOR− | motor resistance, drive waveform |
| TP7 / TP8 | same x, y, **bottom side** | MOTOR+ / MOTOR− | same, from below |
| R21 (1206) | (57.2, 41.9), vertical | +5V on one end, LEDA on the other | **5 V in**: the end that reads 0 Ω to C14's +5V pad |
| C14 (0805) | (70.4, 22.1), beside U2 | +5V / GND | 5 V measure |
| J1A = JMISC plug, bottom side | pin 1 at (45.6, 60.6); pitch 1.27; odd pins on y = 60.6, even on y = 56.5 | | position 27 = pins 53/54, 28 = 55/56, 29 = 57/58, 30 = 59/60, at the end **away from the pin-1 dot** |
| J1B = JMEDIA plug, bottom side | pin 1 at (45.6, 13.7) | only GND and +3V3 used | mechanical anchor |

JMISC rails: **53, 55 = +3V3 · 54, 56 = +5V · 57 = +1V8 (NC on our board) · 58 = GND · 59, 60
= VCOIN / VBAT (NC)**. GND also on 26, 27, 35, 44. Line-out on 32 / 34.

## 1. Visual inspection (both boards, unpowered)

Loupe or phone macro. Tick each line; anything you cannot tick, photograph and send.

**Primary, top side**
- [ ] 10 switches SW1–SW10 flat, all four pads wetted; ENC1 pins soldered, shaft straight.
- [ ] U4 (MSOP-10, (46.7, 29.6)) and U2 (MSOP-8, (73.2, 26.9)): pin-1 dot where the silk dot is, no bridges between the 0.5 mm leads. JLC's own note said to check orientation on **U2, U4, Q1, DISP3, U$14 and the switches** in their preview — if that check was never done, do it now with the silk PNG beside you.
- [ ] U$14 (the ERM motor, (61.7, 29.6)): both pads wetted, the eccentric weight spins free (flick it with a toothpick), nothing within ~2 mm of it.
- [ ] DISP3 (FPC connector, (55.1, 50.8)): actuator intact, closes fully, 12 contacts straight.
- [ ] SPK4 (speaker, THT, centred (55.1, 11.9)): soldered, polarity "+" at FB1's side.
- [ ] Empty **by design**: R35, R15, R16, DISPLAY, DISPLAY1 (the two 4-pin OLED headers), JSPI, the test pads.
- [ ] Nothing else empty. Compare against `braille-q-primary-rev3_BOM_JLC.csv` if in doubt (67 SMT + 2 THT).

**Primary, bottom side**
- [ ] J1A and J1B: all 120 joints wetted, no bridge between neighbours, posts straight and all at the same height (sight along the row). Pin-1 dots on the silk at the right end of each plug.
- [ ] ALI_TOUCHSCREEN header (55.1, 81.5): fitted or not — **tell me which**. If fitted: straight, soldered on the top side.

**Bottom board**
- [ ] SW11–SW18, R17–R24, C17–C24 present, pads wetted.
- [ ] J4A–J4D headers: inserted from the **UNO Q side**, soldered on the component side, all four strips perpendicular (use the UNO Q itself as the jig when soldering: plug the headers into the UNO Q's female headers, drop the board on, solder two end pins per strip, check, finish — UNO Q unpowered).

## 2. Resistance checks (unpowered)

Meter on Ω, then on diode. Black lead on TP9 (GND) unless the row says otherwise.

| measure | expect | stop and report if |
|---|---|---|
| +3V3 (3V3_SWITCHED1) → GND, Ω | climbs past 10 kΩ as the 2 × 10 µF charge; diode mode one way ≈ 0.4–0.7 V (U4 / display body diodes) | **< 1 kΩ** steady |
| +5V (C14 / R21 end) → GND, Ω | climbs past 10 kΩ (C14, C33, C35); diode mode ≈ 0.4–0.7 V | **< 1 kΩ** steady |
| **SCL1 → 3V3_SWITCHED1 and SDA1 → 3V3_SWITCHED1, Ω, with the stack assembled and unpowered** (red on the SCL1/SDA1 pad, black on 3V3_SWITCHED1) | ≈ **2.2 kΩ** each: the UNO Q's R2666/R2667 (§0 item 2). Primary alone, off the UNO Q: > 1 MΩ | > 100 kΩ with the stack on — then the UNO Q has no pull-up and R15/R16 *do* need fitting; tell me and I drop the clock to stay at 100 kHz |
| +3V3 ↔ +5V | open (> 1 MΩ) | **anything < 100 kΩ** — this is the J1 positions 27–28 bridge check; a bridge here feeds 5 V into the UNO Q's 3.3 V rail |
| J1A pin 57 (+1V8, NC) ↔ 56 and ↔ 58 | open | any continuity — a bridge puts 5 V or GND on the UNO Q's 1.8 V rail |
| J1A pins 59, 60 ↔ anything | open | continuity |
| motor: TP1 ↔ TP6 | **32 Ω ± 6** (the KOTL ERM's terminal resistance) | open (bad motor joint) or < 10 Ω |
| speaker: SPK4 "+" ↔ "−" pads | ≈ 7–8 Ω (8 Ω + two beads) | open or < 3 Ω |
| R21 across its pads | 33 Ω | — |
| FPC display fitted: LEDA ↔ LEDK (DISP3 pins 10 ↔ 11), diode mode | white LED, Vf 2.8–3.2 V — many meters read OL above ~2 V; OL is not a failure | 0 V (shorted) |
| each **bottom** key: header pin (D4, D5, D6, D7, D9, A2, A3, A4) → GND | open; **0 Ω while that key is held** — this proves pull-up order and switch for all 8 keys at once | wrong key closes it |
| each **primary** key: switch pin A → GND | open; 0 Ω held | always 0 Ω |
| encoder: ENC1 A → C and B → C while turning slowly | toggle open / closed, 30 detents per turn | stuck |

Record the first six rows as numbers in RESULTS.md, not as ticks.

## 3. J1 — the mate test (UNO Q unpowered, nothing else connected)

The mated height of FTSH-130 + FLE-130 was never found in a datasheet (DECISIONS "Unverified"),
so this is where **h_j1** gets measured.

1. UNO Q alone, JMISC face up: find its **tallest part** on that face (the RF shield can is the
   candidate) and measure its height above the UNO Q's board surface with calipers. Write it down.
2. On the primary's bottom side, measure the tallest part near the plugs (the ALI header if fitted,
   otherwise the plug posts themselves).
3. Dry-fit: primary over the UNO Q, both plugs aligned with the pin-1 ends matching (the UNO Q's
   JMISC/JMEDIA silk shows pin 1). Press evenly on the board over both plugs until they seat. It
   should take a firm, even push and end with no rock. **If it stops short, do not force it:** look
   for the shield can touching the primary, or a bent post.
4. **h_j1** = the gap between the primary's bottom surface and the UNO Q's top surface, mated.
   Calipers (depth rod or outside jaws on the board edges minus two board thicknesses) at
   **three places**: beside J1A, beside J1B, and at the corner farthest from the plugs. Three equal
   numbers = seated flat; a larger far-corner number = tilted, re-seat.
5. Unmate by rocking along the plug's long axis, never by prying one end.

Report: tallest-part heights (both boards), h_j1 ×3, and whether seating felt definite.

## 4. First power WITHOUT the UNO Q — primary board, bench supply

Two channels (or one channel twice). Clip black to TP9. Current limits are set so that a fault
cannot cook a 0.5 mm-pitch part; expected currents are **reasoned** and may be off by a factor
of two, which is still far below the limits.

| step | apply | limit | expected current | expected voltages |
|---|---|---|---|---|
| 1 | **3.30 V** at 3V3_SWITCHED1 | 100 mA (**300 mA** if the 14-pin ALI module is fitted: its backlight is hard-wired to 3V3 and will light at once) | FPC display: **< 10 mA** (DRV2605L at power-on standby + ST7789 sleep-in + nothing on the pull-ups). ALI module: 50–120 mA, backlight lit | C22 (U4 VREG) ≈ the DRV2605L's internal regulator (a volt-something; read the datasheet number before calling it wrong); SCL1/SDA1 ≈ 0 V (no pull-ups fitted, no master); Q1 gate 0 V |
| 2 | add **5.00 V** at R21's +5V end (or C14's +5V pad) | 50 mA | **< 1 mA**: PAM8302A in shutdown (R32 holds SD low), Q1 off (R30), backlight dark | U2 pin SD = 0 V; U2 VDD = 5.0 V |
| 3 | leave both on 2 min | — | unchanged | touch U4, U2, R21, Q1: all cold |
| 4 | optional, FPC display only: short Q1's gate (R14's TFT_BL side) to 3V3 through 10 kΩ | 3V3 150 mA | +5V jumps by ≈ **60 mA** ((5 − 3.0) / 33 Ω), backlight lights evenly | — |

Stop if a limit trips, anything warms, or a voltage is more than 10 % off. Bottom board: nothing
to power; if you like, 3.3 V at its +3V3 pin with a 20 mA limit reads ≈ 0 mA.

**Why the primary before the UNO Q:** a rail short found here costs a PCB. Found after mating,
it costs the UNO Q's regulator.

## 5. The stack

Order from the bottom: **bottom board** (keys facing down/out) → **UNO Q, flipped** (UNO headers
down into the bottom board, JMISC face up, **USB-C at the user edge**, pose C) → **primary** on J1.
M3 through the four UNO holes; the hole at (51.3, 15.2) in the UNO Q's frame sits under the
speaker, so that screw head needs room or goes in from the other side.

Measure and report:
- **h_hdr** = gap bottom-board top surface ↔ UNO Q bottom surface with J4 fully mated (calipers at two corners).
- **disp_top** = height of the display glass's top face above the primary's top surface (FPC display folded under: measure at the glass, not the FPC).
- total stack thickness, outer face to outer face (the "24 mm" in `mech/bottom-key-feel` was a guess; this replaces it).

Power the stack only through the **UNO Q's USB-C**, from a 5 V / 3 A supply through a **USB
power meter**, or a bench supply at 5.0 V with a 2 A limit on a USB-C breakout. Do it twice:

| config | watch | expect |
|---|---|---|
| UNO Q + bottom board only (no primary) | peak current during boot, idle current after the desktop is up | the baseline; write both down |
| full stack | the same two numbers | idle **+ ≤ 150 mA** over baseline (FPC backlight ≈ 60 mA, display logic, DRV2605L standby); a haptic click adds ≈ 85 mA for its duration |

If the full stack's idle delta is above ~300 mA, power off and go back to §2.

## 6. Firmware on the real boards — in order, with what you should see

Firmware **0.1.2** is flashed by `arduino-app-cli app start ~/chord_braille/app/chord-braille`
on the UNO Q (it stops whatever app runs). The sketch stays in the STM32 after that; the Python
relay only runs while the app runs.

**The MCU probes the display only at reset.** If the primary board is inserted while the UNO Q
is already running, the screen stays blank until the STM32 restarts: `app restart` (1 min 12 s,
reflashes) or a power cycle. The DRV2605L is re-probed every 5 s, so haptics recover on their
own; the display does not.

### 6.1 Power-on, stopwatch in hand
1. Start the stopwatch at the moment VBUS is applied.
2. **t_screen**: the backlight lights and "chord braille / fw 0.1.2" appears. Expected ≈ 15–25 s
   (§0 item 4). Note it. The line under the title reads **"fw 0.1.2 ST7789? id=000000 clr NNN ms"**:
   the init in use (the "?" means nothing answered on MISO, which is correct for this panel),
   the id bytes read, and the measured time of one full 240 × 320 clear through the bit-banged
   bus (107 ms measured 2026-11-17). The clear time is the "bit-bang throughput" bench item.
3. The screen shows "haptics ok" or "haptics: not found" in the bottom line. Not found → §2's
   SCL1/SDA1 → 3V3 row (§0 item 2), then §6.3.
4. Press keys: the key boxes on the screen turn amber while held, **without Linux doing anything**.
   Turn the encoder and press it: "Last" shows `enc 1`, `enc press`.
5. Nothing on the screen, or garbage, or mirrored/inverted colours: read me the `get_info` line
   from `app logs` ("STM32 firmware 0.1.2 … display=…"). On this panel the expected reading is
   `init=ST7789 detected=unknown … miso=floating`. Backlight on but no text → the tail is in
   the wrong way round or not latched (DECISIONS "HS20HS072RX": folded tail, contacts down,
   pin 1 at the −x end; straight tail reverses the order — the dual-contact connector makes
   both *mechanically* fit). Washed-out / negative colours → the panel wants inversion the other
   way; mirrored → MADCTL. To try the ILI9341 init without a reflash send `set_display`:
   `./hil shell` → `~/.local/share/chord_braille/venv/bin/python -c "import sys; sys.path.insert(0,'chord_braille/aac/app'); from bridge_keys import BridgeKeys; import time; bk=BridgeKeys(); time.sleep(2); bk.poll(); bk.send('set_display','ST7789')"`
   (the relay must have sent a hello first; `boardcheck` does the same wait).

### 6.2 Link to the desktop side
```bash
./hil check                       # board reachable (uno-q.local)
# governor to performance over the adb root shell (RESTART.md) — every boot
./hil run 'arduino-app-cli app ps' # chord braille should be running; else app start
./hil shell                       # then on the board:
~/.local/share/chord_braille/venv/bin/python ~/chord_braille/bin/boardcheck
```
`bin/boardcheck` listens where the relay sends (UDP 5058 on the UNO Q host), waits for the
relay's hello, then **walks every input and every command** and writes
`~/.local/share/chord_braille/boardcheck-YYYYMMDD-HHMM.json`. Run it in `./hil shell` (it asks
yes/no questions on the terminal). It does, in order:

| step | you | it checks |
|---|---|---|
| boot | nothing (or power-cycle the STM32 when asked: not needed) | `boot` event, haptics flag |
| 18 keys | press and release the key it names | right set + dot for each; one press = exactly one down and one up (extra edges = debounce failure); press duration; relay delay above best case |
| encoder | one slow full turn CW, then CCW, then press | **30 steps** per turn each way, sign, switch press/release |
| haptics | say whether you felt each of 6 effects; autocal | effect ids 1, 4, 7, 10, 12, 14; autocal diag result |
| backlight, flip | say what the screen did | `backlight`, `flip` commands |
| amp | listen at the speaker | `amp_enable` true → a soft pop/hiss is normal, silence is also fine (no audio source yet); false → silence |
| bottom_enable | press a bottom key while disabled | no event arrives; then re-enabled |

At the end it prints a pass/fail table and **p50 / p95 / max** of the relay delay and press
durations. Everything goes to RESULTS.md, with the JSON path.

### 6.3 What "fail" looks like and what it means
- Wrong dot for a key → the routed order differs from the schematic (unlikely: pins.h is generated from it) or two keys are swapped on the silk. Note which; the firmware table is one line to fix.
- A key never arrives → open joint or a bridge to GND (it would read "down" at boot: the screen shows it amber from power-on).
- Three or more edges per press → bounce through the 4 ms debounce; raise `DEBOUNCE_MS` **only** after seeing the number, the test caps it at 5.
- Encoder gives 15 or 60 per turn → `ENC_TRANSITIONS_PER_DETENT` wrong for this part; gives ~30 but drops some → RC or ISR timing; note the exact count.
- Haptics "not found" → the SCL1/SDA1 → 3V3 resistance (§2, §0 item 2: the UNO Q is supposed to supply the pull-ups), then U4 orientation, then scope SCL1 during a `haptic` command.
- `backlight` does nothing → on this build (FPC panel) that is a fault: Q1, R14, R30, or TFT_BL on JMISC 5. (`boardcheck` only records "n/a" when the firmware reports a detected ILI9341, i.e. a 14-pin module.)
- **Backlight dark, but it *flashes* on key presses / redraws** → the **FPC tail is in reversed** (seen 2026-11-17). Reversed, the 12 contacts pair end for end: LEDA (10) lands on RS (3) and LEDK (11) on CS (2), so the LEDs light only while pixels are written; VCC/IOVCC (9/8) land on SCL/SDA (4/5), so the panel is being *powered through GPIOs* — fix it before more bench time. Confirm without a meter: `backlight` off/on changes nothing, `flip` (full repaint) gives a ~0.1 s flash, `set_status` a flicker. Fix: open the DISP3 actuator, reinsert the tail **folded 180° at the module edge, display face up over the board, contacts facing down, FPC pin 1 at the −x end**; a straight tail (glass hanging off the −y edge, contacts up) is the reversed one. Then power-cycle or reflash (the panel is probed only at reset). Only if `backlight` off/on changes nothing *and* nothing ever flashes is it Q1 / R14 / R30 / JMISC 5.

### 6.4 Latency, the number that matters
`boardcheck` reports the relay delay as *above best case*: the MCU stamps every edge with its own
millis(), the host maps it with a running-minimum offset, so what is left is queueing in the
container and the UDP hop. It cannot see the absolute MCU → host path; that was measured at
9 ms round trip for a Bridge call and 1.2 ms for the UDP hop (RESULTS 2026-11-16). The chord
spread itself is measured on the MCU and is immune to both.

### 6.5 Bench items that need a meter or scope (while the stack runs)
| item | where | expect |
|---|---|---|
| MCO1 off | R37's PA8 side (TOUCH_IRQ_R), DMM DC | steady 3.3 V (pull-up); ≈ 1.6 V means the 12 MHz clock is still on |
| I²C4 really on PF14/PF15 | scope SCL1 while `boardcheck` plays an effect | 100 kHz bursts; flat = still on PD12/PD13 or no pull-up |
| 3V3 rail under a click | DMM min/max or scope on 3V3_SWITCHED1 during the haptics step | dip < 100 mV. A larger dip is the §0 item 1 finding: note the number |
| bit-bang clock rate | scope DISP3 pin 4 (SCL) / ALI pin 7 during a redraw | a few MHz; the "clear NNN ms" on the screen is the same thing without a scope |
| amp quiescent | +5V current with `amp_enable` true, no signal | a few mA |

## 7. Immediate startup mode (after §6 passes)

> **2026-11-19: DONE, measured.** The App Lab app is now sketch-less (the daemon then neither
> reflashes nor resets the MCU, RESULTS 2026-11-19 14:03); the firmware lives in
> `firmware/chord-braille/`, is built on the dev machine by `tools/fw/build.sh` with
> `wait_linux_boot=no` and flashed on the board by `bin/flash-immediate`. Firmware 0.2.0 runs
> `Bridge.begin()` on its own Zephyr thread after a 30 s wait (the ready GPIO's STM32 pin is
> unknown), so keys/screen/haptics run from ~1 s after power and the device can speak at ~34 s
> (RESULTS 2026-11-19 14:14). The daemon's own path (`wait_linux_boot=app`, ~50 s) is what you get
> if a `sketch/` folder is put back into the app.


Change `fqbn: arduino:zephyr:unoq` to `fqbn: arduino:zephyr:unoq:wait_linux_boot=no` in
`app/chord-braille/sketch/sketch.yaml`, `app start` again, power-cycle, stopwatch: **t_screen**
should drop from ~20 s to ~1 s. Then watch for the one risk: whether `Bridge.begin()` before
Linux is up blocks the loop (keys stop lighting on the screen until Linux arrives) or fails
later (no `boot` event when the relay starts). Both outcomes are a result; record them. The
screen is drawn before `Bridge.begin()` on purpose, so even the bad case shows a screen.

## 8. The four numbers the case is waiting for

| number | definition | how |
|---|---|---|
| **h_j1** | primary bottom surface ↔ UNO Q top surface, J1 mated and seated flat | §3 step 4, three places |
| **h_hdr** | bottom-board top surface ↔ UNO Q bottom surface, J4 mated | §5, two corners |
| **disp_top** | display glass top face ↔ primary top surface | §5 |
| **finger reach** | with the real stack held in grip B (fingers under, thumbs on top, palms on the side faces): for each finger of each hand, the distance from the side face to the fingertip pad centre on the bottom face, and whether it lands on its key (DOT1–3 / DOT4–6, pinkies on backspace / enter) without stretching | pencil marks on tape on the bottom face, then a ruler; do it for your hand and for anyone else's you can borrow, note hand size S/M/L |

Report all four with the total stack thickness; the feel models assumed 24 mm.

## 9. Record keeping
- Numbers → `RESULTS.md`, dated, with what was measured (not just pass/fail).
- `boardcheck` JSON → keep on the board and `./hil pull` a copy into `results/` (gitignored? check; if not, commit it: it is small).
- Anything from §0 that the bench contradicts → DECISIONS.md, same day.
- End of session → RESTART.md.

## 10. What to tell me before §6
1. ~~Which display is on the board~~ Answered 2026-11-17: the 12-pin FPC panel (HS20HS072RX,
   ST7789V2) in DISP3. (First answer said 14-pin; corrected by the user the same session.)
2. ~~ALI_TOUCHSCREEN header fitted or not~~ (empty). J4 headers soldered or not.
3. The §2 numbers (now including SCL1/SDA1 → 3V3) and the §4 currents. §4 is moot if the stack
   is already inserted; then §5's USB meter numbers stand in for it.
4. h_j1 and whether it mated cleanly. Answered 2026-11-17: **only one of the two plugs is
   populated, and it is inserted.** For the firmware that has to be **J1A = JMISC** (pin-1 dot at
   (45.6, 60.6), the plug nearer the encoder end): every signal and both power rails are on it;
   J1B = JMEDIA carries only GND and +3V3 and was the mechanical anchor. If the screen comes up,
   it is the right one. Mechanically the primary now hangs on one 60-pin plug: measure h_j1 beside
   J1A and at the far corner, and expect the far corner to sit lower — that number goes to the
   case (a standoff at the JMEDIA position).

## 11. Device 2 (2026-11-21): second UNO Q + a 1.8" ST7735 module on the ALI_TOUCHSCREEN header

The second unit is a new (unset-up) UNO Q with a second rev3 primary and the **through-hole
1.8" TFT module** ("1.8 TFT SPI 128*160 V1.1", red PCB, SD slot on the back, 8-pin row + 4-pin
SD row) instead of the FPC panel. Its 8-pin row plugs into **ALI_TOUCHSCREEN pins 1-8** on the
bottom side of the primary. Read from the as-built schematic (not measured):

| ALI pin | net | module pin | MCU | note |
|---|---|---|---|---|
| 1 | +3V3 | VCC | — | the module's own LDO sits between VCC and the panel; with 3.3 V in it runs at (or just under) its dropout. If the panel is dim or blank with the firmware otherwise alive, bridge the module's J1 (regulator bypass) — tell me first, I want the measurement |
| 2 | GND | GND | — | |
| 3 | TFT_CS | CS | PE2 | |
| 4 | TFT_RST | RESET | PC9 | |
| 5 | TFT_DC | A0 | PE4 | |
| 6 | TFT_MOSI | SDA | PE6 | write-only on this module: **no MISO**, so the id read finds nothing (expected) |
| 7 | TFT_SCK | SCK | PE5 | |
| 8 | LED | LED | — | hard-wired to +3V3 through the BACKLIGHT 0R jumper: **always on, the `backlight` command does nothing** (`boardcheck` records n/a) |

Pins 9-14 (MISO, touch) stay empty. The module's row reads LED SCK SDA A0 RESET CS GND VCC from
its pin 1, i.e. the header's order reversed, so with VCC on ALI pin 1 the row lines up one-to-one.
Logic is 3.3 V on both sides; the panel's own VCC is the LDO's output.

**Firmware.** `TFT=st7735 tools/fw/build.sh` → `.build/fw-st7735/` (define `TFT_DEFAULT_ST7735`:
init as ST7735 when nothing answers, 128x160, compact layout). Flash with `bin/flash-immediate` on
device 2 (`HIL_ENV=.hil-2.env ./hil raw '~/chord_braille/bin/flash-immediate /tmp/fw'`). The
expected `get_info` line is `display=ST7735 init=ST7735 detected=unknown id_ili=000000
id_ili_direct=000000 id_st=000000 miso=floating`. Screen: "chord braille" and the fw line at the
top, Mode at scale 2, Speech, two rows of eight 13-px key boxes, the thumb bars, Last, haptics.

**If the picture is wrong** (no reflash, from the relay / `boardcheck`'s `bk.send`):
- red and blue swapped → `set_display "ST7735B"` (black tab, RGB order);
- a one-pixel noise stripe at the top or left edge → `set_display "ST7735G"` (green tab, RAM offset 2/1);
- upside down → `flip true`; mirrored → `tft_cmd "36 48"` style MADCTL trials (bits MY 80, MX 40, MV 20, BGR 08);
- blank with the backlight on → `tft_cmd "23"` (ALLPON) proves CS/DC/SCK/SDA reach the chip; if even
  that stays blank, check ALI pin 3-7 continuity to the module and the LDO output (J1 note above).

**New UNO Q, first contact** (what device 1 needed, RESULTS 2026-11-16, in order):
1. Power it from its own 5 V supply; network over a USB-Ethernet dongle on the house LAN (adb on
   TCP 5555 is open on the stock image; SSH is installed but has no host keys and is disabled).
   Both units are called `uno-q`; if device 1 is on, mDNS renames the newcomer `uno-q-2.local`.
   Set device 2's hostname to `uno-q2` once in (`hostnamectl set-hostname uno-q2` as root) so the
   two never swap under `hil`.
2. From the Ventuno: `~/.arduino15/packages/arduino/tools/adb/32.0.0/adb connect <ip>:5555`, then
   `adb shell` (root): `ssh-keygen -A; systemctl enable --now ssh`; `passwd arduino` is typed by the
   user. Then `ssh-copy-id arduino@<ip>`, write `.hil-2.env` (BOARD_USER/BOARD_HOST/BOARD_MDNS),
   `HIL_ENV=.hil-2.env ./hil check`.
3. Root steps over adb: the apt line from `setup/unoq/install.sh`, `loginctl enable-linger arduino`,
   the root units it installs. Then `HIL_ENV=.hil-2.env ./hil push` and
   `HIL_ENV=.hil-2.env ./hil run 'SUDO=: setup/unoq/install.sh'`; `arduino-cli lib update-index`
   once; copy the 66 MB hs10k TTS cache from device 1 or the Ventuno instead of a 13-minute fill.
4. `arduino-app-cli app start ~/chord_braille/app/chord-braille` (sketch-less app, 906 MB image
   pull the first time), `properties set default` (path form), then the firmware above.
