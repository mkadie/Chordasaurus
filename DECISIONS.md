# chord_braille — what is decided, and where it collides with what this repo measured

Added **2026-10-07** (claude.ai Contests project, from the Drive handoff). PLAN.md
still owns the unknowns; this file owns the decisions and their sources.

**Authority:** the decision records on Drive, `claude/braille-device/decisions/`
(DR-001 … DR-005, DR-006/007 to come). The 2026-10-07 handoff is copied verbatim
to `docs/decisions/` so a session without Drive access can read it. **Where the
handoff and an older DR disagree, the handoff wins.** Audio (DR-003/004) is
tracked separately and is not summarised here.

## Schedule (2026-10-13)

Freeze ~20 Oct, test boards ordered that week (CONTEST.md). Freeze-blocking:
JMISC pin map, bottom-board pin map, schematic, both board outlines (variant B),
footprints (TFT, OLED DNP, motor, speaker, socket). Not freeze-blocking (power
bank, firmware, tuning): boot timing, current draw, DSP, vocabulary.

## Decided 2026-10-07

| area | decision | basis |
|---|---|---|
| product | pocket **chord keyboard + AAC**; on-device speech (Piper), no cloud | handoff |
| braille direction | **input only** — no refreshable cells | handoff (answers PLAN unknown 2) |
| encoding | **Perkins** 6 dot keys + space default; encodings are software config; liblouis table + Piper voice per language | handoff |
| claim discipline | "multiple encodings" only if ≥2 selectable on the device; "multilingual" only if one non-English table + voice demonstrated | handoff |
| grip | **fingers on the bottom, thumbs on top** | hands-on, printed cases |
| keys | top set (desk) + **recessed bottom set** (hand-held); thumbs = space; **pinkies = backspace / enter, outboard** | hands-on, printed cases |
| front thumb buttons (DR-005) | **probably superseded** — re-test, then mark it | handoff |
| board stack | PRIMARY board on **JMISC + JMEDIA** (TFT, top keys, space, speaker) · UNO Q **flipped** · BOTTOM board on **UNO headers** (bottom keys). No inter-board cables | handoff → DR-006 |
| key wiring | top and bottom keys on **separate STM32 pins, ORed in firmware** (top vs bottom distinguishable; bottom disable-able on a desk; mode use logged) | handoff |
| power v1 | **external 5 V USB-C power bank**; v2 hook = unpopulated ideal-diode / power-path footprint on JMISC 54/56 (5V_USB_VBUS) | handoff → DR-006 |
| BLE HID | **three settings: Off (default) · On this session (reverts to Off at next boot) · On at every boot (behind an "Are you sure?" screen)**. Shown working at the event, not relied on; wired USB stays the primary host link | T-Rex, 2026-10-07 (later) |
| haptics | **haptic feedback driven by the STM32**, live from power-on — works before speech is ready | T-Rex, 2026-10-07 (later) |
| instructions | **extensive on-device instructions** — embedded, not a separate manual | T-Rex, 2026-10-07 (later) |
| screen owner | **STM32 drives the TFT** from power-on: start/info screen, Mode select, backend-ready status. Linux takes over content only once ready | T-Rex, 2026-10-07 (later) |
| boot assumption | **assume the STM32 comes up fast enough** to own the start screen (Immediate startup mode). Boot lab verifies; see collision 4 | T-Rex, 2026-10-07 (later) |
| rotary encoder | **press with no rotation = flip screen 180°** (desk ↔ hand-held upside-down). **Rotate = open menu**; press = select; menu times out after 15–30 s and the button reverts to flip | T-Rex, 2026-10-07 (later) |
| event UX | the **screen carries the state** — what mode, what the device is doing, whether speech is ready | T-Rex, 2026-10-07 (later) |
| training mode | Explore · Learn · Practice · Adaptive drill · Chord-timing calibration · audio-only and screen-led paths; booth metric = 60 s "type your name" | handoff → DR-007 |

## Collisions — resolve in DR-006 / DR-007, do not pick the convenient half

1. **RESOLVED 2026-10-07 (later): BLE is opt-in, off by default.** The scale
   constraint rules out BLE as a *dependency*, not as a feature. Nothing
   functional may need it; wired USB remains the primary host link. Open
   detail **decided**: Off (default) / On this session / On at every boot behind a
   confirmation. The confirmation screen should say why — shared radio, a hall
   full of units — so the user who picks it knows the trade. **Unverified:** BLE HID
   peripheral (HID-over-GATT) on the stock image via BlueZ in userspace — no
   kernel rebuild allowed. BLE needs Linux, so it is never available before
   backend-ready.
2. **"PC → HID" (handoff) vs no `f_hid` on this kernel (RESULTS 2026-10-06).**
   The repo's recommendation is a companion HID board, *because device mode costs
   the USB-A ports*. **Reasoning, not measurement:** the product as now decided
   has no USB-A peripherals — keys, TFT and audio all hang off the STM32/JMISC —
   so that cost may not apply to the product, and **FunctionFS HID on the UNO Q
   itself** comes back into play. Still blocked on the UDC bind (needs the WiFi
   or UART control path). This decides whether a companion MCU is in the BOM, so
   it is a **pre-freeze** item.
3. **Boot time.** T-Rex's recalled "~22 s" matches `systemd-analyze` **23.2 s**
   (RESULTS 2026-10-07) — which is a **floor** that cannot see PBL/XBL/ABL, not
   power-on to Linux. The Linux-ready line went high at **~15.4 s on the kernel
   clock** (reasoning: clock assumed to start with firmware). No Pico-timed
   number exists yet. Quote none of these as "the boot time".
4. **DECIDED AS AN ASSUMPTION 2026-10-07 (later): Immediate mode, STM32 owns
   the start screen.** Still true: **Immediate skips the loader's LED-matrix
   boot animation**, so any LED "starting" glow is the sketch's job. Still to
   verify on the boot rig: that the sketch runs and drives SPI **before
   `arduino-router` is up** (the core requires `Arduino_RouterBridge`; whether
   a bridge call before Linux-ready blocks is unknown). Fallback if Immediate
   disappoints: the start screen still works, it just appears later.
5. **There is no software off switch.** `systemctl poweroff` **reboots** this
   board (RESTART.md, measured 2026-10-07). On a power bank, "off" means pulling
   the cable or a physical switch in the power path. DR-006 must choose one;
   suspend/resume (boot-lab phase 3) is the usability lever either way.
6. **DR-002 pinkies = dot 7/8 in line** vs handoff **outboard backspace/enter**.
   Handoff wins. DR-002's key insets and bar orientation were derived for the
   B-vertical edge-curl grip and need re-deriving for fingers-on-bottom; the
   19.05 mm pitch probably survives.
7. **DR-002 18650 under the left column** is v2 only now.
8. **DR-005 wired its front buttons in parallel only because GPIO was 20/20.**
   That limit no longer binds; if the re-test keeps the buttons, give them their
   own pins.

## Start-up and UI flow (2026-10-07, later — feeds DR-007)

1. Power on → STM32 draws the **start/info screen** immediately: product name,
   current Mode, and **"Speech: starting…"**.
2. User can open the menu (rotate) and pick **Mode** while Linux boots. Mode is
   software configuration: encoding (Perkins default), training stage,
   host link (USB HID / BLE — off by default), language when it exists.
3. Linux-ready **and** the backend (Piper loaded) → STM32 shows **"Speech
   ready"** and hands the chosen Mode to Linux over the bridge. Mode lives in
   STM32 flash so it survives power-off and is valid before Linux exists.
4. Encoder press with no rotation, any time the menu is closed → flip screen.

**Open points for DR-007 (questions, not decisions):**

- **DECIDED: the flip is display-only.** Keys never remap. Each key set's dot
  map is fixed by where the fingers land in that grip; thumbs stay on top on
  the space keys in both orientations. Flipping the screen is the only change.
- **DECIDED: encoder detent threshold.** At least one full detent opens the
  menu, so a press that wobbles the knob still flips. Timeout restarts on every
  encoder action; the menu has an explicit Exit.
