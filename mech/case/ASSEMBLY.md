# chord_braille — assembly instructions (cabled-LCD contest build)

Pictures: `assembly/assembly_1..4_*.png` (also in `ASSEMBLY.pdf`). In every picture the **USB-C edge is at the top**.
Each key is labelled with its **SW number** (large) and its function and legend. The SW number is in the file name:
`key_top_SW1_DOT1.3mf` goes in the hole marked **SW1**.

## 1. Parts

| Part | Qty | File |
|---|---|---|
| Top panel with LCD tray | 1 | `top_w_tray` |
| Tub (back + walls) | 1 | `tub` |
| LCD bezel insert | 1 | `bezel_insert` |
| Support frame with board locators | 1 | `SupportFrameWLocators` (`mech/case/fusion/`); replaces `spacer_frame`, `spacer_4` and `spacer_11` (T-Rex, 12 Dec 2026) |
| Top keys, SW1–SW10 | 10 | `key_top_SW*` (orange in the pictures) |
| Back keys, SW11–SW18 | 8 | `key_bot_SW*` (blue in the pictures) |

Key sets: the two-colour inlay set (`7_keys`) or one of four single-colour sets (`keysets/`):
1 recessed label with braille, 2 recessed label only, 3 flat for laser with braille, 4 flat for laser only. The SW
numbering and the fit are the same in every set.

Hardware: **4 × M3 × 35** socket-head cap screws (head ≤ 6.0 mm). They self-tap into the panel, so no heat-set inserts.
Electronics: the primary board, the UNO Q, the bottom board with its J4 shield headers, and the LCD with its tail.

The top keys (22 × 14.4 and 20 × 15 for the spaces) are larger than the back keys (22 × 13). Every label appears twice, once on
top and once on the back (the back key under the top key with the same label). Go by the SW number. The labels
changed after user testing (12 Dec 2026): `docs/KEY-LABELS.md`.

## 2. Top keys into the panel (figures 1 and 2)
1. Lay `top_w_tray` face-down. Figure 2 shows the inside, as you see it now.
2. For each key: put the cap through the hole marked with its SW number, hinge bar toward the U pockets. A key only
   fits one way round. Press both anchors down into their U pockets until they bottom out; the crush ribs hold them.
3. Each cap should move freely and spring back. Turn the panel over and compare it with figure 1: the legends read
   upright with the USB-C edge at the top.

## 3. Back keys into the tub (figures 3 and 4)
1. Look into the tub (figure 4) and fit SW11–SW18 the same way.
2. Check from the outside against figure 3 (device turned over left-to-right, USB-C still at the top).
   The DOT2/DOT5 caps sit 5.75 mm and the DOT3/DOT6 caps 3.0 mm off their switch centres, outward. That is
   intentional: it clears the J4 header tails.

## 4. Board stack
1. UNO Q onto the primary's J1 connectors (JMISC / JMEDIA).
2. **SupportFrameWLocators** between the primary and the bottom board, round the UNO Q; its locators seat both
   boards (`mech/case/fusion/SupportFrameWLocators.md`). It replaces the earlier `spacer_frame`, `spacer_4` and
   `spacer_11` (T-Rex, 12 Dec 2026).
3. Bottom board onto the UNO Q's shield headers (J4), switches facing out.

## 5. Into the tub
Lower the stack into the tub, bottom board first, with the UNO Q's USB-C in the slot at the top edge.

## 6. Panel and LCD
1. Put `top_w_tray` on. Its filler tab closes the USB-C slot, and its lip drops into the tub's groove.
2. Drive the **4 × M3 × 35** in from the back through the counterbores. The first insertion cuts the thread. Stop
   when the head seats; overtightening strips plastic threads.
3. Connect the LCD through the opening. On the rev4 board, DISP3's mouth faces the **speaker** (grille) end:
   hold the LCD face-down over the speaker end, slide its tail into DISP3 (contacts down) and close the latch.
   *This order is from the model and has not been tried on a rev4 board yet.*
4. Fold the LCD over toward the encoder so it lies face-up, and push it onto the 45° seats. The tail end and the
   wider border face the speaker; the tail folds under at that end. The LCD centres itself.
5. Press `bezel_insert` into the opening (friction fit, 8 crush ribs). To remove it, lever it out at the pry slot at
   the speaker end.

## 7. Check
- All 18 keys click and return. The encoder turns and clicks.
- Nothing rattles. If a key sticks, its anchors are not fully seated in the pockets.

## Variants
- **Through-hole 1.8" screen:** use `panel_top_through_hole` (or `_through_hole_offset` for the offset PCB) and its
  `bezel_ring` in place of `top_w_tray` + `bezel_insert`. Everything else is identical.
- **rev3 board (home print):** `top_w_tray_rev3_test` + `bezel_insert_REV3TEST`. On rev3, DISP3's mouth faces the
  encoder, so the LCD's tail goes into the dual-ribbon adapter taped to the LCD back, and the adapter's ribbon goes
  to DISP3. The LCD rides 1.3 higher to make room.
