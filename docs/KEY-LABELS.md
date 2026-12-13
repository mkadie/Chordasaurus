# Key labels: what each cap says, and why it changed

**Rule (12 Dec 2026):** every key cap is labelled with what the firmware does with that key. The firmware key map was
set by user testing on 10 Dec 2026, so the labels come from how people actually hold and use the device. The cap
labels live in `mech/case/case.py`; `tests/test_case_legends.py` fails if a cap label and the firmware disagree.

**Seen from above, USB edge up, knob at the bottom:**

```
        SL        SR            thumbs, at the USB edge
     1                 4
     2     screen      5
     3                 6
     BS                EN       little fingers, at the knob end
```

![The top keys in the model, seen from above with the USB edge up](photos/key-labels-from-above.png)

Each back key carries the label of the top key over it: same side, same place in the order from the USB edge (the
back rows sit about 13 mm nearer the USB edge than the top rows). Held in the grip
(screen facing you, thumbs on top, fingers round the back), the index fingers land on 1 and 4, and the little
fingers on BS and EN, front and back alike.

## Why the labels changed

1. **First labels (22–24 Nov, the PCBWay set):** taken from the board's net names. Those names date from an earlier
   layout, before it was flipped to match the USB connector, so they don't say where a key is or what it does.
2. **Thumbs became SL and SR (6 Dec), from using the apps:** the thumbs were both "SP" (space), but the apps give
   each thumb its own job (in Talk, Chords and the menus), so each needs its own name.
3. **Back keys labelled as seen from above (6 Dec), from user experience:** a sighted user looks at the top keys and
   presses the back key underneath the same place. The back labels were changed to follow that, with the working
   unit as the reference (`docs/photos/working-unit-2026-12-02.jpg`).
4. **User testing found both sides swapped (10 Dec):** in the first-run tutorial on the clear-case unit, held in
   the grip:
   - asked for dot 1, the **right** index finger answered, so the back keys were on the wrong sides
     (firmware 0.3.8 fixed it);
   - asked for the left thumb, the right thumb's key arrived, and a capture by position read the keys labelled
     4, 5, 6, EN as 1, 2, 3, BS, so the top keys were mirrored too (firmware 0.3.9 fixed it);
   - after both fixes, every finger answered right first time.
5. **The case model caught up (12 Dec):** the firmware fixes had not reached the cap labels in the case model, so the
   6 Dec model labels were the mirror image of what the keys do. Now every cap label is set from the firmware map,
   and a test keeps them in step. The working unit's caps already read this way.

## Every key: old and new labels

"Where" is seen from above with the USB edge up. Back keys are named by the top key they sit under.

| Key | Where | 24 Nov (PCBWay set) | 6 Dec model | Now |
|---|---|---|---|---|
| SW10 | top, left thumb | SP | SR | **SL** |
| SW9 | top, right thumb | SP | SL | **SR** |
| SW5 | top, left, row 1 | 4 | 4 | **1** |
| SW6 | top, left, row 2 | 5 | 5 | **2** |
| SW7 | top, left, row 3 | 6 | 6 | **3** |
| SW8 | top, left, knob end | EN | EN | **BS** |
| SW1 | top, right, row 1 | 1 | 1 | **4** |
| SW2 | top, right, row 2 | 2 | 2 | **5** |
| SW3 | top, right, row 3 | 3 | 3 | **6** |
| SW4 | top, right, knob end | BS | BS | **EN** |
| SW18 | back, under 1 | EN | 4 | **1** |
| SW16 | back, under 2 | 6 | 5 | **2** |
| SW15 | back, under 3 | 5 | 6 | **3** |
| SW14 | back, under BS | 4 | EN | **BS** |
| SW17 | back, under 4 | BS | 1 | **4** |
| SW13 | back, under 5 | 3 | 2 | **5** |
| SW12 | back, under 6 | 2 | 3 | **6** |
| SW11 | back, under EN | 1 | BS | **EN** |

The SW numbers and the net names on the boards stay as they are until the next board revision.

**Printing:** the 18 keys with these labels are in `mech/case/release/keys_pcbway_new_labels/`, one STEP per key,
and in place in `mech/case/fusion/chord_braille_candidate.step`. Every cap's label differs from the 24 Nov files, so
a new set is all 18. For a unit already built, compare its caps with the picture above.
