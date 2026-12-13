# Getting generated files into Fusion 360

What `hw/fusion/gen_eagle.py` writes, how to open it, and the rules Fusion
enforces on EAGLE XML that a DTD check does not. Written after the first
batch of generated files was rejected (2026-10-18); every rule below was
confirmed by opening files on T-Rex's PC.

## Files and where they go

| File | Fusion workspace | Open with |
|---|---|---|
| `primary.sch`, `bottom.sch` | Electronics (schematic) | File › Open › **Open from my computer…** |
| `primary.brd`, `bottom.brd` | Electronics (board) | same |
| `outlines.dxf` | Design (sketch) | File › New › Part Design, then Insert › **Insert DXF**, pick a plane, *Select from my computer…* |
| `netlist.csv` | — | spreadsheet; the connectivity in one table, for checking the schematic |

Fusion keeps a .sch and a .brd consistent only if they came from the same
generator run — open the pair together and never edit the XML of one by hand.

## Import rules (the ones that bite)

A file can pass the EAGLE DTD and still fail in Fusion. Fusion reports the
first problem in a notification at the bottom-right of the Electronics
window (`line N, column M: …`); the modal dialog only says "has errors and
cannot be opened". Read the notification, not the dialog.

1. **One `<connect>` per symbol pin.** A pin on several pads is
   `<connect gate="G$1" pin="A" pad="1 2" route="any"/>`. Two rows for the
   same pin — the form the DTD allows — gives
   `redefinition of name 'pin' in tag <connect>`. This was the actual cause
   of the 2026-10-18 failure (4-pad tactile switches with two pins).
2. **`<eagle version="9.7.0">`** — the version Fusion itself writes. 9.6.2
   has not been proven to fail, but matching Fusion removes a variable.
3. **Full layer table.** Use the 179-layer `<layers>` block from a Fusion
   export (`hw/fusion/fusion_defaults.xml`), not a hand-written subset.
4. **Design rules.** A `.brd` carries Fusion's `<designrules>` block with
   its `<param>` list (also in `fusion_defaults.xml`). An empty
   `<designrules name="default"/>` is DTD-valid; it is not what Fusion
   writes. `<description>` elements go before `<param>` elements (Fusion
   itself breaks that order, the DTD does not).
5. **No `rot="R0"`** on pins or elements — omit the attribute at zero.
6. Every `<connect>` must name a pin that exists in the gate's symbol and a
   pad that exists in the device's package; every `<pinref>` a pin on that
   part; every `<contactref>` a pad on that element.
7. DXF: Fusion's Insert DXF wants a real file — `HEADER` with `$ACADVER`
   (`AC1009` is enough) and `$INSUNITS` (4 = mm), a `TABLES/LAYER` table,
   `ENTITIES`, `EOF`. An ENTITIES-only fragment does not open.

8. **Schematic and board must agree** or Fusion reports "not consistent"
   and disables forward/back annotation: same parts (name, package via
   deviceset/device, value), same nets with the same pads, and the **same
   `<classes>` block in both files** (a `width="0"` class in the .sch
   against `0.2` in the .brd is a difference). Generate both from one run.
9. Several `<sheet>` elements per schematic are fine (one per module);
   nets with the same name on different sheets are one net. The sheet
   `<description>` is its name. A `<frame>` in `<plain>` is accepted.
10. **A `.sch` needs the schematic layer table, a `.brd` the board one.** Both
    come from Fusion exports (`fusion_defaults.xml`: `<layers_sch>` and
    `<layers>`). A schematic written with the board table — every layer
    `visible="yes" active="yes"` — opens, but Fusion draws **no part names or
    values** on it (verified 2026-10-18 by bisection: same file, only the layer
    table swapped). Nothing else — placeholders vs smashed attributes, frame,
    fonts — made a difference.
11. Write instances `smashed="yes"` with explicit `<attribute name="NAME">` /
    `VALUE` positions anyway: it is what Fusion writes, and it lets vertical
    parts carry their text beside them (`rot="R90" align="center"`).

12. **Airwires are not computed on import.** A board whose signals carry only
    `<contactref>`s opens with no unrouted connections drawn — the ratsnest
    looks empty although every net is there. Each signal must hold explicit
    airwires: `<wire x1 y1 x2 y2 width="0" layer="19" extent="1-1"/>`
    (`extent="1-16"` when a through-hole pad is involved), one per
    connection — the generator writes a minimum spanning tree per signal
    (pads − 1 wires). Verified 2026-10-18: same board, airwires added, Fusion
    draws them all.
13. **Net classes.** `<classes>` must list every class used, with its
    `<clearance>` rows against every lower-numbered class, and each `<net>`
    / `<signal>` carries `class="N"`. The table must be byte-identical in both
    files and every net in the same class on both sides, or the pair is "not
    consistent". Class 1 `power` (0.4064 mm width, 0.5 mm drill) takes all
    rails and grounds (`POWER_NET` in the generator: GND, AGND, PGND, VBUS,
    VIN, VCC, VDD, VSS, `±nVm`, `±n.nV`, `nV_xxx`). Fusion shows the result
    under Preferences › Net Class.

