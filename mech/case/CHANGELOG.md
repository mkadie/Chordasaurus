# v12 (22 Nov 2026) — rev4 primary board: DISP3 flipped, keep-outs updated, no printed part changes
- **Tail check** (`tail_check.py`, T-Rex's ruler photos):
  - The LCD's own tail is 20.7–21.4 long with 3.5 inserted. It fits the opening: the fold bulges 1.3 into the 1.8 strip.
  - It was 2.1–2.8 short of a DISP3 rotated about its footprint centre.
  - On rev4, DISP3 is turned 180° about its signal-pad row instead (mouth at y 44.17, facing the speaker), which
    leaves 0.7–1.4 slack.
- **`case.py` for the contest build:**
  - `DISP3_BODY` is now at the rev4 position.
  - `REV4_PARTS` holds the moved parts (Q1, R14, R21, R30, BACKLIGHT, R36).
  - `ALT_HEADERS` holds the pad rows of ALI_TOUCHSCREEN and the new ALI_TOUCHSCREEN_8.
  - All three are in `keepout_bodies()`; the rev3 build keeps the scanned DISP3.
- **ENC1** stays at (55, 93); a trial move of 1.0 collided with the panel by 4.5 mm³ and was reverted on the board.
- **Checks:** every keep-out body against every printed part is 0 for both builds; the tail against top_w_tray is 0.
  Printed parts are unchanged from v8/v8b/v9, so they were not re-exported.
- **Assembly instructions:** the LCD goes in after the panel is screwed down, connected through the opening.

---

# v11 (22 Nov 2026) — PCB keep-out models in the assembly
- T-Rex: put 3D models of the top and bottom PCBs, from what has been determined, in the full assembly STEP.
  They are mainly a keep-out zone.
- `case.keepout_bodies()` returns 54 solids in the use frame (55 for rev3: + the ribbon adapter). `build_assembly.py`
  writes `case_assembly.step` (printed parts + keys + keep-outs) and `pcb_keepout.step` (boards and parts only).
  `export_keys_2color.py` now calls it.
- Contents, and where each comes from:
  - **Boards:** primary and bottom, 110 × 102 R5 × 1.6 (calipers), stack holes Ø4.0 + corner hole Ø3.2.
  - **UNO Q:** 53.34 × 68.58 × 1.6, 4 Arduino holes. 8.5 parts zone on its top face (the shield-header height), with
    Ø6.4 hole rings left clear. USB-C plug envelope.
  - **J1A/J1B:** FTSH+FLE mated, 4.4 tall (stack). x 7.2–47.1 from the CPL (pin 1 at 45.59). The 3.9 width is an
    estimate.
  - **J4:** 4 shield headers spanning the bottom board to the UNO Q (CPL), tails 1.3 (T-Rex).
  - **18 PTS526:** 5.2 × 5.2 × 1.5 at the CPL positions.
  - **EC11:** body, shaft and knob from the scan; pins under the primary are a 3.0 estimate.
  - **From the scan:** speaker, haptic motor (+1 spin clearance), DISP3, the parts under the LCD tray.
  - **LCD:** panel, tail fold, rev3 adapter.
- Check, both builds: every keep-out vs top_w_tray, tub, spacer_frame, spacer_4, spacer_11 and bezel_insert = 0.
  check.py's old "PCB vs tub" 20.9 / 26.5 came from square-cornered board boxes; with the real R5 outline it is 0.
- Section: `out11/assembly_section_keepout.png`.

---

# v10 (22 Nov 2026) — four single-colour PCBWay key sets
- T-Rex asked for 4 sets:
  1. label recessed 0.8, with braille;
  2. label recessed 0.8, no braille;
  3. flat where the label goes (laser-engraved), with braille;
  4. flat, no braille (laser-engraved).
- `key_single(..., braille, label)` / `label_artwork()` in case.py; `key_local(..., braille=False)` gives the plain
  top. `export_keysets.py` → `out10/set*/step_pcbway_upload` (18 STEP each) + `stl`.
- Laser artwork for sets 3/4: `out10/laser_artwork_sets3_4/` holds one 1:1 SVG per key plus an 18-key sheet.
  - Black = engrave.
  - Red hairline = cap outline, for registration.
  - Blue triangle = hinge-bar edge; with that edge up, the label reads upright.
  - The artwork is the same solid as the set 1/2 recess cutter, so the position is identical.
- Checks:
  - 72/72 PASS printability, one valid solid each, mesh volume matches the CAD.
  - Set 1 is identical to the v7c two-colour body (2545.89 / 1877.08 mm³ on SW1 / SW12).
  - Label strokes are about 0.7–0.75 wide: <10 % of the label area survives a 0.8-wide erosion. As 0.8-deep
    grooves that is marginal on a 0.4 nozzle and crisp on SLA/MJF, so note it in the PCBWay remarks or pick a
    resin/MJF process for sets 1/2.

---

# v9 (22 Nov 2026) — assembly instructions in every 3D-print zip
- T-Rex: every 3D-printed files zip carries assembly instructions with a picture of where the keys go, with the
  keys identified in large text.
- `assembly_views.py` draws 4 pictures, every one with the USB-C edge at the top:
  1. front face;
  2. panel inside (pressing the top keys in);
  3. back face;
  4. tub inside (pressing the back keys in).
  Each key shows its SW number (26 pt), its function and legend, the cap, and the hinge bar + anchors.
- `ASSEMBLY.md` holds the text; `make_assembly_doc.py` builds `ASSEMBLY.pdf` (text + the 4 figures).
- `export_keys_2color.py` writes to `out9` (`CHORD_OUT`). The assembly STEP now uses top_w_tray, the v8b tub and
  spacer_frame (`case_assembly.step`).
- Verified:
  - STEP volumes match out8 / out8b / out7e;
  - key meshes are identical to v7c, except that the four shifted back keys are translated by their bias in their
    own frame.

---

# v8b (21 Nov 2026) — back caps clear the J4 shield-header tails
- T-Rex test print: the bottom board's J4 header tails stick out 1.3 on the key face and hit the back keys' pocket
  ribs. The CPL puts the rows at x_b 58.7 (J4A y 18.8–41.7, J4B y 45.7–63.5) and x_b 106.96 (J4C/J4D).
  Only the centre row interferes: the SW13 rib sat right on it, and the SW12 rib was 1.3 inside it.
- Fix: the caps slide outward along their long axis (`BOT_SHIFT`). DOT2/DOT5 move 5.75 and DOT3/DOT6 move 3.0,
  the minimum for 0.5 clearance to a 2.0-wide pad + fillet envelope. SW15/SW16 are mirrored so both hands reach the
  same. Each switch stays under its cap, 5.25 / 8.0 from the inner end; braille and labels move with the cap.
- Only the tub changes. Key parts are identical: bias just translates the whole key in its own frame.
- check.py now carries `J4_TAILS` (bottom-board CPL) at `J4_TAIL_H` 1.3 + 0.5.
- Checks:
  - Tails vs tub 0 (all 4 rows); each back key's contact is the usual 1.387 (crush ribs + preload); key/key 0.
  - Tub printability PASS, watertight, min wall 0.83 (v7e 0.80).
- Plan: `out8b/back_keys_vs_J4_tails.png`.

---

# v8 (21 Nov 2026) — `top_w_tray`: LCD tray fused into the panel (cabled builds)
- T-Rex: the separate tray needed supports and was fiddly to align; push the LCD through the panel instead.
- `top_shell(with_tray=True)` / `lcd_tray(fused=True)`. One piece, prints **face-down like panel_top, no supports**.
  Replaces `panel_top` + `lcd_tray`; tub, keys, `bezel_insert` (cab_ring) and screws unchanged.
- Changes forced by printing it face-down:
  - **Seats are 45° chamfers, not flat ledges.** A flat 1.2 seat would be a cantilever into the open LCD hole.
    The chamfer passes through the LCD's bottom long edges at `lcd_z0` (5.5 contest / 6.8 rev3), so the LCD
    self-centres on line contact, and the insert plug clamps it from above as before.
  - Speaker-end fence wall removed across the opening (it sat in the face-open tail-fold strip, so its top was a 1.4
    overhang). The corners stay.
  - SW2/SW6 hinge-rib gaps: the flat-topped posts are replaced by 1.4 posts whose top is the ledge's 45° underside
    carried 0.2 out. Without them, the ledge read 0.3–0.6 thick there.
  - The fence stops `TRAY_FLOAT` 0.3 above the PCB, so the screws clamp the bosses and not the fence.
- Checks (contest and rev3):
  - Interference 0 except the designed insert crush ribs (2.40 / 0.84); the PCB-in-tub overlap matches v7e.
  - Keys, parts under the fence, motor, tail fold, rev3 adapter, DISP3: 0.
  - LCD insertion sweep from the face down to `lcd_z0`: 0. Seat contact at −0.02: yes, both edges.
  - fdm `check_printability`: PASS, no overhang or bridge flags beyond the panel's own 2.0. The naive fused version
    (flat ledges + posts) flags 1.3–1.4 spans.
  - Walls: min 0.99 contest / 0.83 rev3, none < 0.8 (panel_top alone: 0.91).
- Assembly order: panel on the stack → LCD (tail folded, FFC already on DISP3) pushed in from the face onto the seats → insert.
- Section: `out8/top_w_tray_section.png`.

---

# v7e (20 Nov 2026) — spacer frame edge chamfers
- `spacer_frame`: 1 × 45° chamfer round the bed face (against elephant's foot) and round the top, which on the frame
  means the top of both pieces either side of the encoder pocket (T-Rex's rules). Holes keep their 0.5 entry chamfers.
- Checks unchanged (0 interference, PASS, min wall 3.0). Nothing else changed.

---

# v7d (20 Nov 2026) — spacer frame corners rounded
- Every plan corner of `spacer_frame` is rounded with true arcs: R3 at the inside of the L, the bar ends and the
  encoder-pocket walls; R4.9 at the two board corners, following the R5 outline. Smoother toolpaths, no 90° stops.
  T-Rex's rule of thumb: ≥ 2 mm, larger often looks better.
- Interference, printability and wall checks unchanged (all 0 / PASS / min 3.0). Nothing else changed from v7c.

---

# v7c (20 Nov 2026) — one-piece spacer frame; stack 19.7
- `spacer_frame` replaces the three tube spacers at the stack holes round the UNO Q: (35.5, 96.5), (74.5, 96.5),
  (105, 5).
  - Shape: an L, one bar along the encoder edge and one down the right edge, 12 wide and 19.7 tall (T-Rex),
    clipped to the board outline. The UNO Q and the interior stay open.
  - 3.4 screw holes with 0.5 × 45° entry chamfers.
  - A 5 mm pocket (T-Rex) on the primary side over the encoder's through-hole pins, with 1.0 round their footprint.
  - Interference 0 with the UNO Q and its headers, J1, the USB-C plug, the encoder pins, the through-hole header
    tails (both variants), the chain-hole tubes, the tub and both boards.
  - Prints as modelled, no supports; thinnest wall 3.0.
- Only the UNO Q's own hole (3.04, 13.97) keeps tubes: `spacer_4` (4.4, primary → UNO Q) and `spacer_11` (now
  13.7, UNO Q → bottom board).
- **Stack 19.2 → 19.7** (`h_hdr` 13.2 → 13.7): the tub is 0.5 taller (device 44.5).
  - Counterbores 6.2 with M3 × 35.
  - The finger grooves (anchored at the back face) move 0.29 where they cross the panel, so every panel is
    re-exported to stay continuous with the new tub.
- **Checks:** every part PASSes and is watertight; interference 0 in every configuration apart from the designed
  insert crush ribs.

---

# v7b (20 Nov 2026) — self-tapping M3 holes instead of heat-set inserts, all panels
- Every panel variant (cabled contest, rev3 test, through_hole, through_hole_offset) now has an M3 self-tapping
  cavity (`M3ThreadCutter.step`, Thomas Sanladerer's design, Made with Layers) in its four screw bosses, placed as in T-Rex's panel_top_threaded.step:
  - 3.2 bore with three 0.75 lobes, leaving three ribs at Ø2.6 for the screw to cut;
  - 1.5 lead-in at the boss face (z 0, where the screw enters), cavity up to z 7.3 (3.0 of panel under the face).
  - Matches the cutter file to within 0.08 mm³ per boss.
- **Screws are now M3 × 35** (were × 30): 7.0 of thread engagement, tip 0.3 short of the cavity top. Tub counterbores
  7.7 → 5.7 deep; the 3.0 head still sits 2.7 below the back face.
- **Grooves unchanged** (`groove_lean = +1`, the same on every panel and the tub). T-Rex's older cabled print predates
  v6b; the cabled files here have the same grooves as the through-hole panels.
- **Checks:** every part PASSes printability and is watertight; 56/56 keys. Thinnest walls: panel 0.93, tub 0.83,
  through-hole panel 0.96. Interference unchanged (only the insert crush ribs touch).
- **PCBWay upload (cabled contest):** panel_top, tub, lcd_tray, bezel_insert + 18 key 3MFs = 22 rows.

---

# v7 + through_hole_offset (19 Nov 2026)
- `CHORD_WINDOW=through_hole_offset`: T-Rex's offset PCB moves the 1.8" module one pin row (0.1" = 2.54) away from
  the speaker.
  - Module, TFT, window, opening, ring and pry slot all move +2.54 toward the encoder. Module y 26.74–84.74; header
    row y 83.14 (rev3 frame, from the USB-C edge).
  - Speaker-end gap 0.41 → **2.95**. The module pocket no longer breaks into the speaker cavity, so no straight-sided
    merge is needed there.
  - Module pocket to encoder cavity: 1.21 web; to the knob well cone ≥ 1.36.
  - The SD socket still sits over DISP3, and the module PCB still clears the motor by 1.4.
- `bezel_ring_through_hole_offset` is the same part as `bezel_ring_through_hole` (it only moves with the opening),
  so a ring already printed fits. Tub, keys and spacers are shared.
- Checks: PASS, watertight, thinnest walls panel 0.99 / ring 0.99 (only at its chamfers); interference 0 apart from
  the 8 crush ribs (3.28 mm³).

---

# chord_braille case v7 — cabled screen goes in from the top; tub 2.2 taller (19 Nov 2026)

## Changes
- **Tub 2.2 mm taller** (T-Rex: needed for the real stack to fit). `h_hdr` 11.0 → 13.2 (UNO Q → bottom board).
  - Device 41.8 → 44.0 thick. The back face moves 2.2 down; back keys, finger grooves and screw counterbores follow.
  - Still M3 × 30: counterbores 5.5 → 7.7 deep, inside the 9.6 bosses. M3 × 35 would leave 2.7, under the 3.0 head.
  - Spacers: 17 → **19.2**, 11 → **13.2**, 4 unchanged (4.4).
  - The USB-C slot bottom and the UNO Q corner relief are also 2.2 deeper, so they still fit if the extra height is
    really in J1.
  - Rounded PCBs vs tub: 0.
- **Cabled LCD now goes in from the top** (`bezel_insert`), the same family as the through-hole ring T-Rex liked.
  - The panel's LCD opening (LCD + 0.15, plus the 1.8 tail-fold strip at the speaker end) runs right through.
    Assembly: connect the tail, lower the LCD through the panel onto the tray ledges, press the insert in.
  - Insert: 1.3 proud flange on three sides (none at the encoder end, where there's only 0.9 of face before the
    knob well). The plug fills the opening down to 0.15 above the glass and holds the LCD on the tray.
  - 8 crush ribs, 0.15 into the wall, with 45° lead-ins (3 per long side, 2 at the speaker end). `TH_RIB_INT`
    sets the grip for both inserts.
  - Window = standard (active + 0.6) with a 2.0 × 45° viewing chamfer.
  - Pry slot in the face under the speaker-end flange.
  - Prints top-face down, no supports.
- **Through-hole files** are unchanged apart from sharing the new tub.

## Checks
- **Printability:** every part PASSes (no supports) and is watertight. 56/56 key STLs pass.
- **Thinnest walls:** panel 0.85, tub 0.80 (one edge sample), insert 1.00 (only at its chamfers), through-hole
  panel 0.97.
- **Interference (contest, rev3 and through-hole):**
  - The inserts touch the panel only at the crush ribs: 2.40 mm³ cabled, 3.28 mm³ through-hole.
  - Insert vs LCD, tail fold and tray: 0.
  - Everything else is unchanged and 0.
- **PCBWay upload (contest, cabled):** panel_top, tub, lcd_tray, bezel_insert STEPs + 18 key 3MFs = **22 rows**.
  For the through-hole build, swap panel_top → panel_top_through_hole and bezel_insert →
  bezel_ring_through_hole, and drop lcd_tray (21 rows).

---

# v6d (19 Nov 2026) — through-hole bezel ring is now a friction fit
- **Why not a snap:** the only undercut is the module-pocket ceiling at the ends of the opening (z 7.6), 0.4 above the
  module PCB, which is too little for a hook nose. A hook would also have only 0.175 to flex toward the TFT.
- **Ring (`bezel_ring_through_hole`):**
  - Skirt 1.25 thick, 2.9 deep (to 0.2 above the module PCB) on both long sides and the speaker end. 0.6 deep at
    the header end, where the TFT's FPC tail wraps down.
  - 8 crush ribs, 1.0 wide, 0.15 into the opening wall, with 45° lead-ins: 3 per long side, 2 on the speaker end.
    `TH_RIB_INT` sets the grip.
  - The ribs are the only contact with the panel (3.28 mm³ total); clear of the TFT, module, header and SD socket.
  - Prints top-face down, skirt and ribs up, no supports.
- **Panel (`panel_top_through_hole`):** a 6 × 2 × 0.6 pry slot in the face, 0.5 under the ring's speaker-end edge,
  1.2 clear of the opening. Nothing else changed.
- **Checks:** both PASS printability and are watertight. Thinnest walls: panel 0.97, ring 0.99 (only at its edge
  chamfers; the ring is 1.3 thick).

---

# chord_braille case v6c — through-hole screen variant (19 Nov 2026)

## through_hole (`CHORD_WINDOW=through_hole`): red 1.8" ST7735 module ("1.8 TFT SPI 128*160 V1.1", LCDWiki MSP1803)
- **Module:**
  - PCB 34.5 × 58.0 (LCDWiki).
  - Bare panel 34.0 × 45.83 (1.77" panel spec), assumed centred on the PCB.
  - 7.4 mm overall (T-Rex). Its SD socket rests on DISP3 (2.7), so the PCB underside is at ~5.6 and the TFT top at
    10.1, 0.2 below the face.
  - The 8-pin header solders into the 13-pad row at y 80.6, ~1.6 from the PCB's encoder-end edge (photos). That
    puts the module at y 24.2–82.2, 0.41 mm short of the speaker body in plan. **Check that number on the board.**
- **Panel (`panel_top_through_hole`):**
  - Pocket for the module PCB to 7.6, and to 8.7 over the header stubs.
  - TFT opening right through, TFT + 1.5 per side.
  - Window 30.8 × 37.5, its encoder-side edge 10 mm toward the speaker from the standard window (it lives in the
    ring).
  - The speaker cavity gets straight sides running up into the module pocket. A straight pocket edge across the
    circle left 21° knife wedges.
  - The LCD tray is not used in this variant.
- **Bezel ring (`bezel_ring_through_hole`, T-Rex's choice over a thicker panel):**
  - 1.3 proud of the face, glued flat on it.
  - A 1.25 × 0.6 skirt drops into the opening, 0.075 clear of its wall and 0.175 clear of the TFT. It locates the
    ring and centres the module.
  - Underside over the TFT is at the face (0.2 over the glass).
  - 0.6 × 45° chamfers on the top inner and outer edges.
  - Prints top-face down, skirt up, no supports. A raised frame on the panel itself can't print face-down: the face
    would overhang.
- **Standard panel also changed:** the speaker cavity is now 0.5 per side (was 0.7). The old cavity ran 0.6 past the
  board edge, leaving 1.05 to the lip groove; now 1.26. Nothing else changed. New `panel_top.step`/`.stl` replace
  the v6b ones in the PCBWay set.
- **Checks:** both panels and the ring PASS printability (no supports) and are watertight.
  - Thinnest walls: through_hole panel 1.13, ring 0.97 (only at its edge chamfers; the ring is 1.3 thick),
    standard panel 0.80 (one edge sample).
  - Interference 0 for the module PCB, TFT, header, SD socket on DISP3, ring, motor + 1 mm, speaker, encoder,
    keys, tub; the standard build is unchanged.
  - Module PCB underside 5.6 over the motor top 4.2 (1.4).

---

# chord_braille case v6b — LCD corrected (36.3 wide, wide border + tail at the SPEAKER end), grooves mirrored

## v6b changes (19 Nov 2026), from T-Rex's test fit of v6
- **v6 had two errors, both mine.**
  - The LCD width came from the scan (33.9 mm). Calipers say **36.3 × 51.6**, so the v6 pocket was too narrow.
  - I turned the LCD 180°. **The tail end and the wide (7.86 mm) border always face the speaker.** That put the
    bezel and window 4.7 mm off.
- **Now:**
  - The LCD is centred on the rev3 datasheet position (x 37.04–73.34, y 31.85–83.45).
  - The window is the datasheet active area (39.89–70.49 × 39.71–80.51) + 0.6 mm.
  - `LCD_TAIL = "speaker"`, `LCD_W = 36.3`.
- **Finger grooves mirrored** (`groove_lean = +1`, the v4–v5b direction) so the fingers lie in them when the device
  is held. Back-face crossings are unchanged (still fitted to the back-key axes).
- **Two builds** (`CHORD_BUILD` env var):
  - **contest** (default; this is the PCBWay set). On the next board, DISP3 takes the LCD's own tail from the
    speaker side, with no adapter.
    - The tail wraps the speaker-end edge, which sits right over the haptic motor. LCD underside raised
      5.3 → 5.5, so the folded tail clears the can top by 1.1 mm (1.25 against the scan height).
    - Tape the tail flat to the LCD back at that end. A bowed tail is what would reach the exposed weight.
  - **rev3** (`rev3_test/`, for the board you have). DISP3 takes the cable from the encoder side, so the
    dual-ribbon adapter rides on the LCD back. With the tail at the speaker end it sits over DISP3 (~16–36 mm from
    the tail edge, as in your photos). So the LCD rides at 6.8: adapter 0.4 mm over DISP3, bezel 0.85 mm (test
    part, not for PCBWay).
    - Only `panel_top` and `lcd_tray` differ. The tub and keys are the same in both builds.
- **Panel tail pocket.** The tail leaves the glass ledge ~2.1 mm up and wraps the edge, so the panel now pockets
  1.8 mm beyond the speaker-end edge across the tail (v6 would have pinched it).
- **The wider LCD brings the SW2 and SW6 top-key hinge ribs within 0.9 mm** of the pocket. The tray wall stops for
  them (y 39.45–46.65), with a 1.6 post down to the PCB under the ledge there. The tray stays one solid with no
  knife edges, and the panel keeps the ribs.
- **Checks:**
  - All parts PASS printability (no supports) and are watertight.
  - Thinnest walls: panel 0.83, tub 0.88, tray 1.10.
  - 56/56 key STLs pass.
  - Interference is 0 for every scanned part in both builds: LCD, motor + 1 mm, DISP3, tail fold, adapter (rev3),
    encoder and knob, speaker, switches, USB-C, UNO Q, tray/panel, tray/tub, panel/tub. Keys touch only at the crush
    ribs + preload.
- PCBWay upload (contest): panel_top.step, tub.step, lcd_tray.step + 18 key 3MFs = 21 rows.

---

# chord_braille case v6 — tub + flat top panel + LCD tray, rebuilt on the 18 Nov scan

## What changed (18 Nov 2026)
**Architecture.** The split between the shells moves from z = -15.5 up to the top panel's underside (z = 4.3 above
the primary PCB):
- `tub` = back face, back keys, finger grooves and every side wall, up to the panel.
- `panel_top` = a flat 6 mm plate with the top keys, the display window, the knob well and the grille.
- `lcd_tray` (new, internal) = a fence that stands on the primary PCB round the LCD.

Assembly is all top-down and in plain view:
1. Back keys into the tub.
2. The pre-built board stack (bottom board + UNO Q + primary + spacers) drops in.
3. The LCD tray goes on the primary, with the adapter board and FPCs underneath.
4. The LCD goes into the tray.
5. Top keys into the panel; the panel drops on.
6. 4 × M3 × 30 from the back, as before.

**Scan registration.** The scan's main-PCB frame maps onto rev3 with scale 1.0025, rotation 90.0° and rms 0.23 mm
(max 0.53) over 5 holes, 10 buttons, the encoder and the speaker, so the rev3 placement data is confirmed. The scan's
board outline (105.1 × 112.7) is ~1.5 mm oversize on every side of the fab outline (102 × 110), while everything
inside it agrees to 0.2 mm: an edge over-read in the scan. The case keeps 110 × 102 R5 (rounded-outline check vs
the tub: 0 mm³). `scan/register.py` shows the fit.

**Problems the scan found in v5d**
- **Haptic motor (U$14): 4.2 mm tall** (scan 4.05) under a 4.3 mm panel underside, so 0.1 mm of clearance.
  The case never modelled it. Now: `MOTOR` + `motor_clear` = 1.0 mm on every side and above, with a pocket in the
  panel and a tunnel in the tray. Nothing is inside that envelope.
- **Speaker: Ø23.7 × 8.1**, modelled as Ø23.0 × 7.0, so the grille sat 1 mm into it. The cavity now runs to 8.4,
  leaving a 1.9 mm grille.
- **LCD FPC tail.** With the panel placed as the rev3 datasheet footprint has it, the 21.9-wide tail leaves the
  speaker-end edge 0.85 mm from the motor, and folding it under runs it straight across the motor.
  - v6 turns the LCD 180°: the tail leaves the ENCODER end and folds under toward the adapter. The UI is rotated in
    software.
  - The fold sits 0.8–1.0 mm from the encoder body.
  - `LCD_TAIL = "speaker"` puts the rev3 orientation back.
- Encoder (body 12.5 sq × 5.0, cap Ø8.6 to 18.8) and the 10 top buttons (1.5 tall, caliper) match the model.
  The knob stands 8.5 mm above the face.

**Display stack (scan)**
- LCD panel: 33.9 × 51.6 × 2.5. It sits at `lcd_z0` = 5.3 on two corbel ledges in the tray.
- Under it: 5.3 mm of clear height for the dual-ribbon adapter (3.7 tall) plus the FPCs, and 1.1 mm over the
  motor.
- The panel's LCD pocket clamps it from above (0.15 play).
- The window is the active area + 0.6, with a 1.15 mm 45° chamfer; the bezel lip stays 1.2 thick.

**USB-C.** The tub's user-edge slot is now open to the top, because the stack drops in from above. A filler tab
on the panel closes it down to 1.8 mm above the plug. The UNO Q corner relief is also open to the top.

**Tub reliefs.** Four top-key pocket ribs and the chain-hole boss reach up to 0.7 mm past the cavity. They used
to merge into the top shell's own wall. The tub wall gets matching 0.15 mm reliefs; the wall stays ≥ 3.1.

**LCD tray** (`lcd_tray`)
- 1.4 walls standing on the PCB; the tail end is open between its corners.
- 45° notches over every 0603, test pad and IC under its walls (rev3 brd), plus the motor tunnel.
- Prints exactly as modelled, with the PCB face on the bed and no supports. The notch ceilings are ≤ 9 mm bridges.

## Checks (v6)
- Printability: panel_top, tub and lcd_tray PASS (no supports). All watertight.
- Wall thickness:
  - panel minimum 0.80, < 1.2 on 0.04 % of samples;
  - tub minimum 0.78, a single edge sample;
  - tray minimum 1.10.
- Interference, all 0 against panel, tub and tray: panel/tub; UNO Q; headers; USB-C plug; LCD; motor + 1 mm; DISP3;
  encoder body and knob; speaker; switches; the adapter zone under the LCD; tray/panel; tray/tub. Keys only at crush
  ribs + preload.
- PCBWay upload: panel_top.step, tub.step, lcd_tray.step + 18 key 3MFs = **21 rows** (≤ 24). Spacers stay
  home-printed or M3 standoffs.

## Settled 18 Nov (T-Rex's answers + photos)
- **Board outline 110.0 × 102.0** by calipers, which confirms the scan over-read. The case is unchanged.
- **Motor weight is exposed but stays inside the can's height.** The 1.0 mm envelope on every side and above
  covers it; nothing is inside.
- **Display stack, as built:**
  - the LCD's own short tail folds over the back of the LCD into the dual-ribbon adapter;
  - the adapter is taped to the LCD back, connectors toward the PCB, hanging 3.7 mm;
  - a white 12-way FFC runs from the adapter to DISP3.
- **Why the 180° LCD turn stays:**
  - The adapter rides on the LCD, so wherever it sits it hangs over the board.
  - With the tail at the speaker end (as built in the old shell), the adapter lands on DISP3 (2.7 tall). Avoiding
    it would need the LCD at ~6.7, leaving ~1 mm of bezel.
  - With the tail at the encoder end (v6), the adapter clears DISP3, and the FFC drops straight into DISP3 from the
    encoder side, the direction this board takes it.
- **Placement rule:** the adapter's far edge stays within **28.8 mm of the LCD's tail edge**, centred across the
  width (`ADAPTER_MAX_FROM_TAIL`). At that limit it clears DISP3 by 1.0 mm in plan and the 0603s under it by
  0.7 mm.
  - In the photos it sits ~16–35 mm from the tail edge, so slide it ~6 mm toward the tail. The tail's slack bows
    into the free space beside it.
  - A shorter FFC (~30 mm) tidies the run; the long one folds under the LCD.
- **Next board revision (flagged, not changed):** turning DISP3 to take the cable from the speaker side lets the
  LCD's own tail reach without the adapter. But that tail fold sits right over the haptic motor (fold 0.85 mm from
  the LCD edge, motor top 4.2, exposed weight). If DISP3 turns, move the motor out of x 43–65 near y 27–33, or
  keep the encoder-end tail and put DISP3 within the tail's ~19 mm reach of that end.

## Open, before ordering
- Fit the turned LCD + adapter in the printed tray once: the tail into the adapter, the adapter within 28.8 mm.

---

# chord_braille case v5d — braille centred on every cap, larger back keys

## v5d changes (18 Nov 2026)
- **Braille centred on every key** (both faces), where the fingertip lands. The printed label moves to the band at
  the reading-left end of the cap, 1 mm clear of the dots and vertically centred. Two-letter labels (BS, EN, SP)
  stack one letter over the other, which keeps them at 4.2 mm instead of ~2.8 mm on one line. Digits stay 5.0 mm.
- **Back keys 16 x 12 -> 22 x 13 mm** (`BOT_CAP`), still centred on their switches. Length went to 22 (same as
  the top dot keys). Width is capped by the hinge pocket ribs of the key in the next row (row pitch 19.05):
  22 x 14 put the DOT2/DOT5 caps into the DOT1/DOT4 ribs (interference check 2.57 vs 1.39 mm3); 13.5 was
  clean, so 13 keeps the design's 0.30 mm cap-to-shell clearance on all eight keys. Wider than 13 needs the
  hinge moved or the rows spread on a bottom-board respin.
- Centre DOT2/DOT5 pockets now sit ~1.6 mm apart across the middle of the back plate; the ribs merge there.
- Checks: 56/56 key STLs + both shells PASS printability (no supports); all watertight; interference identical
  to v5c (crush ribs + preload only, 0 with every component). Thin samples (single edge grazes at the shell
  corners, the "B" counters inside the inlay, the 0.8 torsion bar) are the same as v5c. Label strokes 0.54 mm
  min = cosmetic inlay, as before.
- PCBWay upload list unchanged: 2 shell STEPs + 18 key 3MFs = 20 rows.

---

# chord_braille case v5c — USB-C edge is the top, grooves fitted to the back keys, back keys recessed 3.5

## v5c changes (18 Nov 2026)
- **Orientation: the USB-C edge is the TOP of the device.** Every legend (flush label inlay + braille) is turned
  180° about its cap centre so it reads upright with the USB-C edge at the top, on both faces
  (`LEGEND_UP = "usb"`; `"far"` restores v5b). The layout map is drawn the same way.
- **Finger grooves fitted to the back keys.** `GROOVE_Y` is now computed from `BOT_KEYS`: where each back key's
  long axis meets the outer side wall at the back face = (80.13, 58.77, 37.25, 15.97) (was 79.1 / 58.3 / 37.7 / 16.9).
  The 30° sweep now runs toward the USB-C edge (`groove_lean = -1`): the top-face end of each groove sits
  24 mm closer to the top than its back-face end. `groove_lean = +1` = v5b sweep, `0` = straight grooves.
- **Back keys recessed 3.5 mm** (`bot_recess`; top keys stay at `recess = 1.0`). Back cap height 8.8 → 6.3,
  cap top 7.8 above the bottom PCB, 0.5 mm into the plate. A 16 mm-wide fingertip (≈8 mm section radius)
  bottoms on the 45° well mouth about 4.1 mm down, so it reaches the cap by ~0.6 mm + pad compression;
  a finger lying flat across the back doesn't.
- Checks: shells watertight, min wall 1.20 (top) / 0.84 (bottom) — both better than v5b (0.74 / 0.75);
  printability PASS (no supports); interference identical to v5b (keys only at crush ribs + preload,
  0 with UNO Q, USB-C, display, encoder, speaker, switches). Key minimum 0.80 = the torsion bar, by design.
- PCBWay upload list unchanged: 2 shell STEPs + 18 key 3MFs = 20 rows. Spacers still excluded (1.05 mm walls).

---

# braille-q case v4 — tall top keys, swept-back finger grooves, back-boss fix

## v4 changes (29 Oct)
- **Second top key set, proud:** `keytall_top_*.stl` (10 parts). Dot/BS/EN caps stand 2.0 mm above the face,
  the two thumb SPACE caps 3.0 mm. Same anchors, legends and braille; swap them for the recessed `key_top_*`
  set without touching the shell. (`TALL_PROUD`, `TALL_PROUD_THUMB` in case.py.)
- **Finger grooves swept back 30°** (`groove_tilt`, `groove_lean`): each groove stays at its finger's crossing
  point on the back edge (y = 79.1 / 58.3 / 37.7 / 16.9) and moves 0.577 mm away from the user per mm toward
  the top face — 24 mm over the 41.8 mm side, about one finger pitch. The face flares stay straight 45°
  countersinks (a tilted flare would overhang 55° in print).
- **Detached-looking tubs on the back shell — fixed.** Cause: v2 thinned the back plate to 4.0 mm but kept a
  4.5 mm counterbore, so the Ø6.4 counterbore cut through the plate and each Ø7 screw boss hung on a 0.3 mm
  ring (thinner than a nozzle, so the slicer drops it). Now: back-shell bosses Ø9.6, counterbore depth set from
  the screw (`cbore_depth()`: M3×30, 4 mm into the insert → 5.5 mm), 1.6 mm wall all round. Nothing on the
  bottom board within 9 mm of any boss.
- Checks: all 33 STLs PASS (no supports); shells one solid each; key/shell overlap only crush ribs + preload;
  no interference with UNO Q, USB-C, display, encoder, speaker, switches; flare → nearest key well 1.35 mm.

---

# (v3 notes) v2 + flared finger grooves

v3 change (28 Oct): each finger groove now flares where it meets the top face and the back face — over the
last 3 mm the groove deepens and widens at 45° (`groove_flare = 3.0`), so it opens into the face like a
countersink instead of a sharp notch. Clearances checked (`check_flare.py`): ≥1.35 mm of plate left to the
nearest key well (SW4/SW8, top), ≥2.5 mm of wall left over the PCB cavity, ≥2.3 mm to the screw bosses.
Checker PASS on both shells; no interference with the UNO Q, USB-C, display, encoder or speaker.

---

# (v2 notes) recessed keys, finger grooves, corner labels + braille

Everything from v1 (two shells, 18 torsion-bar keys, spacers, heat-set inserts, screws) still applies;
this file lists what changed. All 23 STLs pass the printability checker; keys/shells/UNO Q/USB-C/display/
encoder/speaker interference = 0 (keys overlap the shells only by the crush ribs + preload).

## Changes from v1
| | v1 | v2 |
|---|---|---|
| Keys | top caps 2.1 proud, back caps 0.8 recessed | **all caps 1.0 below the face**, 1 mm 45° well mouths on both faces |
| Top plate | 3.6 thick (face 7.9 above PCB) | **6.0** (face 10.3); caps 7.8 tall |
| Back plate | 2.5 (back face 9.8 below bottom PCB) | **4.0** (11.3); caps 8.8 tall |
| Walls | 2.5 | **4.0** |
| Sides | plain | **finger grooves** (from the 8 Oct B test print): 1.5 deep, 13 land, 45° flanks, both sides, full height, at y = 79.1 / 58.3 / 37.7 / 16.9 (index → pinky) |
| Back edges | 2.5 chamfer | **4 mm 45° hand relief** along left and right back edges |
| Encoder | Ø7.4 hole | **recessed knob well** (45° cone, Ø17 at the face) — knob ≤ Ø16 |
| Display window | 2 mm chamfer | 3 mm chamfer (deeper plate) |
| Legends | big centred letter | **label top-left, UEB braille bottom-right** (see below) |
| Size | 115.4 × 107.4 × 40.0 | **118.4 × 110.4 × 41.8 mm** |

Fixes found while rebuilding (also wrong in v1):
- The UNO Q's square USB-C-edge corner sticks ~1.5 mm outside the primary's R5 corner: both shells now
  pocket the walls for the UNO Q outline + 0.3 over its height band.
- The USB-C plug body reached 0.7 mm below the old split line into the back shell: split moved to 15.5 below
  the primary (was 13.5).

## Key legends
- Printed label (0.6 raised) in the **top-left** corner, braille in the **bottom-right** corner, as seen from
  outside with the user edge at the bottom (back keys: flip the device left-to-right).
- Braille = ADA signage size at the upper end, domed dots: base Ø1.6, height 0.7, dot spacing 2.5, cell 6.2.
  `BRAILLE_SIZE = "jumbo"` in case.py switches to Ø1.9 / 0.8 / 3.1 / 7.6 for new readers (top caps only fit
  it as-is; back caps would need to grow).
- Content (UEB): 1–6 → number sign + a–f (⠼⠁ … ⠼⠋); BS → ⠃⠎; EN → ⠑⠝; SP → ⠎⠏. Mapping is the `UEB`
  table in case.py — change it there if you'd rather show dot positions or other words.
- Everything stays below the face: top dot tops 0.3 below, back 0.3 below.
- Print the keys at **0.12 mm layers** if you can: the domes come out rounder (0.7 mm = 6 layers vs 3–4).
- Colour swap at the cap top (Z = cap height) makes labels and dots contrast.

## Still to measure before printing the shells
`h_j1`, `h_hdr`, `disp_top`, EC11 body height and shaft length (knob well depth), and hold the bare stack to
check where the fingers land — the device is now 41.8 mm thick; the grooves give back ~1.5 mm of reach.
