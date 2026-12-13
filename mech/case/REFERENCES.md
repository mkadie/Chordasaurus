# References and credits — braille-q mechanical design

Keep this with the write-up. Items marked (derived) are our own derivations in this project; the sources are what
they were built on. Nothing in the key or case design was copied from a published model.

## Key mechanism (torsion-bar flexure cap)
- The hinge-type survey that started the discussion: Tangled 3D Filament, "Hinge Designs" (YouTube) — the pin,
  flat-strip and serpentine hinges in the thumbnail are the alternatives we ruled out. (T-Rex to add the video URL.)
- Larry L. Howell, *Compliant Mechanisms*, Wiley, 2001; and Howell, Magleby, Olsen (eds.), *Handbook of
  Compliant Mechanisms*, Wiley, 2013 — standard references for flexure and torsion hinges. The stiffness and
  strain formulas used (cantilever bending, thin-rectangle torsion, parallel flexures) are textbook beam theory.
  (derived) The roll-vs-bend argument (roll/bend stiffness ratio ∝ L²) and the move to a two-anchor torsion bar
  were worked out here from those formulas.
- Living-hinge design guidance for FDM (layer orientation, thickness, radius): Protolabs, "3D printing living
  hinges" (protolabs.com/resources/insight/3d-printing-living-hinges); MatterHackers, "Living hinge: design
  guidelines and material selection"; Hubs, "How to design living hinges for 3D printing".
- Crush ribs for printed press fits and the 45°/no-support rules follow the house FDM design rules
  (fdm-print-design skill) and common FDM practice (e.g. Prusa Knowledge Base on overhangs and bridging).

## Switch, connectors, boards
- C&K (Littelfuse) PTS526 series datasheet — 5.2 × 5.2 mm, 0.25 ± 0.1 mm travel, 160/250/320 gf;
  summary page: mouser.com/new/ck-switches/ck-switches-pts526-tactile-switches
- Samtec FTSH series datasheet (.050" header strips): lead styles, platings, -P pick-and-place pad option.
- Arduino UNO Q datasheet ABX00162-ABX00173 (docs.arduino.cc), §12 Mechanical Information: outline 68.58 × 53.34,
  hole pattern, USB-C at 38.5 mm from the lower edge.
- Arduino UNO Breakout Carrier (ASX00085) and UNO Media Carrier (ASX00083) datasheets — JMISC/JMEDIA pinout and
  connector gender; Arduino forum thread "JMISC and JMEDIA high speed headers" (AndreaRichetta, 13 Oct 2025):
  male FTSH-130-01-L-DV-P-FR, female FLE-130-01-G-DV-K-FR.
- XFCN PZ254V-11 male header series (LCSC) — the standard Arduino-shield header length (6.1 mating / 2.5 / 3.0).

## Braille and hands
- Braille Authority of North America, "Size and Spacing of Braille Characters" (brailleauthority.org/node/63):
  Specification 800 nominal dot base diameter 1.44 mm, dot height 0.48 mm, dot spacing 2.34 mm, cell spacing
  6.2 mm, line spacing 10.0 mm. The coupon's dots were 1.5 / 0.5 / 2.5; use the spec values on the real caps.
- ANSUR II anthropometric survey (2012) — P50 middle-finger length and hand breadth used in the bottom-key feel
  models (DR-002). Finger-length ratios and the curl factor were our assumptions, tested by printing.

## Manufacturing and contest
- PCBWay: PCB capabilities (silkscreen minimums), SMT assembly ordering guide and BOM/centroid requirements;
  blog "How to Place a PCB Assembly Order at PCBWay"; voucher terms listing eligible services (PCB, stencil,
  assembly, components, 3D printing, CNC, sheet metal).
- Hackster.io, "Build the Autodesk University 2027 Product" — rules tab (submission requirements, incl.
  "Your project must include a PCBWay enclosure"; judging rubric).

## Tools
- CadQuery 2.8 (OpenCascade) for all mechanical parts; gerbonara + shapely for Gerber validation; openpyxl / xlrd
  for the BOM files; EAGLE/Fusion 9.7 XML for the board files.

## Added for case v2 (28 Oct)
- Braille dot size on the key caps: 2010 ADA Standards for Accessible Design, Table 703.3.1 (signage braille):
  dot base 1.5-1.6 mm, dot height 0.6-0.9 mm, dot spacing 2.3-2.5 mm, cell spacing 6.1-7.6 mm. We use
  1.6 / 0.7 / 2.5 / 6.2 (domed dots). https://www.corada.com/documents/2010ADAStandards/703-3-1
- Braille content: Unified English Braille (UEB, ICEB/BANA) - number sign (dots 3456) before digits a-f.
- Side finger grooves + 45 deg back relief: carried over from our own B-variant grip test print (8 Oct 2026).
