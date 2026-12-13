# chord_braille_variants.step: every pre-childproof printed variant, 26 Nov 2026

**For the contest entry use `chord_braille_candidate.step` instead** (12 Dec 2026): only the cabled-LCD contest set, the PCBWay keys with the new labels (`docs/KEY-LABELS.md`), and the boards as blocks. Steps: `docs/FUSION-CANDIDATE.md`. This variants design stays as the record of every variant; its keys still carry the 24 Nov labels.

All parts are in the assembled position (z 0 = primary PCB top), each variant its own component, so a Fusion
configuration only has to switch visibility. Opened as-is, everything shows at once, overlapping.

| Component | What it is |
|---|---|
| `0_common` | `tub`, `SupportFrameWLocators` (every variant) |
| `panel_A_contest_cabled_LCD` | `top_w_tray` + `bezel_insert`, contest board (the PCBWay order) |
| `panel_B_rev3_cabled_LCD` | the same for the rev3 board (LCD 1.3 higher, over the ribbon adapter) |
| `panel_C_contest_through_hole` | top panel for the screen module through the face + `bezel_ring` |
| `panel_D_contest_through_hole_offset` | the same with the module header 2.54 further in |
| `keys_1_recess_braille` | 18 keys, label recessed 0.8, braille (the PCBWay order) |
| `keys_2_recess_plain` | label recessed, no braille |
| `keys_3_flat_braille` | flat label area for laser engraving, braille |
| `keys_4_flat_plain` | flat label area, no braille |
| `keys_5_two_colour` | black body + white label inlay (print at home) |
| `9_board_keepout_reference` | both PCBs, UNO Q and parts as keep-out boxes, at the fitted stack (UNO Q 7.0 below the primary: inferred) |

## Make it a configured design
1. File > Open > Open from my computer > `chord_braille_variants.step`.
2. Configure (Design toolbar) > add one row per configuration, for example:
   Contest PCBWay = A + keys 1 · Contest laser = A + keys 3 · Home two-colour = A + keys 5 ·
   Through-hole = C + keys 1 · rev3 test = B + keys 1.
3. In configuration mode click each `panel_*` and `keys_*` component > Visibility, then set it per row.
   `0_common` and `9_board_keepout_reference` stay visible (or configure the keep-out off for renders).

Volumes of the A panel, tub and keys match the 24 Nov PCBWay STEP files exactly. Not yet opened in Fusion.
`fusion_variants.py` rebuilds the file from case.py.
