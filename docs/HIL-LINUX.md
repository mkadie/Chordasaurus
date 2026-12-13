# Linux-side HIL — what the board has to prove, layer by layer

Started **2026-10-07** from the decided architecture (DECISIONS.md). Extends
`./hil` and the conventions in CLAUDE.md; it does not replace them. Nothing here
is measured yet — every number below is a **slot to fill**, with its labels.

## What Linux does in this product, and what it does not

The 2026-10-07 decisions move all input hardware onto the STM32. That draws the
HIL boundary:

| side | owns |
|---|---|
| **STM32** (Zephyr sketch) | key scan, top vs bottom pins ORed in firmware, chord resolution **on release**, TFT, LED matrix, chord buffering before Linux-ready |
| **bridge** | STM32 → Linux chord events. Stock path is `arduino-router` + `Arduino_RouterBridge` (the core refuses to build without it). Transport and latency **unmeasured** |
| **Linux** | liblouis back-translation, Piper TTS, audio out (PM4125 line-out, JMISC 32/34), training-mode logic, logging, HID out if the FunctionFS path wins |

**Linux never touches a key.** So most Linux HIL is a pipeline fed with chord
events, and only the end-to-end layer needs a finger, real or simulated.

## Layers — cheapest first, each gating the next

### L0 — no hardware (`pytest tests/`, laptop)

Pure logic, runtime-portable where it may move to the STM32 (CLAUDE.md rule):

- chord → dot-pattern → Unicode braille cell; Perkins mapping including
  space / backspace / enter
- liblouis round-trip for the chosen table(s), against fixtures
- training-mode state machine (Explore / Learn / Practice / Adaptive / Calibration)
- chord-window calibration maths from recorded press/release spreads
- **latency budgets written as tests** — the idle path must never gain a timeout;
  a chord resolves on release, never on a timer (PLAN.md, chording note)

### L1 — Linux alone on the board (`./hil run bin/...`)

| measure | label it with | why |
|---|---|---|
| liblouis per-word back-translation p50/p95 | table, grade | assumed trivial; prove it |
| **Piper: model load time** | voice, quality tier, governor | decides boot-to-first-word on top of Linux-ready |
| **Piper: chord-release → first audio sample** p50/p95, per word length | voice, governor, streaming vs whole-utterance | the latency a user feels |
| Piper RSS and disk per voice | voice | 10 GB root shared with the sibling project |
| ALSA: is PM4125 line-out a card on the stock image, and its **name** | image date | open by name, never by index (CLAUDE.md) |
| CPU and current, idle vs speaking | governor | feeds contest gating item 1 |

**Governor note, specific to a shipped device:** latency is measured on
`performance` by convention, but a product unit **boots on `schedutil`** every
time. Either ship a unit that sets `performance` at boot (and measure what it
costs in current), or report every latency on both. A number taken on a governor
the user never gets is void for the write-up.

### L2 — the bridge (STM32 ↔ Linux)

- A **chord-generator sketch** on the STM32 emits synthetic chord events at
  set rates; Linux timestamps arrival. Measure transport latency p50/p95/max and
  loss under burst (fast typists chord faster than 10/s).
- **Pre-ready buffering:** generate chords before Linux-ready, confirm every one
  is delivered, in order, once the bridge comes up. Only meaningful in
  **Immediate** mode — so this waits on the boot-lab `immediate-*` cells.
- Bridge restart: kill `arduino-router`; does the sketch notice, buffer, resume?
- **Mode hand-off and backend-ready:** Linux reports ready only after Piper is
  loaded, not at Linux-ready; the STM32 then sends the stored Mode. Measure
  power-on → "Speech ready" on screen — that is the event's wait time.
- **Haptics before router:** the same Immediate-mode run drives the haptic
  driver; confirm effects play with Linux still booting.
- **Help tables in sync:** an L0 test fails if the STM32 tables generated from
  the help source differ from the Linux copy.
- **Screen before router:** in Immediate mode, confirm the sketch draws the
  start screen and serves the menu with `arduino-router` not yet running.

### L3 — end to end, key to sound

**Proposed injection harness (not built):** a Pico drives the key lines through
open-drain buffers (e.g. 74LVC07 or one N-MOSFET per line) so it can only pull a
line to ground — electrically the same as a switch, and safe against the STM32's
pull-ups. **This departs from the boot rig's "Pico inputs only" rule on purpose**
and needs its own wiring sheet. Audio onset is captured by tapping the line-out
into the Pico (threshold on an ADC pin) or into a host USB audio input — **not a
microphone**, which measures the room.

Measure, per configuration: **key release → audio onset** p50/p95, and
key release → TFT cell update. These two are the numbers for the write-up.

### L4 — power

Inline USB-C meter between the power bank and the UNO Q: idle, Explore mode
speaking continuously, suspend, and the "off" state that exists (cable pulled —
`poweroff` reboots; RESTART.md). Contest gating item 1.

### L5 — USB roles (only if the FunctionFS HID path is chosen)

`bin/hidcheck` to the bind step, then `PHASE5-USB-ROLES.md` 5a with **`ffs.hid0`
instead of `hid.usb0`** (no `f_hid` on this kernel). Needs a control path off the
USB controller first: `wlan0` (dev only — RESTART.md) or a UART console.

### L5b — BLE HID (opt-in, off by default)

HID-over-GATT peripheral via BlueZ in userspace on the stock image; pair, type,
measure chord → keystroke latency p50/p95 against wired. Confirm the three
settings (Off default / this session / every boot) behave as labelled across
reboots and that enabling it never delays speech. Shown, not relied
on — the scale constraint still binds.

### L6 — speaker DSP tuning (closed loop)

See `docs/DSP-TUNING.md`. Sweep, record through a USB mic, score against the
JBL reference, optimise EQ + limiter on the UNO Q. Reserved: `bin/audiotune`.
`bin/dspbench` (built): CPU vs GPU on the run-time and tuning workloads.

## Planned `bin/` tools (names reserved, none written)

`bin/loubench` (L1 liblouis) · `bin/ttsbench` (L1 Piper) · `bin/audiocheck`
(L1 ALSA card by name) · `bin/bridgecheck` (L2, paired with a sketch under
`sketches/chordgen/`) · `bin/e2e` (L3, host-side, talks to the injection Pico).

## Pre-freeze (29 Oct) questions this HIL must answer

1. Immediate-mode power-on → STM32 user code (boot lab) — decides buffering and
   the "starting" display.
2. FunctionFS HID bind — decides whether a companion MCU is in the BOM.
3. Current under the real pipeline — decides the power-bank spec and the v2
   battery footprint's sizing.
4. PM4125 line-out as an ALSA card on the stock image — or the audio chain
   changes (tracked in the audio chat).

Everything else (Piper latency, bridge latency, key-to-sound) changes firmware,
not the PCB, and can run after the freeze.
