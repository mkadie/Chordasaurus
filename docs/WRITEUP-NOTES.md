# Write-up notes — claims to carry into the Hackster submission

Collected as decisions land, so the documentation (20 points) is built from
the record rather than from memory. Every claim needs its evidence next to it.

Research write-ups (simulated tree testing, the connectors study, Spell it, LLMs on an Arm board) have their
own notes, started in `docs/papers/` on 2026-12-03 and now in `papers/` of AAC-Findability-Vocabulary-Research; this file stays the Hackster submission.

## Claim discipline (handoff, 2026-10-07)

- "Supports multiple encodings" only if at least two are selectable on the device.
- "Multilingual" only if one non-English liblouis table and Piper voice is demonstrated.
- Never quote a developer figure against a population figure; label every number.

## Claims

| claim | evidence needed | status |
|---|---|---|
| Core AAC code supports three displays (HS180S10B 1.77″ TFT, HS20HS072RX, HS91L02W2C01 0.91″ OLED); the device can switch display if supply requires, with a lesser experience on smaller screens | CircuitPython AAC code (exists); STM32 driver port for this device; a photo or video of the alternates running | firmware support to port; hardware switch needs a footprint or a board revision — see DECISIONS.md |
| Supply resilience: board carries an unpopulated header for the HS96L03W2C03 0.96″ OLED (LCSC C5248080) as a fallback if HS180S10B stock runs short | schematic, PCB render, photo of the fallback screen running (both in inventory) | decided |
| Wired USB is the primary host link; BLE HID is opt-in and off by default, because hundreds of units share one hall's radio band | BLE three-state setting demonstrated; scale-constraint reasoning (CLAUDE.md) | design decided, not built |
| The device is usable before speech is ready — STM32-driven start screen, Mode menu and haptics from power-on | boot-lab timings (Immediate mode); video of the start screen | assumed; boot rig to verify |
| Second-source plan for the haptic driver: DRV2605L (LCSC C425927, C527464) and DRV2605LTDGSRQ1 (C2150588), 732 on LCSC 2026-10-07, TI direct as backup | stock snapshot with date | recorded |
| The speaker chain was **measured, not guessed**: 64 log-sine sweeps, two uncalibrated USB mics (RØDE VideoMic NTG on-axis, Realtek condenser off-axis), run-to-run spread 0.2 dB (p95−p5), chain linear within ±1 dB between −12 and −24 dBFS | RESULTS.md 2026-11-18 12:40 (tables); `tools/speakerfr/results/2026-11-18/speaker_response.html` (chart); raw takes on the Ventuno | **measured** |
| The 23 mm speaker has **nothing below 300 Hz** and a **+16 to +26 dB peak at 2 kHz** re 1 kHz; a correction filter (all-cut, +8 dB boost cap, 180 Hz high-pass) brings the 700 Hz–16 kHz span from 40 dB to 14 dB on-axis, verified by re-measurement | same section, "Verified by measurement" table; `aac/app/speaker_eq.json` is the filter, versioned with the measurement that produced it | **measured**; whether it is the shipped default is the user's ear (trial since 2026-11-18 14:25) |
| **The two mic positions disagree by 10–13 dB at 2 kHz**, so there is no single "true" response for a speaker this directive; the filter uses their dB-mean and the write-up must say so | same section | measured — state it as a limit, not a result |
| Flattening this driver costs ~22 dB of loudness (acoustic output is dominated by the 2 kHz region the filter cuts); getting it back is an electrical-level question (line-out Vrms, DECISIONS' 0.13 Vrms invariant) | RESULTS 2026-11-18 14:00 "EQ loudness, measured" | measured; the clip point is now measured acoustically (2026-11-20, next row) |
| The output chain's **clip point is measured, not assumed**: hard clipping from ≈ −13 dB re full scale (1 kHz bursts, fundamental compression + odd harmonics; identical at the same level through two digital/file splits → an analog limit); **Piper peaks at 0 dBFS**, so at the shipped −10 dB the loudest syllables already clip — there is no clean headroom above today's volume, and more loudness needs a peak limiter, not gain | RESULTS 2026-11-20 03:50 (table); `tools/speakerfr/results/2026-11-20-volume/`; raw takes on the Ventuno | **measured**; limiter-vs-trim decision pending |
| The device is **usable before speech is ready**: keys, haptics and the status screen run from ~1 s after power (MCU in Immediate startup mode), speech from ~34 s | RESULTS 2026-11-19 14:14 (kernel-clock timeline; MCU uptime vs Linux clock); video of a cold boot still to shoot | **measured** (warm reboot; cold power-cycle to confirm) |
| The display's **ST7789 init sequence is timing-sensitive at cold power-on; pixel writes are not** — firmware 0.1.4 inits slow and draws fast (clear 162 ms) | RESULTS 2026-11-18 14:45 (relay-only discrimination, no reflash); cold power-cycle proof pending | diagnosed; proof pending |

## Development record (process, for the documentation score)

| date | step | artefact |
|---|---|---|
| 2026-10-07 | Bottom-key layout chosen by printing two variants — A: straight column near the middle; B: following the finger wrap from ANSUR II P50 finger lengths — and comparing them by feel on real hands | `mech/bottom-key-feel/` (CadQuery source, STL, STEP, preview) + tester notes |
| 2026-10-07 → 2026-11-18 | Speaker DSP: **planned** as closed-loop optimisation against a JBL reference (`docs/DSP-TUNING.md`); **done** instead as a direct measurement — the chain turned out linear, so one inverse filter from the measured response does the job and the optimiser was not needed. Say in the write-up that the plan changed and why | `docs/DSP-TUNING.md` (plan, kept), RESULTS 2026-11-18 12:40 (what was done), `tools/speakerfr/` |
| 2026-10-08 | Encoding survey and a new AAC phrase selector: ordered held key sequences through a library-style hierarchy (8, 7, 6 … choices per level; 400 phrases within three presses) | `docs/ENCODINGS.md`; prior-art search before claiming novelty |
| 2026-10-08 | High-school vocabulary (1 790 words) and a math list (180 entries) organised as no-reuse trees; every node has a screen label, spoken form and written form | `aac/library/`, `out/vocabulary-high-school.xlsx` |
| 2026-10-08 | Print-off result: **B (finger-wrap) beat A (straight column)**; both holds felt good. One tester so far; widen before final | `mech/bottom-key-feel/README.md`, DECISIONS.md |
| 2026-11-18 | **Two-mic frequency response of the speaker chain** at the shipped volume (−10 dB, compander off): 64 sweeps in 20 min, Farina deconvolution, HD2/HD3 from the pre-echoes; correction filter built and verified by re-measurement; before/after speech spectra | RESULTS 2026-11-18 12:40; `speaker_response.html`; `tools/speakerfr/README.md` (exact commands, reproducible on another unit) |
| 2026-11-18 | **Negative result, worth a paragraph**: the on-device player had never applied any voicing — the mixer opened at 44.1 kHz stereo, the shaper declined the mismatch silently and raw files played. Every by-ear verdict before 14:25 was on a file player, not the device. Fix: resample in the shaper, and **log every fallback** so it cannot be silent again | RESULTS 2026-11-18 14:00; `aac/app/speech.py`, `tests/test_player.py` |
| 2026-11-18 | Blank TFT after a cold boot diagnosed **through the relay command port without a reflash**: full-speed re-init failed, slow re-init worked, full-speed drawing after it is clean → firmware 0.1.4 inits slow, draws fast | RESULTS 2026-11-18 14:45; user's photo of the blank panel; firmware `app/chord-braille/sketch/st7789.h` |
| 2026-11-19 | **Boot budget cut from ~68 s to ~34 s power-on → speaking, and the keys/haptics/screen alive from ~1 s**: read the daemon's source (a 30×500 ms retry on missing PipeWire units → stub units), measured that a sketch-less App Lab app leaves the MCU alone, built the firmware for Immediate startup with the Bridge handshake on its own thread, flashed it outside the daemon. Before/after table | RESULTS 2026-11-19 14:14; `tools/fw/`, `bin/flash-immediate`, `setup/unoq/pipewire-stub/` |
| 2026-11-19 | **Negative result, worth a paragraph**: 1 boot in 8 came up with no sound card (the ADSP never announced its audio service; every audio driver sat in deferred probe) — a mute device that looks alive. Diagnosed from kernel logs, recovered by restarting the ADSP in 0.3 s, turned into a root watchdog + a card wait + a retrying player | RESULTS 2026-11-19 13:35; `setup/unoq/audio-watchdog.sh` |
| 2026-11-19 | Speaker re-measured **in the V3 case**: the case adds 8–19 dB at 1.5 kHz and 4–9 kHz; case-specific filter verified (span 36 → 9 dB on-axis); the user's ear decides which table ships | RESULTS 2026-11-19 13:45; `results/2026-11-19-case/speaker_response.html`; `aac/app/speaker_eq_case.json` |
| 2026-11-19 | References collected: 50 primary sources across braille input, AAC, latency perception, sweep measurement, TTS, platform, accessibility standards — plus a list of 14 claims that have **no** published support and must be worded as ours | `docs/REFERENCES.md` |
| 2026-11-18 | Every `aplay` close pops (7 ms, fixed level, ~0.2 s after the file ends); the service's pygame mixer holds the stream open so spoken words do not. A constraint on any future player | RESULTS 2026-11-18 12:40 "NEGATIVE / side findings" |
| 2026-11-20 | **Volume headroom test**: stepped 1 kHz bursts to the clip point with both mics, case-corrected THD and compression, two digital/file splits at the same level to prove an analog limit; Piper peak level measured on the board; three bench traps recorded | RESULTS 2026-11-20 03:50; `tools/speakerfr/results/2026-11-20-volume/` |

## Case and buttons — SEPARATE write-up and video (user, 2026-11-19)

The user's verdict after a day with the device in its case: **the buttons are very good.** They
want the case and the buttons written up and filmed **on their own**, not folded into the main
submission text. Rule from here: the main write-up refers to them in one line and links out;
everything about them collects under this heading until that piece exists.

What is already on record, to be pulled into that piece:

- **Grip and key layout**: fingers on the bottom, thumbs on top; top set for the desk, recessed
  bottom set hand-held; thumbs = space, pinkies = backspace / enter outboard (DECISIONS.md).
- **Bottom-key position chosen by printing two variants** (A straight column, B following the
  finger wrap from ANSUR II P50 finger lengths) and comparing by feel on real hands; **B won**,
  one tester so far — `mech/bottom-key-feel/` (CadQuery source, STL, STEP, preview, tester notes).
- Keycaps: stack kept low, height added in the caps; 12 × 12 cap-mount switches (DECISIONS.md).
- Case: retention by screws + standoffs through the stack, ribs over the screw points; TFT
  window; the speaker-body screw keep-out; four case numbers still to be measured (RESTART).
- The front thumb buttons of DR-005 are **probably superseded** — re-test and mark it before
  the piece claims a button count.
- Encoder: press with no rotation flips the screen 180° (desk ↔ hand-held); rotate opens the menu.

Still needed for that piece: photos of the case open and closed, a video of the hands on the
buttons (both grips), the four case numbers, more than one tester on the key feel, and the
user's own words on why the buttons feel good (travel, recess depth, spacing) — ask, do not infer.

