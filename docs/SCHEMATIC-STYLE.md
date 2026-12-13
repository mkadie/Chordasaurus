# Schematic style — what `gen_eagle.py` draws and why

Reference: Adafruit's Fruit Jam schematic (two sheets, 2026-10-18 export), with
T-Rex's AssistiveBaseFruit JamCompatible and SipNPuff schematics read against it.
Conventions below are what those drawings have in common plus T-Rex's own rules
(2026-10-18): real resistor and capacitor symbols, one sheet per module named
after the module, passives aligned with the pins of the biggest part.

## What the reference does

- **One anchor per block.** The highest-pin-count part (RP2350, CH334F,
  TLV320DAC3100, connectors) sits in the middle of its block; everything else is
  drawn in line with the pin it serves. Nothing floats.
- **Passives in line with pins.** A series part (R23 1K on XOUT, R28 on TXD)
  sits on the pin's row. A pull-up is vertical from the row to a supply arrow
  (R21, R5, R17, R6 10K to 3.3V); a pull-down or filter capacitor is vertical
  from the row to a GND symbol. Where the row continues past the part there is a
  junction dot.
- **Supply symbols, not supply labels.** 3.3V / 5.0V / 1.2V arrows and GND bars
  are used everywhere; the rail nets never carry text labels. VDD pins go up to
  an arrow, GND pins down to bars.
- **Decoupling as a row.** Every capacitor between a rail and GND is drawn in a
  row of vertical capacitors — arrow on top, GND below, value beside — near the
  part it decouples, not hanging off its pin.
- **Buttons as cells.** Switch horizontal to GND, signal label on the left, the
  pull-up and debounce cap at the node (BTN0–BTN3, RESET). Repeated identically.
- **Labels only where a net leaves the block** (short wire, name on it). Nets
  that are complete inside a block (XIN/XOUT, the motor pair) have no label.
- **Parts spanning two pins** (crystal across XIN/XOUT, a motor or speaker
  across OUT+/OUT−) stand vertical beside the box, straight wires to both pins.
- Blocks are separated by dashed lines with a title; the sheet has a frame and a
  title block. Values are short (`10K`, `0.1uF`); notes are not in values.

The SipNPuff sheet shows the failure mode the rules prevent: parts placed where
there was room, long wires, labels on everything, no decoupling row.

## How the generator applies it (`SheetDraw` in `hw/fusion/gen_eagle.py`)

1. **Sheets** — one per module: Connector and power, Keys, Encoder, Display and
   backlight, Haptics, Audio (bottom board: Connector and power, Keys). The
   sheet `<description>` is the module name, so the sheet list reads
   "Haptics", not "Sheet 5/6". Each sheet gets a frame and a title.
2. **Symbols** — US resistor (zigzag), capacitor (plates), tactile switch,
   motor (circle M), speaker; ICs and connectors are boxes with the pin names
   inside and the pin numbers outside. Box pin order is *functional*, with empty
   rows left where a part spans two pins: INP · · · INM on the PAM8302A so R35
   stands between them, OUTP · · · OUTM on the DRV2605L for the motor, VOP · · ·
   VOM for the speaker, G and D/S on the FET. Rails at the top of a side, GND at
   the bottom, so their symbols point up and down without crossing anything.
3. **Anchor and branches** — the highest-pin-count part is placed first; for
   each of its pins a branch is drawn in line with the pin: `[label on the
   stub] [part spanning to another pin] [pull-up ↑ / pull-down ↓] [series part →
   its far net's branch…]`. A pin on a rail gets a short wire and a supply
   symbol — vertical if it is the outermost pin on its side, otherwise pointing
   outward so it stays within its row.
4. **No collisions** — every row's stub + label corridor and the box itself are
   reserved before any vertical part is placed; a pull-up or pull-down that would
   cross another row's corridor steps outward in 7.62 mm steps (the stair of
   R31 / R15 / R16 on the DRV2605L's EN / SCL / SDA).
5. **Cells** — a sheet with no anchor (Keys) draws one cell per net: label,
   pull-up ↑, capacitor ↓, switch → GND; five per row.
6. **Decoupling row** — capacitors between a rail and GND are lifted out of the
   branches and drawn as a row above the anchor.
7. **Labels** — only when a connection exists outside the drawn island (another
   sheet, another anchor on this sheet). Supply nets never get labels.
8. **Net islands** — each branch is one `<segment>` with its pinrefs, wires,
   junctions and label; same-named nets join across islands and sheets.

Preview without Fusion: `python3 hw/fusion/render_sch.py hw/fusion/out/primary.sch`
writes one PNG per sheet to `hw/fusion/out/preview/`.

## Still manual in Fusion

Block titles and dashed separators between blocks on the same sheet (each block
is its own sheet here, so they are not needed yet); the title block; moving a
label off a crowded stub. The generator's output is a starting point that
re-generates from the pin map — edit `gen_eagle.py`, not the XML.

## Pin assignment (T-Rex, 2026-10-19)

When choosing GPIO / connector pin assignments, follow the physical layout of
what the pins connect to: walk along the connector and along the parts
together so the nets do not cross — the key nearest the connector's first pin
gets that pin, the next key the next pin, and so on; same for a display
header or an encoder. Decide this when the board layout is frozen, because
it is visible to firmware (`hw/pinmap.csv`) and changes the schematic.