- **DECIDED: haptics from the STM32** give pre-ready feedback, so the
  screen-only menu before speech is no longer the only channel. Blind-user
  pre-ready path = stored Mode + haptic confirmation.
- **Nice-to-have, configuration item:** auto-flip offer on the first bottom-key
  chord (firmware already knows top vs bottom set).

### Haptics — hardware, so pre-freeze

**Chosen 2026-10-07 (T-Rex), stock checked on LCSC that day:**

| part | LCSC | stock 2026-10-07 | note |
|---|---|---|---|
| **DRV2605L** haptic driver, MSOP-10 | C425927 (DGST, 250 reel) · C527464 (DGSR, 2500 reel) | 580 · 58 | same die, reel size differs. 638 total < 750 production units |
| **KOTL Z3OC1T8219731** SMT ERM motor, 4 × 3 mm | (T-Rex) | ~11k | spec MX-S-21-003 rev A1, 2026-05-26 |

**The motor is an ERM, not the LRA proposed earlier.** The DRV2605L drives
both; use its **ERM mode and ERM effect library**, with overdrive and active
braking to cover the ERM's slower spin-up and stop.

Motor facts from its spec (MX-S-21-003):

- rated **2.7 V**, use range **2.3–3.2 V**, starting voltage **≤ 2.3 V**
- rated current **≤ 85 mA**, stall **≤ 95 mA**, terminal resistance 32 Ω ± 6
- 14 000 ± 2 500 rpm; eccentric weight R1.7 mm, ~0.24 g; motor ~0.6 g
- reflowable: peak 250 ± 10 °C ≤ 5 s, joint max 260 °C; reference PCB
  layout on spec p. 13
- life test 200 000 cycles of 2.5 s on / 2.5 s off

Design rules that follow:

- **DRV2605L registers:** `RATED_VOLTAGE` for 2.7 V, `OD_CLAMP` no higher than
  3.2 V and no lower than the 2.3 V start voltage. Run auto-calibration once
  per unit at first boot, store the result, and check it in the HIL.
- **Supply** the DRV2605L from JMISC +5 V (5V_USB_VBUS) rather than +3V3: up to
  95 mA of motor current stays off the UNO Q's 3.3 V rail, whose spare
  capacity is unknown. Check the I²C pull-ups to 3.3 V against the
  DRV2605L's input thresholds at VDD = 5 V.
- **Bus and pins:** MCU I²C4 (PF14/PF15) on JMISC; fixed address 0x5A (sole
  device so far); EN on an STM32 GPIO; IN/TRIG on a GPIO for
  zero-latency triggering of a preloaded effect.
- **Mechanical:** the eccentric weight spins exposed and must not touch
  anything (spec caution 6). Use KOTL's reference footprint, give the
  weight a keep-out in the PCB and the enclosure, and pass that to PCBWay
  as a nominal dimension.
- **Keep the motor away from the speaker magnet** (spec caution 4: no
  magnetised objects nearby; attracted iron dust raises noise and shortens
  life).
- **Shelf life:** KOTL asks for use within 6 months of receipt. Fine for
  the contest build; for a production run, order close to assembly and ask
  LCSC for the date code.
- **Placement:** a 0.24 g weight is small. Mount the motor where the hand
  is in contact in both grips, and decide between the primary and bottom
  board on the printed case.

Effect vocabulary (DR-007): key accepted, chord rejected, menu step, select,
flip, speech ready.

**Display RAM:** the U585 has 786 KB SRAM. A 160 × 128 RGB565 framebuffer is
40 960 B (82 kB double-buffered), so a full buffer fits. **How much SRAM the
Arduino loader and Zephyr leave the sketch is still unverified**; the probe
sketch uses 22.6 kB (dynamic link) or 2.0 kB (static).

### Display — primary and alternates (2026-10-07, T-Rex)

| display | role | LCSC stock 2026-10-07 | controller | note |
|---|---|---|---|---|
| **HS180S10B** 1.77″ TFT | **primary** (DR-001 layout B) | 597 | ST7735 family | variants share the root name but differ in init, offsets and colour order; resolve from the existing CircuitPython driver code |
| **HS20HS072RX** | alternate | 1 100 | (to record) | backlight to be reduced by PWM or similar; believed to be the MVP's screen |
| **HS91L02W2C01** 0.91″ OLED | alternate | (to record) | (to record) | DR-001 option A; small screen, reduced UX |
| **HS96L03W2C03** 0.96″ OLED (LCSC C5248080) | **fallback, DNP secondary header** | (to record) | **SSD1306-class** (confirmed T-Rex); interface and resolution to record (likely 128 × 64) | not square — draw compact layouts for its aspect; in T-Rex's inventory |

**Claim (T-Rex):** the core AAC code supports all three displays, so the device
can switch if needed, with a lesser user experience on the smaller screens.

**DECIDED 2026-10-07 (T-Rex): design for the HS180S10B, and add an
unpopulated secondary header for the 0.96″ OLED, HS96L03W2C03** (LCSC
C5248080) as a stock fallback. List it in the submission. Both screens are
in T-Rex's inventory, so the fallback can be built and shown.

- The secondary header is **DNP in the BOM**, which keeps the 20 BOM points clean
  while still showing the second-source plan.
- The OLED is SSD1306-class. If it is wired for I²C (usually 0x3C), it can share MCU I²C4 with
  the DRV2605L (0x5A) at no extra pins. If it is SPI, it needs its own CS and
  D/C. Confirm its interface from the part.
- **Enclosure:** the window is cut for the TFT. The OLED fallback needs either
  a window that suits both or a printed bezel insert. Decide on the printed
  case before the PCBWay enclosure is frozen.

What has to be true for that claim to hold **on this device**:

- **The STM32 drives the screen here, in Zephyr/C++. The proven three-display
  support is in the CircuitPython AAC code** (RP2350). Port the variant
  handling — ST7735 init table, offsets, colour order — into the STM32
  driver; do not assume it carries over.
- **Switching after the freeze is a PCB and enclosure change**: different
  footprint or FPC, window size, and for the HS20HS072RX a backlight PWM pin.
  To keep switching cheap, either put a footprint or connector for one
  alternate on the primary board before 29 Oct, or write the claim as
  "firmware supports; hardware revision required".
- **UI layouts must scale down.** The start screen, Mode menu and help text
  need a compact layout for the 0.91″ OLED's much smaller area. Keep one help
  source with per-display layouts, not per-display text.
- **Backlight PWM** (HS20HS072RX, and HS180S10B per DR-001's FET-or-0 Ω note)
  needs an STM32 timer channel on JMISC or the UNO headers; confirm which pins
  have one.

### Keys, encoder, debounce (2026-10-07, T-Rex)

- **18 key switches confirmed:** top board = 6 dot + 2 thumb space + 2 pinky
  (backspace / enter); bottom board = 6 dot + 2 pinky. Plus the encoder.
  DR-005's front button is not in this count.
- **Encoder: Alps Alpine EC11L1525G01**, LCSC C2991196 (8 571 in stock
  2026-10-07): 15 PPR / 30 detents, push switch, THT, 5 V 10 mA.
- **Switches: small-to-medium SMD tactile, medium force**, chosen to keep the
  stack low; height can be added in the keycaps. 12 × 12 cap-mount types
  rejected for stack height.
- **Debounce: 100 kΩ pull-up + 100 nF to ground** on every key and the encoder
  push (T-Rex's standard). τ = 10 ms; release is seen ~12 ms late (rise to
  ~0.7 Vdd), uniformly on every key, so chord spread is unaffected.
  **Encoder A/B take a faster RC** — 10 ms would merge quadrature edges at
  brisk rotation. Use the datasheet's recommended filter (commonly ~10 kΩ /
  10 nF); the LCSC datasheet is a scan, so read it from the drawing.
