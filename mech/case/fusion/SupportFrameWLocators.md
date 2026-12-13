# SupportFrameWLocators.step

The support frame with board locators, designed by T-Rex in Fusion. It sits in `0_common` of
`chord_braille_variants.f3d`, so every case variant uses it.

| | |
|---|---|
| Exported | Fusion 360, 2 Dec 2026 (original export name `sparcer_braille-q-primary-stiff.step`) |
| Body | one solid, `SupportFrameWLocators`, 119 faces |
| Overall size | about 33.9 × 101.5 × 109.8 mm (bounding box of the solid) |
| Same as | the `SupportFrameWLocators` body inside `chord_braille_variants.step` (same face count and size) |

The board stack in the Fusion design (UNO Q 7.0 mm below the primary PCB) was inferred from this frame; see
`README_Fusion.md`. It is a different part from the CadQuery `archive/spacers-superseded-2026-12-12/spacer_frame.step`
(63 faces, about 20.7 × 80.4 × 101.8 mm).

`fusion_variants.py` reads the frame from a hard-coded upload path (`FRAME = ...`); point it at this file to rebuild
the variants from the repository.
