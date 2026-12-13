# chord_braille case (CadQuery)

`case.py` generates every printed part from the board data. Read `ASSEMBLY.pdf` to build one and `CHANGELOG.md` for
the history (v1 → v12) and the reason behind each dimension.

| Path | What |
|---|---|
| `release/pcbway_upload_cabled_contest/` | The PCBWay upload for the rev4 board: `top_w_tray`, `tub`, `bezel_insert`, `SupportFrameWLocators` + 18 key STEPs with the labels from user testing (22 rows; the old two-colour key 3MFs are archived) |
| `release/pcbway_upload_cabled_contest/` | the PCBWay order: panel, tub, bezel, the 18 keys and `SupportFrameWLocators.step` |
| `archive/spacers-superseded-2026-12-12/` | `spacer_frame`, `spacer_4`, `spacer_11`: replaced by the support frame (T-Rex, 12 Dec 2026); not published |
| `ASSEMBLY.md` / `ASSEMBLY.pdf`, `assembly/` | Assembly instructions and the key-placement pictures (SW numbers) |
| `drawings/` | Sections and plans used to check the design |
| `fusion/` | `chord_braille_variants.f3d`: every printed variant as its own component, for a Fusion configured design (see `README_Fusion.md`; `fusion_variants.py` rebuilds it) |
| `scan/` | T-Rex's 18 Nov turntable scan of the assembled rev3 stack and its registration |

Regenerate (CadQuery 2, Python 3): set `CHORD_BUILD=contest|rev3` and
`CHORD_WINDOW=standard|through_hole|through_hole_offset`, then:

| Script | Output |
|---|---|
| `export_keys_2color.py` | shells, spacers, two-colour keys, assembly STEP |
| `export_keysets.py` | the four single-colour key sets + laser artwork |
| `build_assembly.py` | `case_assembly.step` with the board keep-out models |
| `assembly_views.py` + `make_assembly_doc.py` | the assembly pictures and PDF |
| `check.py`, `tail_check.py`, `thickness_check.py` | interference, LCD-tail reach, wall thickness |

STL sets, the through-hole-screen variants, the rev3 test parts and the single-colour key sets are generated
outputs and are not tracked here.

Print rules (all parts): no supports, flat bed face, 45° overhangs, 0.15 mm total joint clearance, M3 self-tapping
holes, plan corners ≥ 2 mm radius, 1 mm chamfers on bed and top edges.

## Credit: the self-tapping screw holes

The M3 self-tapping screw holes follow Thomas Sanladerer's work at Made with Layers:
<https://www.youtube.com/@MadeWithLayers> (the self-tapping holes: <https://youtu.be/HgEEtk85rAY>). His thread
cutter (`M3ThreadCutter.step`) is his design and is not included in the public repository. Without it, `case.py`
cuts a plain 2.6 mm pilot hole with a short lead-in instead; with his file in this folder it cuts his cavity.