- **Bottom-key position: variant B chosen** (2026-10-08, T-Rex, printed and
  held): keys follow the finger wrap — index 34.1, middle 40.6, ring 37.4 mm in
  from the side face, fanned −5.3° / −1.6° / +1.7°; pinkies 25.7 mm, +6.6°.
  Both ways of holding it worked well; no preference yet. Consequences: B's
  middle fingers land ~1.5 mm from the centre line, so the bottom centre is
  taken — the LED-matrix window moves or goes (handoff check closed in B's
  favour); the body stays ≥ 104 mm wide; the bottom board must reach the B
  key positions (wider than the UNO Q footprint). Tested by one person so far;
  more hands before calling it final in the write-up. Goes into DR-007.

### BOM v1 (2026-10-07) — `hw/BOM-chord_braille-v1.xlsx`, generated by `hw/make_bom.py`

- **Target: PCBWay assembly** (T-Rex). Every line carries MPN, LCSC # where
  known, and an alternate.
- **Switch proposed: C&K PTS526SP15SMTR2LFS**, 5.2 × 5.2 × 1.5 mm, 320 gf
  (LCSC C2991193, 33 235 in stock); alternate PTS526SK15 at 260 gf. 18 per unit.
- **Amplifier: Diodes PAM8302A** (audio chat, 2026-10-09; supersedes
  MAX98357A in DR-002/003/004). Integrated mono class-D, filterless, low part
  count, Adafruit breakout #2130 for the bench. LCSC C113367 (PAM8302AASCR,
  MSOP-8), 13 560 in stock 2026-10-09. **Resolves the I²S conflict:** its
  differential analog input takes the PM4125 line-out (JMISC 32/34) directly;
  no device-tree overlay needed. Supply from 5V_USB_VBUS; SD to an STM32 GPIO
  so the STM32 can mute until Linux is up.
  **Level cap (speaker safety):** gain is fixed at 24 dB (×15.8). The GSPK2307P
  is rated 0.5 W = 2.0 Vrms into 8 Ω, so the input must not exceed ~0.13 Vrms
  differential. Use an input divider sized from the measured PM4125 full-scale
  line-out, plus a software volume ceiling — a tested invariant, as DR-004
  required for the Awinic part. At 5 V it can reach ~1.5 W into 8 Ω.
- **Correction to the handoff's "GPIO no longer tight":** the primary board only
  reaches the STM32 through JMISC (JMEDIA is SoC 1.8 V). Top keys 10 + encoder 3
  + TFT 6 + haptic 2 + I²C4 2 = **23 of 25** JMISC STM32 GPIOs; an SPI OLED
  fallback makes it 25 of 25. Bottom keys on the UNO headers are fine. Ways
  back to margin: TFT RST on an RC, OLED on I²C, haptic via I²C GO instead of
  TRIG. Pin-by-pin table next.
- **Board-to-board: one generic socket on JMISC; JMEDIA dropped** (2026-10-13). *Superseded 2026-10-19 (FTSH-130 plugs on both JMISC and JMEDIA); the socket gender here was wrong, see 2026-10-31.*
  Per the UNO Breakout Carrier datasheet (ASX00085), JMISC carries everything
  used — 23 STM32 GPIOs + I²C4 (16/18), +5V (54/56), +3V3 (53/55), and all
  analog audio incl. LINEOUT_P/M (32/34); JMEDIA has no STM32 pins, its audio
  pins are not connected, and VIN (57/59) is unused on USB-C power. No
  pass-through needed (T-Rex). Part: **BOOMELE 1.27-2\*30P, LCSC C72530**,
  ~$0.47, vs two Samtec stacking sockets ~$15.60. Fit evidence: a generic
  1.27 mm 2×5 JTAG socket seated well on the UNO Q posts (T-Rex). Still to
  check with the real part: full 60-pin seating, continuity, mated height.
  **Go-forward decision (T-Rex, 2026-10-13):** build the first boards with the
  BOOMELE, sourced by PCBWay; those boards are the fit test. If it fails, change
  it in the revision cycle (Samtec FLE-130-01-G-DV-A, different footprint).
  Standoff length and the case stack stay parameters until mated height is measured.
- **Retention by the case, not the socket:** screws + standoffs through the
  UNO Q's 4 mounting holes clamp primary board / UNO Q / bottom board as one
  stack (standoff length = mated height); case ribs over the screw points carry
  drop loads; ribs under each key cluster keep key force off the socket. Key
  presses on both boards push toward the UNO Q (compressive). Heat-set inserts,
  crush ribs or a TPU pad for tolerance.
- ~~**Samtec mate — confirmed 2026-10-09:**~~ **WRONG — see the 2026-10-31 entry below.** The UNO Q carries the MALE header
  (ABX00162 schematic: JMISC1/JMEDIA1 = `SM2554V6-2X30-SMT-G5-1-RT`, Samtec
  equivalent FTSH-130-01-L-DV), so the primary board takes the female
  FLE-130-01-G-DV-K-FR. The UNO Media Carrier datasheet (ASX00083) calls its
  mating connectors "Female 60-pin" and its male 2x30 headers pass-through
  mirrors. Still open: mated height, per-pin current, a mate test.
- **No STM32 hardware SPI on JMISC (2026-10-09):** checked against the UNO Q
  pin map, the Breakout Carrier tables, the schematic and Zephyr's STM32U585
  pin-function file; only PA1 carries any SPI function (SPI1_SCK, no
  MOSI/MISO). The TFT is bit-banged. Pin table: BOM sheet "JMISC STM32 pins".
- **Connector gender — SETTLED 2026-10-31 (T-Rex, from the board): the UNO Q has FEMALE JMISC/JMEDIA headers.** Our primary board carries the MALE plugs, Samtec FTSH-130-01-L-DV(-P), as in the 2026-10-19 UNO-Q.lbr carrier footprint and the JLC boards (J1 DNP, plugs from Mouser). Every earlier record saying the UNO Q is male — the 10-09 schematic/datasheet reading, the Prev_Working_HARDWARE.md table, and the 10-13 "female JTAG socket seated on the UNO Q posts" note — was a misunderstanding. The BOOMELE C72530 and FLE-130 sockets are the wrong gender.

### Pin map (2026-10-13) — `docs/PINMAP.md`, `hw/pinmap.csv`

- **TFT on bit-banged SPI** (PE2–PE6): no SPI MOSI exists on any JMISC pin
  (closes the "TFT hardware SPI" check — no).
- **PA8 excluded** (MCO1 clock out). **I2C4 needs a remux** to PF14/PF15.
- Backlight PWM and encoder decode by timer at register level (TIM8/TIM3).
- 23 of 24 usable JMISC pins used, 1 spare; 8 bottom keys on D4–D7, D9, A2–A4.

### Schematic review and Fusion import (2026-10-18) — `hw/fusion/`, `docs/FUSION-IMPORT.md`

