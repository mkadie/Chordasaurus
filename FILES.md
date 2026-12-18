# Where the files are

A map of the repository, grouped the way the AU 2027 contest asks for them: Fusion design, enclosure, schematics,
BOM, code, documentation, video and photos. Rows marked *PR 11* are on the `rev4-board-case-v12` branch until that pull request
merges.

## Videos and photos

| What | Where |
|---|---|
| Videos | [Chordasaurus playlist on YouTube](https://www.youtube.com/playlist?list=PLUwFmgm2PZjk) |
| Photos | [Google Photos album](https://photos.app.goo.gl/5TufGKTJtt29DNqZ9) |

## Fusion design and enclosure

| What | Where |
|---|---|
| **Contest design in Fusion** (.f3d, T-Rex 12 Dec) | `mech/case/fusion/chord_braille_candidate.f3d` |
| **Contest candidate** (STEP for Fusion): the cabled-LCD case, PCBWay keys labelled by what each key does, boards as blocks | `mech/case/fusion/chord_braille_candidate.step`; Fusion steps in `docs/FUSION-CANDIDATE.md` |
| Keys with the new labels, one STEP per key (PCBWay upload) | `mech/case/release/keys_pcbway_new_labels/` |
| Key labels: what each cap says and why it changed (user testing) | `docs/KEY-LABELS.md` |
| Fusion design (.f3d), every case variant as a component | `mech/case/fusion/chord_braille_variants.f3d` |
| How to use the Fusion design | `mech/case/fusion/README_Fusion.md` |
| The same design as STEP, for any CAD tool | `mech/case/fusion/chord_braille_variants.step` (*PR 11*) |
| Support frame with board locators (STEP) | `mech/case/fusion/SupportFrameWLocators.step`, notes in `SupportFrameWLocators.md` |
| Render of the design | `mech/case/fusion/chord_braille_variants_render.png` (*PR 11*) |
| PCBWay enclosure upload: shell, tray, bezel, support frame and 18 key STEPs | `mech/case/release/pcbway_upload_cabled_contest/` |
| Support frame with board locators | `mech/case/release/pcbway_upload_cabled_contest/SupportFrameWLocators.step` (source `mech/case/fusion/`); the old spacers it replaced are archived in the development repository |
| Assembly instructions and pictures | `mech/case/ASSEMBLY.md`, `mech/case/ASSEMBLY.pdf`, `mech/case/assembly/` |
| Case generator (CadQuery) and checks | `mech/case/case.py`, `check.py`, `fusion_variants.py`, `fusion_candidate.py`; overview in `mech/case/README.md` |
| Bottom key feel models | `mech/bottom-key-feel/` |

## Electronics: schematics, boards, BOM

| What | Where |
|---|---|
| rev4 primary board: schematic, board, Fusion electronics design | `hw/rev4-wip/chord_braille-primary-rev4-wip.sch`, `.brd`, `.f3z`; notes in `hw/rev4-wip/README.md` |
| rev3 boards as built (primary and bottom): schematic and board | `hw/as-built/rev3/fusion/`; notes in `hw/as-built/rev3/README.md` |
| rev3 fabrication pack: Gerbers, BOM, pick-and-place | `hw/as-built/rev3/jlc/` |
| Fusion part libraries | `hw/fusion/lib/` (`UNO-Q.lbr`, `HS20HS072RX.lbr`, `HS180S10B.lbr`) |
| Bill of materials, one unit as built | `hw/BOM-chord_braille-v2.xlsx` / `.csv`, built by `hw/make_bom_v2.py` |
| Design-stage BOM (the reasons for each choice) | `hw/BOM-chord_braille-v1.xlsx`, built by `hw/make_bom.py` |
| Schematics as PDF | `hw/schematics/` (drawn by `hw/fusion/render_sch.py`) |
| Pin map | `hw/pinmap.csv`, `docs/PINMAP.md` |

## Code

| What | Where |
|---|---|
| UNO Q microcontroller firmware (keys, encoder, screen, haptics) | `firmware/chord-braille/` |
| UNO Q Linux app | `aac/app/`, `app/chord-braille/` |
| Braille, compose and phrase library | `aac/braille/`, `aac/compose/`, `aac/library/` |
| Speaker DSP | `aac/dsp/` |
| Set up a new unit | `Software_Bringup.md` (and `.pdf`), `setup/unoq/` |
| Tests (run with no hardware attached) | `tests/` |
| Board test tools | `hil`, `bin/`, `unoq-boot-lab/` |
| Speaker measurements | `tools/speakerfr/` |

## Documentation and license

| What | Where |
|---|---|
| Project overview | `README.md` |
| Contest brief and judging | `CONTEST.md` |
| Decisions and measurements | `DECISIONS.md`, `RESULTS.md` |
| Write-up drafts (technical article, video script) | `docs/article/` |
| Claims for the write-up, each with its evidence | `docs/WRITEUP-NOTES.md` |
| Braille, compose and encodings | `docs/BRAILLE.md`, `docs/COMPOSE.md`, `docs/ENCODINGS.md` |
| How a phrase is said, not only what is said (idea, not built) | `docs/EXPRESSION.md` |
| Importing into Fusion | `docs/FUSION-IMPORT.md` |
| License and third-party licenses | `LICENSE.md`, `NOTICE.md` |
