# The candidate design in Fusion: the contest set only, with the new key labels

**What it is:** one Fusion design holding only what goes into the contest unit, the cabled-LCD build with the PCBWay
plastics. **Why:** `chord_braille_variants.f3d` holds every printed variant on top of each other, and its keys
still have the 24 Nov labels. The judges should open a design that shows the device as built.
**Who does it:** T-Rex, in Fusion (about 15 minutes). Then the screenshot and the animation can be made from it.

## What the file holds

`mech/case/fusion/chord_braille_candidate.step`, made by `mech/case/fusion_candidate.py` from `case.py`. Every part is
in its assembled position (z 0 = top of the primary board), so nothing needs moving after import.

| Component | Parts |
|---|---|
| `0_case` | `tub`, `top_w_tray` (top panel with the LCD tray), `bezel_insert`, `SupportFrameWLocators` (your frame) |
| `1_keys_pcbway` | the 18 PCBWay keys: label recessed 0.8, braille raised (set 1), **with the new labels** |
| `9_boards_reference` | both PCBs, the UNO Q, the LCD, the encoder, the speaker and the switches as plain blocks |

**The new labels:** every cap says what the key does, from the firmware key map set in user testing on 10 Dec.
Seen from above, USB edge up: thumbs SL (left) and SR (right); left column 1, 2, 3, BS; right column 4, 5, 6, EN.
Each back key carries the label of the top key over it. Why they changed, and every key's old and new label:
`docs/KEY-LABELS.md`.

Each key's name in the browser ends with its label, for example `key_top_SW10_SPACE_R_SL`.

**Left out on purpose:**
- the rev3 panel (B), both through-hole panels (C, D) and the through-hole bezel ring;
- key sets 2–5 (plain, flat for laser with and without braille, two-colour);
- the CadQuery `spacer_frame`, `spacer_4` and `spacer_11`, because your `SupportFrameWLocators` sits in the same
  place between the boards.

The case parts match the PCBWay upload files exactly (same volumes); only the key labels changed.

## Steps in Fusion

1. **Open the file as a new design:** File > Open > Open from my computer >
   `mech/case/fusion/chord_braille_candidate.step`. Fusion converts it and opens it with the three components.
   (Or upload it to the AU 2027 project in the Data Panel and open it from there.)
2. **Save it** in the AU 2027 project as `chord_braille_candidate`.
3. **Check it** (2 minutes):
   - 18 keys in `1_keys_pcbway`, 10 on the panel and 8 in the tub;
   - from above with the USB edge up: SL left, SR right; 1, 2, 3, BS down the left; 4, 5, 6, EN down the right;
   - turn the model over: each back key reads the same as the top key over it.
4. **Appearance (optional, for the pictures):** keys black PLA, panel and tub the PCBWay colour, the bezel orange
   (as in the thumbnail). The boards reference can stay green, or be hidden.
5. **Export the Fusion file for the repository:** File > Export > Type: Fusion Archive (.f3d) >
   `chord_braille_candidate.f3d`. Put it in `mech/case/fusion/` (or send it to me and I'll commit it).
6. **Keep the variants design.** `chord_braille_variants.f3d` stays as the record of every variant; only the
   candidate goes in the entry.

## Then, for the entry

- **Screenshot:** the candidate design with the browser (component tree) and the timeline showing. Save it as
  `docs/photos/fusion-window.png`; the slot is in §7 of `docs/HACKSTER.md`.
- **Animation:** from assembled to exploded, `docs/FUSION-ANIMATION.md`. It now starts from this design, so
  there is nothing to hide first.
- **Attach** `chord_braille_candidate.f3d` to the Hackster entry (the checklist item "Fusion `.f3d` attached").

## Reprinting keys with the new labels

`mech/case/release/keys_pcbway_new_labels/` has the 18 keys as single STEP files in print orientation, ready for a
PCBWay upload (one row per file, same material and finish as the first order). Every cap's label differs from the
24 Nov files, so a new set is all 18. For a unit already built, compare its caps with the picture in
`docs/KEY-LABELS.md`.