- **Why the first files did not open:** the 4-pad tactile switch mapped each
  symbol pin to two pads as two `<connect>` rows. The EAGLE DTD allows that;
  Fusion does not (`redefinition of name 'pin' in tag <connect>`). Fixed to
  `pad="1 2" route="any"`. Also adopted Fusion's own `version="9.7.0"`, its
  179-layer table and design rules (from T-Rex's Jan-2026 export), and a real
  DXF header. All four EAGLE files and the DXF now open — verified in Fusion
  on trex, 2026-10-18. Rules are in `docs/FUSION-IMPORT.md` and enforced by
  `tests/test_fusion_gen.py`.
- **DRV2605L pinout corrected** against SLOS854D: 6 = VDD/NC, 7 = OUT+,
  8 = GND, 9 = OUT−, 10 = VDD (the first file had OUT−/GND/VDD/OUT+/NC from
  memory — wrong on five pins). IN/TRIG unused → **GND** (datasheet). VDD/NC →
  VDD. 1 µF on VDD and on REG (Table 32). EN VIH 1.3 V, fine from 3.3 V.
- **DRV2605L on +5V (VBUS).** Recommended max 5.2 V, VBUS may reach 5.25 V;
  within the 5.5 V absolute max. The 3 V ERM is protected by the
  RATED_VOLTAGE / OD_CLAMP registers in firmware, not by the rail. Revisit
  (move to +3V3) if the 3V3 rail's budget turns out to cover ~150 mA motor
  peaks.
- **PAM8302A pinout corrected** against DS41333: 5 = VO+, 8 = VO− (memory
  had them swapped). SD is active-low, VIH 1.2 V, **no internal pull** — the
  100 k pull-down keeps it muted until PA10 goes high (no boot pop).
- **Amp input network re-done.** The PAM8302A inputs are DC-biased
  internally, so a level-setting shunt from an input pin to GND would load
  that bias. Each leg is LINEOUT → 1 µF → series 10 k → IN; the one DNP shunt
  sits **between** the two input nodes (differential, no DC). Corner ≈ 8 Hz.
  Added 1 µF at U2 VDD beside the 10 µF bulk (datasheet).
- **Backlight switch depends on the display's LED pins.** Default is an
  N-FET low-side switch on LEDK (panel with LEDA and LEDK on the FPC, PWM
  non-inverted). If the HS180S10B turns out to be a module with a single LED
  (anode) pin and the cathode grounded on the module, set `BL_HIGHSIDE =
  True` in the generator: AO3401A P-FET high-side, same SOT-23 footprint,
  PWM inverted in firmware. **Open:** confirm from the part in hand whether
  HS180S10B is FPC or header, and its pin order — the display symbol is a
  placeholder until then.
- **OLED header (DNP) shares CS** with the TFT: fit one display only.

### Primary (top) key layout in the board file (2026-10-18) — from DR-002

- The first board file had a dot **row** under the screen — my guess, not a
  decision. Replaced with **DR-002's layout**: two front-to-back key columns
  at the left and right edges, finger order index (far edge) → pinky (user
  edge) at 19.05 mm pitch centred on the depth; P50 landing insets from the
  edge index 19 / middle 22 / ring 20 / pinky 15 mm (DR-002 rule 3); 17 × 26 mm
  bar caps with the long axis along the finger (rule 2); portrait TFT between
  the columns; thumb spaces front-centre either side of the top-firing
  speaker (DR-002 speaker placement). Pinkies = backspace / enter, nearer the
  edge than the dots (handoff "outboard"). Left: dot 1 index, 2 middle, 3 ring;
  right: 4 / 5 / 6. Cap outlines are drawn on tDocu so the layout reads on the
  board. Bar angles 0° (DR-002 open point). **Verify on the print:** thumb
  reach to the spaces in both grips (DR-005 history) and that the thumb base
  does not rest on the top dot keys when held.
- Board placeholders: encoder far-edge centre above the TFT, motor beside the
  speaker, passives in the band under the TFT. Arrange for real in Fusion.

### Schematic sheets and sch↔brd consistency (2026-10-18)

- **One sheet per module**: Connector and power, Keys, Encoder, Display and
  backlight, Haptics, Audio (bottom board: Connector and power, Keys). Nets
  join across sheets by name.
- **Consistency:** the only structural difference from T-Rex's known-good
  Fusion pair was the `<classes>` block (sch `width="0"`, brd `0.2/0.3`);
  both files now carry Fusion's identical `Default` class, and
  `tests/test_fusion_gen.py::test_sch_and_brd_are_consistent` checks parts,
  packages, values, every pin's pads and the class table between the two
  files. Fusion runs its own check only once both are linked inside an
  Electronics Design (`docs/FUSION-IMPORT.md`).

### Schematic drawing conventions (2026-10-18, T-Rex) — `docs/SCHEMATIC-STYLE.md`

- Model: **Adafruit Fruit Jam** schematic. Rules: real resistor / capacitor
  symbols; one sheet per module, **sheet named after the module**; start from
  the highest-pin-count part and align the rest — passives especially — in
  line with the pins they serve; supply symbols not labels; decoupling as a
  row; buttons as repeated cells.
- Implemented as the `SheetDraw` layout engine in `hw/fusion/gen_eagle.py`,
  with `hw/fusion/render_sch.py` for PNG previews of every sheet without
  opening Fusion. IC box pin order is functional (rails top, GND bottom,
  blank rows where a part spans two pins); pin numbers stay visible.
- **Netlist bug found while redrawing:** the first generator keyed the JMISC
  rows by signal name, so +3V3 (53 and 55), +5V (54 and 56) and the five GND
  pins (26, 27, 35, 44, 58) collapsed to one pin each. Fixed; the socket now
  carries every rail and ground pin.
- UNO R3 headers on the bottom board carry the UNO pin names (D4, A2, 3V3…)
  as symbol pin names; pads stay 1…n.

### Board: passives next to their parts; Fusion consistency confirmed (2026-10-18)

- **Fusion's own check passes.** Schematic and PCB saved to the hub
  (`Assistive › Chord_braile`), referenced from the Electronics Design
  `braille-q primary`, ERC: "Board and schematic are consistent — 0 errors,
  0 warnings". The "not consistent" warning Fusion shows on linking is the
  pre-ERC state, not a verdict. Procedure in `docs/FUSION-IMPORT.md`.
- **Passive placement rule (T-Rex):** every R and C goes next to the part it
  serves. `auto_place()` in the generator: a key's R and C flank its switch
  (rotated with it, so the bottom-board clusters follow the finger-wrap
  angles); an IC's passives sit in a row outside the pins they connect to,
  ordered by pin, chained parts (C31 behind R33) in a second row; decoupling
  caps at the rail pin they decouple; owner = the part on the same sheet
  (switch, IC, encoder), the socket only as last resort. Encoder rotated 90°
  at the far edge so its RCs stay on the board; amp moved clear of the space
  key cap. Board previews: `hw/fusion/render_brd.py`.
- Still placeholder: footprints other than 0603/MSOP/SOT-23, UNO header
  positions, display outline, the band of parts under the TFT.

### Airwires and the power net class (2026-10-18, T-Rex)

- **Fusion does not compute the ratsnest on import.** A `.brd` whose signals
  hold only `<contactref>`s opens with no unrouted connections shown. The
  generator now writes an explicit airwire per connection — a minimum spanning
  tree per signal as `<wire width="0" layer="19" extent="1-1|1-16"/>` — and
  Fusion draws them (verified on the PC: yellow airwires on every net).
  Test: `test_board_has_airwires` (pads − 1 airwires per signal).
- **Net class `power` (number 1, 0.4064 mm / 16 mil, 0.5 mm drill)** holds
  every rail and ground: GND, AGND/PGND, VBUS/VIN/VCC/VDD/VSS and anything
  shaped like `+3V3`, `+3.3V`, `+5V`, `-5V`, `3V3_xxx` (`POWER_NET` regex).
  Today that is GND, +3V3, +5V on both boards. The class table is identical
  in `.sch` and `.brd` and every net carries the same class on both sides
  (consistency test). Verified in Fusion's Net classes dialog: Default and
  power, with +3V3/+5V/GND members of power.
- Thumb keys: resolved below.

### Top face = the printed kit, layout B; passives face their pin (2026-10-18, T-Rex)

- **Where the thumb positions came from.** The only tested top-face geometry is
  the B-vertical test-fit kit (`bvertical_testfit_v1` A / B, 2026-10-07; source
  `testfit.py`, chat downloads — not in the repo): outline 109 × 101.7, space
  pads 22 × 17 at **30 mm in from each side edge, 11 mm from the user edge**,
  first finger row at y = 32 (21 mm behind the thumbs), index at the user edge.
  The board file had copied the bottom feel body's 84 mm depth, which put the
  pinky row on the thumb row (caps overlapped by 6 mm) and the thumbs 3 mm
  too far inboard.
- **Decision (T-Rex, from a three-way render — now / A index-far / B index-near):
  layout B — the kit as printed.** Top columns run index (user edge) → pinky
  (far edge), the palms-down desk order (thumb nearest you, index next); thumbs
  30 in / 11 up; depth 102. BKSP / ENTER sit at the far edge beside the encoder.
  The bottom keys keep variant B's insets and angles, re-centred on the new
  depth (index at the far edge, the held-grip order — SUPERSEDED: the layout was flipped to match the USB; the working unit, 2026-12-06, has the index on the USB/thumb-end key; see "Bottom keys mapped as seen from above"), so top and bottom finger
  orders are mirrored through the body — accepted.
- Consequences in the board file: TFT at y = 60 (kit recess 26–82), amp, BL
  FET and motor in the band between speaker and TFT (y 24–36), haptics driver
  under the TFT module (low parts only there), encoder RCs in the far-edge
  pockets. W = 110 stays a placeholder; the thumbs and key insets are
  edge-referenced, so a width change does not move them relative to the hand.
  Test: `test_primary_key_layout_is_kit_b` (positions + no cap overlap).
- **Placement rule (T-Rex): the side of a passive that connects to the part it
  serves faces that part's pin** — a pull-up's signal pad toward the IC pin, a
  decoupling cap's rail pad toward VDD, a chained part's shared pad toward the
  part it hangs off. `auto_place()` records the facing pad and picks the
  rotation (base or base + 180°) that puts it nearest the target pad; the
  switch RCs already read that way. Test: `test_passives_face_their_pin`
  (every R and C on both boards, 59 of 59).

### UNO Q connectors from T-Rex's UNO-Q library; UNO Q pose C, USB-C at the user edge (2026-10-19)

- **Footprints:** J1 = `UNO_Q_CARRIER / HOLES` (package `UNOQ_CARRIER_BOTTOM`: JMEDIA +
  JMISC Samtec FTSH-130 plugs + the four 3.2 mm holes, origin at the UNO Q's
  USB-C corner) on the primary; J4 = `UNO_Q_SHIELD / HOLES` (`UNOQ_SHIELD_TOP`:
  R3 headers + JSPI + holes) on the bottom board. Library exported from the hub
  (`libraries › UNO-Q`, 2026-10-19 07:55) to `hw/fusion/lib/UNO-Q.lbr` and
  embedded in the generated files as `<library name="UNO-Q">`. The old
  placeholder socket and the four separate R3 headers are gone.
- **Signals by pin name.** The library symbols are functional (pins named
  `OPAMP1_VINP/PA0`, `PSSI_D5/PI4` …, not numbered), so the pin map's JMISC pin
  numbers are resolved through the device's pad names (pin 22 → pad MS22 →
  `X.OPAMP1_VINP/PA0`) and the generator asserts the MCU pin in the pin map
  matches the library name on every row (test
  `test_connectors_come_from_the_unoq_library`). Bottom keys attach by name
  (`D4` → `D.D4/CAN_TX`, `A4` → `A.A4/SDA3`). JMEDIA: GND and +3V3 joined to
  the rails, everything else open; JMISC `+5V_SYS` is our `+5V`.
