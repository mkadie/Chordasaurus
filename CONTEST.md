# CONTEST — Build the Autodesk University 2027 Product (Hackster)

**Pulled from Google Drive on 2026-10-07** — the Drive doc "Contests / README.md"
(created 2026-10-07 02:00 UTC, in the My Drive root). This answers PLAN.md
unknown 1. The Drive doc is the authority for contest facts; this file is the
copy that lives with the code, plus the places where it collides with what this
repo has already measured or decided.

Source: <https://docs.google.com/document/d/1I-ZD0pQ0pNWwp9bcwurumDjH6XcWoamWlV4C7uNV1T8/edit>

## The contest

| | |
|---|---|
| platform | Hackster |
| partners | Arduino, Autodesk, PCBWay, Qualcomm |
| submissions close | **20 Dec 2026** |
| winners | by 29 Jan 2027 |
| prizes | $4,000+ across three awards, incl. **Best Use of Arduino UNO Q ($1,000)** |

**The brief, verbatim, and it decides everything:** *"the most connected and
creative accessory that can be put into production for Autodesk University 2027
— a smart accessory you can wear, attach, clip, or carry"*, portable enough for
carry-on, that any Autodesk customer could use.

### Judging, out of 100

| criterion | points |
|---|---|
| creativity | 30 |
| documentation | 20 |
| complete BOM | 20 |
| schematics | 10 |
| Fusion use | 10 |
| code and contribution | 10 |

### Required deliverables

An Autodesk **Fusion .f3d**, a **PCBWay enclosure**, schematics, full BOM,
instructions, images, video, cover image.

### Schedule change — 2026-10-13 (T-Rex)

**Design freeze pulled in to ~20 Oct; test-board order goes to PCBWay that
week.** Reason: T-Rex is moving house in the 27 Oct – 3 Nov window, so
fabrication should run during the move instead of the freeze. The revision
order then sits comfortably before the 26 Nov last-PCBWay date. Ship the
order to the new address if it will be ready on arrival.

### The real deadline is not 20 December

| milestone | date | T− |
|---|---|---|
| **design freeze allowing one revision** | **29 Oct** | **52** |
| order for one revision cycle | 5 Nov | 45 |
| last PCBWay order that can still arrive | 26 Nov | 24 |
| hardware in hand | 10 Dec | 10 |
| write-up and video done | 13 Dec | 7 |
| submissions close | 20 Dec | 0 |

**From 7 Oct that is 22 days to freeze.** One entry done properly; a second only
if the first is ahead by early November.

### Entry candidates, ranked by fit (from the Drive doc)

| candidate | fit to brief | maturity | power |
|---|---|---|---|
| **T-Rex Talker MVP** | strong — carried, battery, speaking, multi-lingual | highest: units deployed, BOM proven | 10.5 h on one 18650 |
| **braille keypad** | strong — pocket HID | **design document not yet in hand** | needs companion MCU |
| head pointer | medium — better with its own display | measured, not packaged | 8.5 h on one 18650 |
| remote gaze bar | weak — appliance, not accessory | highest CAD maturity | 2.6 h |
| T-Rex Talker Watch | strongest on "wear" | in development, likely too immature | unknown |

> **Collision with this repo.** The Drive doc describes the braille keypad as a
> "pocket **BT** HID". The scale constraint in CLAUDE.md / PLAN.md (hundreds of
> units in one hall, stated 2026-10-06) rules BLE HID out for anything
> functional. The keypad is still a strong fit — but as **wired USB HID**, and
> that is what the companion-MCU line in the table has to mean.

### Two gating measurements the Drive doc could not take

1. **UNO Q power, on this board.** Every figure the doc has (idle 0.50 W,
   suspend 0.435 W, off 0.14 W) is community-measured. Needed: idle, suspend,
   poweroff, and the real pipeline running.
   > **Collision.** This repo measured on 2026-10-07 that `systemctl poweroff`
   > **reboots** the board. "Off" here can only mean the cable pulled; a
   > 0.14 W "off" state is not reachable in software on this image.
2. **Does the STM32U585 leave reset at power-on?** Toggle a GPIO in `setup()`,
   scope power-on to first edge, in the default startup mode and in
   **Tools → Startup Mode → Immediate**. This decides whether a companion MCU is
   in the BOM and whether the enclosure holds one PCB or two — and the enclosure
   is the thing with the 22-day freeze.
   **This is the experiment.** The rig, sketch, timer firmware and runner were
   uploaded to Drive an hour after the contest doc and are mirrored at
   `/home/trex/claude/unoQ/chord_braille/unoq-boot-lab/`. See RESULTS.md for what was
   verified on 2026-10-07 before any wiring.

### Division of work (from the Drive doc)

- **The project owner** owns the .f3d, schematic capture, PCB and enclosure.
  Fusion use is scored on its own and native modelling shows where an imported
  STEP does not.
- **Claude** owns derivations, geometry constraints, BOM, power budgets, test
  protocols and the write-up — 40 of the 100 points.

Geometry goes to the owner as dimensioned constraints plus a STEP for reference,
not as the deliverable model.

## Closed contests, for the record

- **Invent the Future with Arduino UNO Q and App Lab** (Hackster) — closed
  13 Sep 2026, **winners announced 9 Oct 2026.** If an entry won it, that project
  cannot be entered at AU 2027. Check on 9 Oct.
- **Assistive Innovation Challenge 2026** (Devpost) — ended 20 Sep; students
  only, software only.
- **DigiKey / Arduino UNO Q Dream Lab** — submitted and published 30 Sep. The
  gaze project's entry.
- **Hackaday** — small themed challenges with $150 DigiKey certificates; the
  2026 Retrocomputing Challenge (27 Oct) does not fit. No 2026 Hackaday Prize
  found. Worth asking them directly.

## Where the rest lives

The Drive "Contests" workspace has `au2027/` (entry plan, power and
architecture, boot, MCU tier, source audit, the contest landscape as of
2026-10-06, and the models as `.py`), `dreamlab-2026/`, `braille-keypad/`
(prepared, empty) and `shared/` (copies; originals stay in the research
workspace). **Only the README and the `unoq-boot-lab` folder were on Drive as
of 2026-10-07 03:35 UTC** — the `au2027/` files named in the README's layout
were not found by search and may not have been uploaded yet.

## Headline numbers the Drive doc carries, so they are not lost

| | |
|---|---|
| eye gaze, faire population | **6.26°** pooled, 5.78° median/visitor, 125 sessions, 2413 throws |
| eye gaze, developer | 3.27° |
| **head pointing, developer** | **1.36°** (RMS 0.0359 of screen), 100% detection, 0 losses in 359 frames |
| dominant failure | head yaw past 20°: valid throws 71% → 5%; pitch past 20°: 72% → 4% |
| distance as a cause | **refuted** — failed sessions moved 0.0 mm from calibration |
| seating | p50 495 mm, p5–p95 394–637 mm |
| landmark model | 46.6 ms = **97% of the frame**; GPU slower than CPU; no NPU |
| UNO Q idle / suspend / off (community) | 0.50 W / 0.435 W / 0.14 W |
| UNO Q boot (community, one logic-analyser run) | 43.06 s to first MCU instruction, 46.37 s to Linux |

Do not quote developer figures against population figures.