14. **Using one of T-Rex's Fusion libraries.** Export it from the library
    editor (File › Export › *EAGLE 9.X Compatible Library Files (.lbr)*) into
    `hw/fusion/lib/`, and embed its `<library>` body verbatim as
    `<library name="UNO-Q">` next to the generated one; parts reference it
    with `library="UNO-Q" deviceset="UNO_Q_CARRIER" device="HOLES"`. Fusion's
    own multi-pad connects carry no `route` attribute (default `all`), so the
    route="any" rule (1) applies only to the generated library. A multi-gate
    device gets **one `<instance>` per gate** (gate names from the library,
    `gate="X"`), pinrefs carry the gate, and pin names are the library's
    functional names. A part on the bottom side is `rot="MR<deg>"`: Fusion **rotates
    first, then mirrors about the y axis** — MR90 maps (x, y) → (+y, +x),
    MR270 → (−y, −x), MR180 → (x, −y) (verified 2026-10-19: an MR270 element
    at (0.5, 0) landed at x −53…0, y −69…0; mirror-then-rotate only agrees at
    180°). Its SMD airwires use `extent="16-16"`. A library device's **technology
    attributes (MPN, MANUFACTURER) must be copied onto the board element** as
    `<attribute name="MPN" value="…" layer="27" display="off"/>`, or ERC says
    "Attribute MPN of part J1 not found in board" and the pair is inconsistent.

`tests/test_fusion_gen.py::test_fusion_import_rules` checks 1–6 on every
generated file; `test_dxf_has_header_and_layers` checks 7;
`test_sch_and_brd_are_consistent` checks 8 and 13; `test_one_sheet_per_module`
checks 9; `test_board_has_airwires` checks 12.

## Linking the pair in Fusion (done 2026-10-18, result: consistent)

Opening a `.sch` and a `.brd` from disk gives two separate documents; the
Switch button says "Unavailable when there is no linked schematic." Fusion's
own consistency check runs only inside an Electronics Design:

1. Open the `.sch`, File › Save → name it, Location = project folder
   (`Assistive › Chord_braile`). Same for the `.brd`.
2. File › New › **Electronics Design** › Create New; File › Save it to the
   same folder (`braille-q primary`).
3. In its browser, **right-click the design root** › *Reference a Schematic
   document* → pick the saved schematic; again › *Reference a PCB document*
   → pick the saved board. (Do not click the CREATE icons — they make new
   empty documents.)
4. Fusion first shows "Board and schematic are not consistent! No
   forward-/backannotation" — that is the state *before* the check. Click
   the banner's **Run ERC**. Result for the generated pair: "Board and
   schematic are consistent — Errors (0), Warnings (0)"; the board's status
   line reads "ERC: No errors/warnings". Save the Electronics Design.

If ERC lists differences, they are part-by-part; fix the generator, re-open
the files from disk (they replace the saved documents) and re-run ERC.

## Verifying against a Fusion export

The ground truth for "what Fusion accepts" is a file Fusion wrote. Export
any design (File › Export › EAGLE…, or save a copy) and diff its skeleton
against the generated file: `<eagle version>`, `<settings>`, `<grid>`,
`<layers>`, `<designrules>`, how `<pin>`, `<connect>` and `<element>`
attributes are written. `fusion_defaults.xml` was lifted from
`TestDaughterBoardBaseAssistiveBaseFruit JamCompatible.brd` (Fusion, Jan
2026). Refresh it from a newer export if Fusion changes its format.

## Opening files by remote control (what worked)

Fusion on Windows, 2026-10 build, screenshot frame 1456×819:

- File menu is the icon at (365, 28) — not the hub chooser at the top-left.
- File › Open is at (385, 68) in that menu from the Electronics workspace,
  but at (387, 82) from the Design workspace (an extra "Add To Assembly"
  item) — screenshot the open menu before clicking. The Open dialog's
  *Open from my computer…* button is at (502, 569).
- Computer-use access to the apps expires after 30 min idle; Fusion must
  be re-granted (launcher `fusionlauncher.exe` and worker `fusion360.exe`).
  If Fusion is closed, `open_application` may only open the Start menu —
  click the pinned "Autodesk Fusion" tile (File Explorer click-only grant)
  and allow ~2 min for "Initializing".
- The Claude desktop window can pop in front mid-sequence; a typed path can
  land in the wrong window. Screenshot, click the dialog's file-name field,
  then `End`, `Return`.
- In the Windows file dialog, click the *File name* field at (617, 725),
  `ctrl+a`, type the full path, `Return`. Wait ~10 s; a 100 KB schematic
  takes a few seconds to load.
- If the file-name field comes up empty after typing, the dialog was still
  opening when the text arrived — click the field and type again.
- Insert DXF (Design workspace): Insert menu (1215, 95) › Insert DXF
  (1205, 158); click a plane in the canvas; folder icon (1058, 277) opens
  the chooser; *Select from my computer…* (542, 568); OK (1090, 535).
- Launching Fusion while it is already running spawns a "Multiple
  instances are not supported" dialog — Cancel is at (855, 472). To
  re-focus Fusion, click an empty part of its canvas instead.
- A failed open leaves an empty, unsaved tab behind; close it without
  saving.

## After import

The generated library is placeholders except 0603 / MSOP-8 / MSOP-10 /
SOT-23. Replace the socket, switch, encoder, display, motor and speaker
footprints with verified ones (right-click part › Replace) before routing,
and align the UNO Q outline and holes to the UNO Q STEP in the Design
workspace.