- **ERC fix (same day).** Fusion reported the pair "not consistent": *Attribute
  MPN / MANUFACTURER of part J1 not found in board*. The carrier device carries
  technology attributes; the board writer now copies a library device's
  attributes onto its element (test in `test_sch_and_brd_are_consistent`).
- **USB-C must be against the far or user edge (T-Rex, 2026-10-19 evening).**
  The UNO Q's USB-C is on its short edge, so the UNO Q turns 90° under the
  board. Searched both: USB-C at the **far** edge puts the two USB-C-end holes
  (13.97 / 15.24 mm from that edge) on the top pinky row at every board width
  and offset — ruled out. USB-C at the **user** edge works: **pose C** = UNO Q
  flush with the user edge and the left board edge (`UNOQ_THETA = 90`,
  `UNOQ_E1 = (0.5, 0)`), bottom key block 3 mm toward the user edge
  (`BOT_SHIFT = -3`) → ≥ 3.3 mm between holes / header rows and every switch
  on both boards (4.2 mm at −4). Axis-aligned poses were searched first and
  collide everywhere (holes on DOT6, R3 rows on the bottom pinky/index) —
  the earlier pose "A" (UNO Q toward the far edge, keys −8) is superseded.
- **Orientation in the files.** Carrier footprint on the primary's bottom:
  element `MR90` at (0.5, 0) (Fusion rotates, then mirrors — the first cut
  used mirror-then-rotate and Fusion drew the footprint off the board at
  x −53…0, y −69…0); shield footprint `R90`
  at (W − 0.5, 0) on the bottom board (its Top is the outward face, x
  mirrored). Same hole pattern in the device frame on both boards (tested):
  (3.0, 14.0), (51.3, 15.2), (8.1, 66.0), (36.1, 66.0). The hole at
  (51.3, 15.2) lies under the speaker body — the case must give that screw
  head room, or the speaker moves right. The hole at x = 3.0 leaves 1.4 mm of
  board beyond it.
- **GPIO assignment rule (T-Rex):** when choosing pin assignments, follow the
  physical layout of what the pins connect to so the traces do not cross —
  key N on the connector pin nearest key N, in order along the row. The
  current pin map predates this; re-mapping JMISC pins to the key positions
  is a firmware-visible change, to do in one pass when the layout is frozen.
- Moves to clear the plug columns on the primary: TFT header to y 78 (the
  module's far end), haptics driver U1 and the DNP OLED header under the TFT
  between the two plug columns, amp at (69, 29). Decoupling caps for a
  board-sized footprint go beside their pad, outboard of its column.

### HS180S10B display library and hook-up (2026-10-20, T-Rex)

- **Library** `hw/fusion/lib/HS180S10B.lbr` (generated by `lib/make_hs180s10b.py`
  from the vendor datasheet VER 1.0, drawing rev A1): module 35 × 56 mm
  portrait, origin at the PCB centre, 12 o'clock = +y; CN1 (top edge) and CN2
  (bottom edge) 10 × 2.54 mm through-hole rows, pin 1 of CN1 at the left,
  pin 1 of CN2 at the right, rows ~1.5 mm in (scaled from the drawing —
  verify on the part); 4 × M2 holes on 30 × 51 mm. CN1 pinout = datasheet
  §10.1 (GND VCC SCL SDA RES DC CS1 BLK FSO FCS); CN2 = VCC GND BLA FCS FSO
  SCL SDA DC RES CS1. Pins on both connectors connect to both pads
  (`route="any"`), so fitting CN1 alone satisfies the netlist; **BLA is on
  CN2 only, BLK on CN1 only.** Device attributes MPN / MANUFACTURER / LCSC.
  Library skeleton copied from Fusion's own export (no `name` on `<library>`,
  as Fusion writes it).
- **Backlight.** LED module 3.0–3.4 V (3.2 typ) at 30 mA, two cathodes
  LEDK1/2 and a common anode. Hook-up = the vendor reference circuit: N-FET
  low side on BLK (`AO3400A`, PWM from TFT_BL / PC8 through R14 100R, R30
  100k holds it off), anode BLA from +3V3 through **R17 4R7** (= (3.3 − Vf) /
  30 mA; set from the part in hand). The pin table calls BLK a "control pin,
  high = on" — if the module turns out to tie BLA to VCC on board, R17 is
  DNP and nothing else changes. FSO / FCS (font chip, not fitted on
  HS180S10B) left open. The old 9-pin placeholder header (TFT9) and the
  `BL_HIGHSIDE` option are gone.
- **Hook-up schematic** `hw/fusion/out/tft-hookup.sch` (+ `.pdf`): the
  display sheet exactly as in the primary, plus a reference sheet with the
  UNO Q carrier showing each TFT net on its JMISC pin (SCK 4 / BL 5 / MOSI 6 /
  CS 8 / DC 9 / RST 10, +3V3 53/55, GND). Copy the display sheet into the
  Fusion design with GROUP / COPY / PASTE across the two open schematics.
- **Board.** DISP1 at (55, 58): module x 37.5–72.5, y 30–86, CN2 row at
  y 31.5, CN1 row at 84.5 (2 mm from the encoder pads). Amp moved to
  (75, 26), BL FET to (39, 27), motor under the module at (63, 45) (coin ERM
  ~3 mm under a module on 8.5 mm headers). Passives beside a pad row now go
  perpendicular to the row (R17 was landing on the neighbouring pad).

### HS20HS072RX 2.4" alternative: library, connector, hook-up, power (2026-10-20, T-Rex)

