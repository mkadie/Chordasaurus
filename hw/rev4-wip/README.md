# rev4 primary board — work in progress (2026-11-22)

`chord_braille-primary-rev4-wip.sch` / `.brd` (and the Fusion archive `.f3z`): the rev3 primary with four changes, **routed by T-Rex in Fusion** and
checked here. The bottom board is unchanged from rev3. **Not ordered and not built.**

| Change | Why |
|---|---|
| **DISP3 turned 180° about its signal-pad row.** The 12 signal pads and their nets are unchanged; the body and mounting pads are now on the speaker side, with the mouth at y 44.17 facing the speaker. | The rev3 footprint was an FH12 pattern, and the fitted Ckmtw F-FPC0M12P-G330 takes the cable on the side away from its leads. On rev3 its mouth faced the encoder, so the LCD's folded tail could not enter. See `hw/fusion/lib/make_hs20hs072rx.py`. |
| Q1, R14, R21, R30 moved; one GND via moved | They cleared the new DISP3 body and mounting pads. |
| **ENC1 lug holes M1/M2:** drill 2.0 → 2.8, pad 3.0 → 3.6 | The lugs measure just under 2.5 mm; the assembler cut them off on rev3. |
| **ALI_TOUCHSCREEN pads:** long oval → octagon, drill 1.016 | T-Rex's request, as SSIRacing MA14-1. |
| **New `ALI_TOUCHSCREEN_8`** (1×8, 0.1" toward the display, centred): pins 1–8 = ALI pins 1–8 (+3V3, GND, TFT_CS, TFT_RST, TFT_DC, TFT_MOSI, TFT_SCK, LED). BACKLIGHT and R36 moved for it. | It lets the 8-pin screen module sit centred; it matches T-Rex's adapter PCB. |
| **Ribbon backlight supply +5V → +3V3** (feeds R21 → `BL24_A`; Q1, R14, R30 unchanged). Made in Fusion by the user on 2026-11-26; the `.sch`/`.brd`/`.f3z` here carry it (re-exported 2026-11-27, checks below rerun). | The one change of the 26 Nov pass, kept small on purpose. R21 stays 33 Ω: the arithmetic said ≈ 9 mA, but tried from 3.3 V it looked fine indoors, perhaps a little dim outdoors (user, 2026-11-27; DECISIONS § rev4). |

## Checked (scripts here; this is not Fusion's DRC)
- `check_board.py`:
  - 0 different-net clearance violations at the file's 6 mil rule;
  - every net fully connected by copper, no airwires;
  - no copper within 40 mil of the edge.
- `check_rev4.py`: schematic and board agree on all 287 pad-to-net assignments. U$15 / U$16 are board-only test points.
- Case fit (`mech/case`): every board keep-out against every printed part is 0, and the LCD tail reaches DISP3 with
  0.7–1.4 mm slack (`mech/case/tail_check.py`).

## Not verified
- **Backlight current from 3.3 V through R21 33 Ω**: judged by eye only (fine indoors, maybe dim outside, 2026-11-27); not measured.
- **The through-hole module's backlight does not switch off** on this version (LED pin → BACKLIGHT 0R → +3V3). Known, deferred to the next revision as change request mkadie/chord_braille#16; the module is a nice-to-have, the ribbon LCD is the mass-manufacturable fit (DECISIONS 2026-11-26).
- The DISP3 mounting-pad position (FH12 offset, mirrored) against the Ckmtw drawing.
- The connector's **bottom** contacts: the folded tail presents its contacts face-down, and only face-up is proven
  (rev3, straight tail).
- Silkscreen overlaps. ENC1 lugs M1/M2 are on no net.
- The connector's own pin 1 sits on pad 12, so its pick-and-place rotation is 180° from rev3.

`apply_rev4_edits.py` is the script that made the first three edits to the rev3 files before routing. It is kept
as a record and refuses to run.
