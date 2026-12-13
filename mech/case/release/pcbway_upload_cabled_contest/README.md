# PCBWay upload: the contest case

Upload this folder to PCBWay's 3D printing service. One set makes one unit.

| File | Part | Qty |
|---|---|---|
| `top_w_tray.step` | top panel with the screen tray | 1 |
| `tub.step` | tub (back and walls) | 1 |
| `bezel_insert.step` | screen bezel insert (friction fit) | 1 |
| `SupportFrameWLocators.step` | support frame with board locators, between the primary and the bottom board | 1 |
| `key_top_SW*.step`, `key_bot_SW*.step` | the 18 key caps: label recessed, braille raised, single colour; each file name ends with its label | 18 |

The keys carry the labels from user testing (firmware key map, 10 Dec 2026; why: `docs/KEY-LABELS.md`). They
replaced the 6 Dec two-colour key 3MFs, whose labels were mirrored (T-Rex, 13 Dec 2026). The support frame replaces
the earlier spacer frame and two tube spacers (T-Rex, 12 Dec 2026). Its source is
`mech/case/fusion/SupportFrameWLocators.step`. Assembly: `mech/case/ASSEMBLY.md`.