- **Library** `hw/fusion/lib/HS20HS072RX.lbr` (`lib/make_hs20hs072rx.py`, from
  the vendor datasheet VER 1.0, 2020-11-04): 2.4" 240 × 320 ST7789V2 IPS,
  COG + 12-way 0.5 mm FPC — nothing of the module is soldered, so the
  package is the **mating connector's land pattern with the display outline
  on tDocu** (T-Rex: outline must include the screen). Pins per §6: 1 GND,
  2 CS, 3 RS (D/C), 4 SCL, 5 SDA, 6 RST, 7 NC, 8 IOVCC, 9 VCC, 10 LEDA,
  11 LEDK, 12 GND. Module 36.2 × 51.8, active 30.6 × 40.8; tail 20.7 mm,
  contacts 3.5 mm, pin 1 15.28 from the module's left edge, FPC 0.3 mm.
- **Connector: Ckmtw F-FPC0M12P-G330** (LCSC C49361823, $0.15, 1 985 in
  stock): 12-way 0.5 mm, rear flip, **dual contact**, 0.3 mm FPC — dual
  contact because the datasheet shows the contacts on the display side,
  so straight vs folded tail flips which side faces the connector. Land
  pattern = Hirose FH12-12S-0.5SH (KiCad): 12 × 0.3 × 1.3 at 0.5 mm, mounting
  pads 1.8 × 2.2 at ±4.65. The Ckmtw drawing is behind LCSC's viewer and
  could not be fetched — **verify before ordering**. Both parts are in the
  BOM (DISP2, J8, "ALT (DNP)") with the backlight parts R18–R20 / Q2.
- **Orientation.** Designed for the tail **folded 180° at the module edge,
  display face up over the board**: contacts face down, FPC pin 1 lands on
  connector pin 1 (−x), module edge on the fold line 18.95 mm toward −y
  from the pad row, module extending back over the connector (solid outline).
  Straight tail (dashed outline, toward −y): contacts up and **the pin order
  reverses** on the connector. Fold nearer the connector → the module
  shifts toward +y by twice the distance.
- **Power (T-Rex asked).** Backlight is 4 white LEDs in parallel, **80 mA**
  at Vf 2.8–3.2 V (3.0 typ) — 0.24 W, versus 30 mA / 0.1 W for the 1.77".
  From +3V3 a series resistor would have 0.1–0.5 V to work with, so the
  hook-up feeds LEDA from **+5V (VBUS) through R18 24 Ω 1206** (0.16 W in
  the resistor) with Q2 low-side PWM on LEDK; logic (IOVCC, VCC, 2.4–3.3 V)
  from +3V3 at a few tens of mA. Net effect on the UNO Q: ~80 mA more on
  the USB-C input, nothing on its 3V3 regulator (whose budget is still
  unmeasured, DECISIONS 2026-10-18). Fine for a power bank; it is the
  largest single +5V load after the amp. Note for operation: dim by PWM
  on the floor; LED life is rated at 80 mA (25 000 h to 50 %).
- Hook-up schematic `hw/fusion/out/tft24-hookup.sch` + `.pdf` (same JMISC
  pins as the 1.77"); the primary stays on the HS180S10B.

### Embedded instructions

- **Two tiers.** Before backend-ready: STM32 text screens + haptics (getting
  started, how to hold it, the encoder, what "starting" means). After ready:
  full help on screen **and spoken**, per screen and per training stage.
- **One source, two builds.** Author the help once in the repo (Markdown or
  YAML, keyed by screen); a build step emits the STM32 C tables and the Linux
  data. The two tiers then cannot drift, and translation later is one file per
  language. Doubles as documentation for the write-up (20 points).
- **Budget:** text for a 160×128 screen is small against the U585's 2 MB
  flash, but **how much flash the Arduino loader leaves a sketch is
  unverified**; the probe sketch is 21.8 kB static / 63.2 kB dynamic.
- **Reach:** every menu level gets a Help item; the start screen shows how to
  open the menu.

### Pin map is extracted from the as-built schematics (2026-11-16, Claude Code on the Ventuno Q)

- `hw/pinmap.csv` is generated by `hw/extract_pinmap.py` from `hw/as-built/rev3/fusion/*.sch`
  (PR #3, the boards as ordered). A test asserts CSV == schematic; another asserts every J1
  pin name's STM32 pin against the core's D-number table (`hw/unoq_pins.py`, from the
  installed ArduinoCore-zephyr 1.1.0 devicetree). Direction/function/notes are an
  annotation table in the extractor, not read from the schematic.
- Firmware reads its pin table from this CSV (generated header), so it cannot drift from
  the schematic. `hw/fusion/gen_eagle.py` and the tables in `docs/PINMAP.md` are rev1
  history.
- **Flagged, not decided:** rev3 puts TOUCH_IRQ_R on PA8, which the core drives as MCO1
  (12 MHz out) from boot. The series resistor limits the clash; firmware must disable MCO1
  before using the pin. Touch is optional for v1 -- if MCO1 cannot be disabled from a
  sketch, leave PA8 as an output-clock and drop touch IRQ (poll XPT2046 instead).
- **As built, read 2026-11-17 (RESULTS.md, docs/BRINGUP-BOARDS.md §0):** U4 DRV2605L is on
  **+3V3**, not +5V as decided under "Haptics" — the ERM current lands on the UNO Q's 3.3 V
  regulator (budget unmeasured; the bench watches the rail during a click). I²C4 pull-ups
  R15/R16 are **DNP on purpose**: the JLC order notes record that the UNO Q already has 2.2 kΩ
  pull-ups (R2666/R2667) on these lines — do not fit them; firmware keeps the STM32 internal
  pull-ups on as well and runs 100 kHz until the bench has measured the 2.2 kΩ. rev3 carries
  **two display options** on one bus: the 12-way FPC (HS20HS072RX, ST7789V2) and a 14-pin
  `ALI_TOUCHSCREEN` header (bottom side; MISO and XPT2046 only there; its backlight is
  hard-wired to +3V3). **The 12-pin FPC panel (HS20HS072RX, ST7789V2) is what is fitted
  (2026-11-17; the first answer "14-pin" was corrected the same session).** Firmware 0.1.2 reads
  the controller id over MISO at boot and inits ILI9341 when one answers; the FPC panel has no
  MISO, so "nothing answered" means ST7789V2 — the default. Either panel works without a rebuild. `sketch.yaml` leaves the core's
  **Wait-for-Linux** startup mode in force, so "STM32 owns the screen from power-on" is not
  yet true: Immediate mode is a bench step, not assumed.
## rev4 primary board and case v12 (2026-11-22)

**DISP3 is turned 180° about its signal-pad row; the nets do not move.** Record: `hw/rev4-wip/README.md`.
- Measured on rev3: the display runs with the LCD's tail **straight in from the encoder side, face up** (photo
  22 Nov), so every net is on the right pad by position. Face down from the same side reverses the pins and fails
  (T-Rex, tried).
- The Ckmtw connector takes the cable on the side **away from its leads**; the rev3 footprint (FH12 pattern) assumed
  the lead side. That, not the pin order, is why the folded tail could not plug in on rev3.
- Folding the tail under turns it over about the pin-row axis, so each signal keeps its x. Rev4 therefore keeps the
  12 pads and nets and moves only the body and mounting pads to the speaker side (mouth at y 44.17).
- **Reach is a second, separate constraint.** The tail is 20.7–21.4 mm long with 3.5 inserted, and the LCD sits
  5.5 mm above the board. A connector rotated about its footprint *centre* (mouth 47.9) is 2.1–2.8 mm out of reach;
  about the pad row it has 0.7–1.4 slack. The original 18.95 mm placement assumed a flat, zero-thickness fold.
- **Not yet proven:** the connector's bottom contacts (the folded tail is contacts-down) and the mounting-pad
  position against the Ckmtw drawing.

**Other rev4 changes:**
- ENC1 lug holes 2.0 → 2.8 mm (lugs just under 2.5; the assembler cut them off on rev3).
- ALI_TOUCHSCREEN pads to octagons.
- New `ALI_TOUCHSCREEN_8` 1×8 header carrying ALI pins 1–8, centred, 0.1" toward the display.

**ENC1 stays at (55, 93).** A 1.0 mm move toward the display collided with the printed panel (4.5 mm³) and left no
room for the knob well; it was reverted on the board rather than in the case.

**Case (`mech/case`, v8–v12):**
- `top_w_tray` fuses the LCD tray into the panel; the LCD seats on 45° chamfers from the face.
- The DOT2/3/5/6 back caps slide outward 5.75 / 3.0 mm to clear the bottom board's J4 header tails
  (1.3 mm proud, measured).
- Keys come as the two-colour set or one of four single-colour sets (recessed or laser-flat label, with or without
  braille).
- No printed part changed for rev4.

### Ribbon backlight supply, and the through-hole backlight that stays on (2026-11-26)

- **The ribbon (DISP3, HS20HS072RX) backlight supply moves from +5V to +3V3.** The user's single schematic
  change in this pass, made in Fusion to keep the risk small; the switch itself (Q1 low side on `BL_K`, gate
  from TFT_BL via R14, R30 pull-down) is unchanged. The `.sch` in `hw/rev4-wip/` predates this edit.
  **R21 stays 33 Ω (user, 2026-11-27).** The arithmetic said it would be dim: 33 Ω was sized for 5 V
  ((5 − 3.0) / 80 mA = 25 Ω; measured ≈ 60 mA on 5 V, RESULTS 2026-11-17), and from 3.3 V it leaves
  ≈ 0.3 V across the resistor, ≈ 9 mA by the datasheet Vf. **Observed, not calculated:** tried at the user's
  workplace with 33 Ω from 3.3 V, the backlight looked fine indoors and might be a little dim outdoors. The
  panel's real Vf is evidently below the 3.0 V typical; the value is kept and the current is not measured.
  Side effect: the lit backlight no longer proves +5V reaches the primary (RESULTS 2026-11-19 used it for
  that); only the PAM8302A is on +5V now.
- **The through-hole module's backlight does not turn off on this version.** On `ALI_TOUCHSCREEN` /
  `ALI_TOUCHSCREEN_8` the LED pin is still hard-wired to +3V3 through the BACKLIGHT 0R jumper, so the
  firmware's `backlight` command reaches only Q1 and the display sleep timer darkens the ribbon panel but not
  the module. **To be fixed in the next revision: change request mkadie/chord_braille#16 (2026-11-27).**
  Weighed on 2026-11-26: the through-hole module was
  considered a nice-to-have; the ribbon LCD is considered the more mass-manufacturable fit (one pick-and-place
  FPC connector against a hand-fitted module with headers and four screws).
- Considered for the module backlight and deferred, so they are not re-derived:
  - *Switch the module's GND through Q1's drain.* Needs no new firmware fork (the panel is already a build
    flag, `display=ST7735` / `ST7789`, and TFT_BL stays high = on for both), but every wake becomes a cold
    power-up init, the failure mode of 2026-11-18, with no readback to confirm it took; and every module line
    (CS, RST, DC, SCK, MOSI) must be floated in sleep or current flows through the controller's input
    protection diodes and can light the backlight faintly. Wake-to-frame ≈ 250–300 ms (reset, 120 ms
    sleep-out, init, 43 ms clear, draw). Workable; not chosen for this revision.
  - *P-FET high side in the BACKLIGHT jumper's place* (AO3401A, same SOT-23 as Q1, 100k gate pull-up, gate
    from TFT_BL with the polarity inverted in the ST7735 build, or through a small inverter). The panel keeps
    its image and wakes at once. **Preferred fix for the next revision.**
  - *One switched 3.3 V node shared by `BL24_A` and the module's LED pin with no series resistor.* Rejected:
    the FPC's four parallel LEDs would run from 3.3 V with no current limit.

### Apps and the encoder (2026-11-28, T-Rex) — supersedes "menu: Volume first" (2026-11-21)

Hardware is final for the contest (2026-11-28). The software becomes **several apps on one host**, switched
with the rotary encoder. Stated by T-Rex at the bench; the choices marked *assumed* were offered as options
and left open, so they are the defaults until he says otherwise.

- **Host vs app.** `device.Device` stays the host: speech, settings (`config_chord.txt`), panel sleep, event
  log, the encoder menu. Keys go to the active app (`aac/app/apps.py`). The active app is a setting
  (`app = …`), so the device boots back into the last one.
- **The apps:**
  1. **Test Hardware App** (`test_hardware`) — the software as it was on 2026-11-27: library talker,
     compose, browse, and the legacy braille mode. Unchanged behaviour.
  2. **Perkins** (`perkins`) — the braille editor (`aac/braille/engine.py`) as it is: UEB grade 2, either
     thumb = space, 7 = backspace, 8 = enter, space + letter = command, word echo.
  3. **Perkins + words** (`perkins_words`) — after **every letter** the top predicted word is spoken; the
     **right top thumb (TR) accepts it** and adds a space (*assumed*); the left thumb is space. TR with
     nothing to accept is space. Grade 1 in this app (*assumed*: a grade-2 partial word is ambiguous, e.g. a
     lone k = "knowledge"; prediction does the saving contractions would).
  4. **Perkins + phrases** (`perkins_phrases`) — app 3, and after a word is accepted the best **phrase that
     continues the line** is spoken; TR accepts it (replaces the line). Phrases = the library trees' spoken
     text plus the user's saved Phrases (already in the speech cache).
- **Prediction = standard adaptive word prediction:** base ranking by corpus frequency
  (`aac/predict/en_words.tsv`, 10 000 words from wordfreq, CC BY-SA 4.0, blocklist applied), raised by the
  user's own use (log count). A word typed in full that is not in the list is learned after its 2nd use.
  User counts persist in the data dir (`predict_user.json`). Candidates are longer than the typed prefix.
- **Latency rule (CLAUDE.md "latency is accessibility"):** a prompt is issued in the same event as the chord
  that produced the letter (no timer), and **any key press stops the prompt that is playing**. Both are
  tests. Prompt words must be in the speech cache: `bin/precache --words` fills it (an uncached word costs
  the board's Piper ≈ 0.3 s, RESULTS 2026-11-17, RTF 0.54).
- **Encoder (T-Rex 2026-11-28: "the rotary encoder speaks with every action so that a vision impaired
  person knows where they are in the system").** Press = menu. Top level: **Apps** (submenu, current app
  marked; the three Perkins apps sit under one **Perkins** entry — T-Rex 09:13 "maybe all under a Perkins
  top menu"), **Settings** (submenu: Volume, Sleep, Screen — volume is a global setting, no longer per app),
  the app's own items, **Close**. Submenus end in **Back**. Every action speaks, interrupting the previous
  prompt: opening ("Menu, Apps"), every detent (the item, or the value), select, set ("Volume 92 saved"),
  switching app (its name), Back, Close, timeout and any-key exit ("Menu closed"). Volume still previews
  live and is spoken at the new level on each detent. 10 s idle or any key = exit, nothing changed, as
  before. Rotation outside the menu still does nothing (*open:* it could step through the candidates in
  apps 3–4).
- **Visually impaired mode** (setting `visually_impaired`, default **on**; T-Rex 2026-11-28 "a
  configuration option for the user to turn on and off continuous voice prompting in favor of screen").
  On = everything above is spoken. Off = menu steps, predictions and word echo go silent and the screen carries
  them; what the user *says* (enter, a phrase, the talker) is still spoken. **Safety:** with it off, opening
  the menu still speaks one line, "Visually impaired off, press to turn on", as the first item, so someone who
  cannot see the screen always has a way back; switching it either way is always spoken.
- **Out of scope now:** Note taker and Exchange (PLAN app backlog) become apps on the same host later.

#### Chords and Cyberdeck groups (2026-12-01, from the 2026-11-30 handoff; branch `apps-menus`, PR #18)

- Two more Apps groups beside Perkins: **Chords** (Chords classic, Chords ordered, Chords ASL) and **Cyberdeck**
  (Notes, Exchange). **Placeholders** (ASL, Notes, Exchange) are in the menu; selecting one speaks
  "<name>, not built yet" and the current app stays. Their behaviour is not invented here.
- **Chords classic** = the library talker as it is (held-sequence selection), without the braille-mode item.
- **Chords ordered** = a category tree, **one finger press per level picks 1 of 8** (dot order 1–8), speech names the
  node and its choices, the TFT shows what fits in 21 characters. Trees: `aac/library/words_v0.tree` (449) and
  `phrases_v0.tree` (227) — **v0 of the findability study**, a baseline to score, not a design.
- **Thumbs — CONFIRMED by T-Rex 2026-12-01 ("Keep as built"), with up = left thumb + 7:** right = **execute** (speak the node, back to the top; at the top, the sentence);
  left = **generate** (word tree: add the node to the sentence and speak it so far, back to the top; phrase tree:
  same as right).
- **Up one level = left thumb + 7**, not plain 7 as the handoff wrote: 15 of the word tree's parents have 8
  children, so dot 7 has to stay the 7th finger. Left thumb + 7 is already the talker's own close/back chord. At the
  top it removes the last word of the sentence. Kept, T-Rex 2026-12-01.
- **Panel sleep on the ribbon (FPC, ST7789) panel = REST then DARK (T-Rex 2026-12-01, "send the rejuvenate sequence
  to the ribbon cable screens on sleep"):** a lit black fill (`fill 0000`, backlight on) for 10 min, then the plain
  DISPOFF + SLPIN + backlight-off sleep. From the panel study's measurements (lit black clears the ghost; backlight
  off alone and the complement do not; 10 min rest clears 5 min stress). The through-hole module keeps the plain
  sleep. `aac/app/panel.py`; duration `CHORD_BRAILLE_REST_MIN`.
- **Settings persist every app and, for Chords ordered, the tree** (`chords_tree`): "the additional menus return on
  reboot" (T-Rex 2026-12-01).
- Every prompt the app can say is cacheable: `bin/precache --ordered`. An uncached level prompt costs the board's
  Piper ≈ 0.7 s inside the key event (RESULTS 2026-12-01 03:20).

**Entering Chords ordered announces the top level (T-Rex 2026-12-01, "Yes, announce it").** As first built the
device said only "Chords ordered" on entry and the first finger was blind (RESULTS 2026-12-01 13:29). Now the app's
`greeting()` ("Words: people, actions, …") is QUEUED behind the name (`Device.prompt(..., interrupt=False)`), so the
name is heard whole. Other apps return no greeting. Boot into a persisted app is unchanged (no greeting at boot).
### Bottom keys mapped as seen from above; thumbs are SL and SR (2026-12-06, T-Rex)

- **Bottom keys follow the top layout as seen from above**, not the finger that lands on them. A
  sighted user sees the top keys and presses the bottom key under the same place. Viewed from the
  top with the encoder at the bottom: left side 1, 2, 3, BKSP; right side 4, 5, 6, ENTER, each
  side from the thumb edge to the encoder edge. Firmware 0.3.7, table in `hw/gen_pins_h.py`,
  checked against the board geometry by `test_bottom_keys_are_mapped_as_seen_from_above`.
- **Reference: the working unit** ([photo](docs/photos/working-unit-2026-12-02.jpg); T-Rex: it
  "determines truth"). USB edge up, encoder at the bottom; thumbs SL / SR at the USB edge; left column
  1, 2, 3, BKSP, right column 4, 5, 6, ENTER. The layout was flipped to match the USB; any note that
  puts the encoder or the index at the "far edge" is the older reference.
- **It also matches the fingers.** In the hand, screen facing the user, the index fingers land on the
  keys now mapped 1 and 4 and the pinkies on BKSP and ENTER. Firmware 0.3.6 and earlier put the
  bottom index key on backspace. Bottom-key logs recorded before 0.3.7 carry the old dots.
- **The thumb keys are SL (left) and SR (right)**, not space: apps give them their own roles. Software
  key ids "SL"/"SR" (were "TL"/"TR"). The schematic nets keep their names (KEY_TOP_SPACE_L/R) until
  the next board revision.

### Bottom keys: the sides were swapped in 0.3.7, fixed in 0.3.8 (2026-12-10, measured)

- In the first-run tutorial on clear_case, held in the grip (thumbs on SL / SR, fingers round the back), the thumbs
  were right first time but dot 1 came from the **right** index (T-Rex: "Left Index finger for 1 ... which is right
  index finger"). After that, using the other hand, every finger answered first time. The order along each side
  (index at the USB end, little finger at the knob end) was right; only the sides were swapped.
- Cause: the 0.3.7 table mirrored the bottom board's x into the device frame. It is not mirrored. 0.3.8 keeps the
  rule (each bottom key takes the dot of the top key over it) and swaps the sides; `tests/test_pinmap.py` now checks
  same side without the mirror. Confirmed in the tutorial with 0.3.8: every finger first try (after one habit slip).
- **0.3.9: the top set was mirrored as well.** Same tutorial: asked for the left thumb, the right-thumb id came; the
  2026-12-07 capture had read the keys labelled 4, 5, 6, EN as 1, 2, 3, 7. The top table had never been checked key by
  key against the person's hands. 0.3.9 swaps the top sides (thumbs included). With both fixes the bottom board is
  mirrored in x against the top after all, as 0.3.7 had assumed; the test is back in that form.
- **Voice:** the tutorial and the key help say "backspace" and "enter", not "dot 7" and "dot 8" (the keys say BS / EN).

### Key caps say what the key does; the support frame replaces the spacers (2026-12-12, T-Rex)

- **Cap labels follow the firmware key map** (`hw/gen_pins_h.py`, 0.3.9, set by the 10 Dec user testing above). The
  case model's labels still followed the 6 Dec map, so all 18 were the mirror image of what the keys do. Seen from
  above, USB edge up: SL | SR, left 1 2 3 BS, right 4 5 6 EN; each back key carries the label of the top key over it.
  `tests/test_case_legends.py` checks every cap against the firmware through the as-built schematic nets. Table and
  reasons: `docs/KEY-LABELS.md`. New PCBWay key files: `mech/case/release/keys_pcbway_new_labels/`.
- **SupportFrameWLocators replaces spacer_frame, spacer_4 and spacer_11** in the contest unit (T-Rex). BOM v2 and
  `mech/case/ASSEMBLY.md` updated; the contest candidate (`mech/case/fusion/chord_braille_candidate.step`) has the frame
  and no spacers.
- **License split (T-Rex, 2026-12-19): the hardware is open source, the firmware is noncommercial.** Hardware (`hw/`, `mech/`,
  `docs/PINMAP.md`, BOM) is CERN-OHL-S-2.0 (`LICENSE-HARDWARE.txt`), firmware and everything else PolyForm Noncommercial
  1.0.0. Supersedes PolyForm for everything (2026-12-03). Wording: `NOTICE.md`.
- **No AI prompts in any public repository, and none in the license texts** (T-Rex, 2026-12-19). `publish_public.py` already
  leaves `CLAUDE.md`, `RESTART.md`, `docs/handoff` and `.claude` out.

## Unverified until measured (do not design around these as facts)

- Power-on → STM32 user code, per startup/link mode (boot-lab matrix)
- Power-on → Linux-ready, from VBUS
- UNO Q current under the real pipeline (contest gating item 1)
- TFT hardware SPI on a JMISC STM32 pin (U585 AF table + Zephyr core pin exposure)
- Samtec JMISC/JMEDIA mating part numbers, orientation, stock, per-pin current
- Whether PM4125 line-out (JMISC 32/34) appears as an ALSA card on the stock image
- STM32 sketch driving SPI/TFT before `arduino-router` is up (Immediate mode)
- BLE HID peripheral on the stock image, userspace only
- DRV2605L on MCU I²C4 from the Zephyr core; ERM auto-calibration result per unit
- Flash and SRAM available to a sketch under the Arduino loader (help text, framebuffer)
