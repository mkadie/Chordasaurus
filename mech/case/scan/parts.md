# Case parts: measured dimensions

The three pieces on the turntable, measured 2026-11-18 from one 36-stop scan (`runs/views_070`, AC310 4K and C920, laser on). Their 3-D surface came from photogrammetry, 2.9 million points.

The parts were identified with the owner, who laid a screw pointing at the motor and a blue screwdriver pointing at the LCD ribbon-cable connector. The 10 shiny round parts are buttons, not LEDs.

Files in this folder:

- `measurements.jpg`: true top view of all three pieces with the dimensions drawn on.
- `case_parts.step`: the three pieces as solids, every part named.
- `parts.json`: the raw measurements, in board coordinates.

All values are in mm.

## How to read the numbers

- **Each piece has its own frame.** The origin is the piece's **bottom-left corner as seen from above**, in the orientation of `measurements.jpg`. X runs to the right along the bottom edge, Y runs up along the left edge, and Z runs up from the piece's underside.
- **Heights above the PCB top** are what a lid needs. In `measurements.jpg`, "top" means height above the bench instead.
- **The STEP file uses the same frames.** Each piece is placed square to the axes where it lay. The main PCB was turned 1.5° on the turntable, which the model leaves out.

## Accuracy

| What | Accuracy |
|---|---|
| Outlines, holes, part positions | **±0.3 mm**. Each was measured on a true-scale top view at that surface's own height, from 36 views. The main PCB's opposite sides agree within 0.2 and 0.4 mm. |
| Heights | **±0.5 mm, reading about 3.5 % low.** The 25.00 mm steel block on the board read 24.2 mm by photogrammetry and 24.1 mm by the view-agreement method below. The design value adds 4 %. Small shiny parts are worse. The button surround read 0.83 mm against **1.2 mm by calipers**, and the centre button's camera fit read Ø 3.3 against **Ø 2.0 by calipers**. Caliper values replace camera values wherever they exist. |
| Not seen from above | **Not measured:** board thicknesses (1.6 mm assumed), anything under the boards, side profiles (parts are modelled straight up). |

Caliper-check the critical numbers before cutting: the PCB outline, the hole positions, the screen size and thickness, and the encoder's shaft height.

---

## 1. Main PCB: speaker, motor, rotary encoder, LCD connector, 10 buttons

**Board.** **105.1 × 112.7 mm**, green FR4, corner radius about **7 mm** (fitted 6.8–7.5). Thickness 1.6 assumed.

**Underside.** The board rests on its through-hole leads: its underside was **0.8–2.2 mm** above the bench. Allow at least 3 mm under the board.

**Layout.** It is laid out symmetrically about the line **y = 56.5**: the encoder, LCD connector and speaker sit on it, and the buttons form two mirror arcs.

### Mounting holes

| Hole | x | y | Dia | Note |
|---|---|---|---|---|
| H1 | 7.1 | 37.0 | 3.3 | left edge, below the encoder (M3 clearance) |
| H2 | 7.2 | 76.0 | 3.4 | left edge, above the encoder (M3 clearance) |
| H3 | 98.3 | 106.2 | 3.0 | top-right corner, within 0.6 mm of the corner radius centre (tight M3 or M2.5) |
| H4 | 37.6 | 9.8 | 2.2 | near the bottom edge (M2) |
| H5 | 89.4 | 4.5 | 2.0 | near the bottom edge, right (M2) |

The three bright dots near the corners are fiducial marks, not holes.

### Parts on the board

Heights are above the PCB top. The design height is the measured value plus 4 %, rounded up.

| Part | What it is | Centre x, y | Footprint | Height measured | Design height | Case needs |
|---|---|---|---|---|---|---|
| Rotary encoder | Vertical encoder, EC11-size square body, 3 pins plus 2 mounting legs | 10.7, 56.5 | body 12.5 × 12.5 | body about 4.5 (±1) | 5.0 | body keep-out 13.5 × 13.5 |
| Encoder shaft and cap | Black cap on the shaft, on a metal bushing | **10.8, 56.0** | cap **Ø 8.6** (bushing about Ø 7) | top **18.0** | **18.8** | lid hole at (10.8, 56.0), Ø 9.5+ for the cap or sized to your knob |
| Speaker | Round speaker, 13-hole grille | **91.5, 56.7** | **Ø 23.7** | **7.7** | **8.1** | sound holes over Ø 20 at the speaker centre; lid clearance |
| Motor | Small metal-can vibration motor (confirmed: the screw) | 74.4, 63.7 | 7.0 × 3.9, long side along Y | 4.0 | 4.2 | clearance only |
| LCD ribbon-cable connector | FPC connector for the screen's ribbon (confirmed: the screwdriver) | **51.6, 56.6** | **9.7 × 3.6**, long side along Y | 2.5 | 2.7 | **the ribbon goes in from the encoder side (−X) on this board.** The next version turns the connector so it goes in from the speaker side (+X). Keep both sides clear for the ribbon and its bend. On the encoder side there are about 33 mm to the encoder body, with the unpopulated 13-pad row at x ≈ 23 and the 2 × 3 pads just left of the connector in between. On the speaker side there are about 26 mm to the speaker's edge, and the motor (x 72.4–76.4, y 60–67) sits close to the ribbon's upper edge. Leave room above to open the latch. |
| Buttons (10) | Low metal-dome push buttons: a round surround with a centre button, on a small frame with 4 legs | see below | surround **Ø 5.3** (5.1–5.3); centre button **Ø 2.0** (calipers); about 6 × 7 with legs | **surround 1.2, centre button 1.5** (calipers) | 1.5 | the Ø 2.0 centre button is pressed from above. Use a post or flexure in the lid over each centre, about Ø 1.5–1.8 so it lands on the button only, ending just clear of 1.5 mm. Or use a hole if the button should show. |
| Header pads | 1 × 13 row of pads beside the encoder, unpopulated; also a 2 × 3 pad group left of the LCD connector | about x 23, y 41–73 | | | | room for a connector if one is fitted |

**Button centres.** All ten are the same part: surround Ø 5.3 at 1.2 mm, centre button Ø 2.0 at 1.5 mm above the PCB top. The heights and the centre diameter are calipers; the surround diameter is the median of the ten fits. The centre button is on the surround's centre.

| Button | x | y |
|---|---|---|
| B1 | 14.6 | 16.4 |
| B3 | 33.4 | 21.6 |
| B4 | 52.5 | 23.6 |
| B2 | 71.5 | 20.6 |
| B5 | 92.5 | 31.6 |
| B10 | 14.6 | 96.4 |
| B8 | 33.7 | 91.6 |
| B7 | 52.6 | 89.7 |
| B9 | 71.6 | 92.3 |
| B6 | 92.7 | 81.3 |

The lower arc (B1, B3, B4, B2, B5) and upper arc (B10, B8, B7, B9, B6) mirror each other about y = 56.5. The x positions are 14.6, 33.5, 52.5, 71.5 (19 mm apart), then 92.5 (21 mm further).

**Tallest point.** The encoder cap, about **18.8 mm above the PCB top**, so about 20.4 mm above the PCB underside. Everything else stays below 8.1 mm.

## 2. Screen with its ribbon cable

**Panel.** Bare TFT LCD panel, **33.9 × 51.6 mm**, lying glass up, about **2.5 mm** thick (2.2–2.8 measured). Its white backlight frame is the outline.

**Dark glass.** **33.7 × 49.0 mm**, from y 1.9 to 50.9. The glass ledge where the ribbon is bonded is the strip at the top. The lit pixel area is smaller than the dark glass by an unmeasured border. Size the window from the panel's datasheet, or measure it with the screen on.

**Ribbon cable (FPC).** It leaves the top short edge **21.9 mm wide**, from x **7.1 to 29.0** (not centred: 7.1 mm from the left edge, 4.9 mm from the right). As it lay, folded and creased, it reached **19.1 mm** beyond the panel, and its end stood up to **4.7 mm**. It plugs into the **LCD ribbon-cable connector on the main PCB**, at (51.6, 56.6) on that board. On this board it goes in from the encoder side (−X); in the next version it goes in from the speaker side (+X). The connector is 9.7 long, so the ribbon's end must be narrower than where it leaves the panel (21.9). Its unfolded length was not measured: check that it reaches where you put the screen.

**Blue tab.** The blue tab at the left edge is a protective-film pull tab, not part of the screen.

## 3. Dual ribbon-cable connector PCB

**Board.** Small tan PCB, **16.6 × 20.3 mm**, board top **1.7 mm** above the bench, so about 1.6–1.7 thick.

**Connectors.** Two FPC connectors, each **10.9 × 4.5 mm**, standing **2.0 mm** above the board. Their long side runs along X, at a **5.8 mm** pitch.

| Connector | Centre x, y | Corners |
|---|---|---|
| J1 (lower) | 8.4, 5.3 | x 2.9–13.9, y 3.1–7.5 |
| J2 (upper) | 8.4, 11.1 | x 2.9–13.9, y 8.8–13.4 |

**Overall height.** About 3.7 mm. The cable entry side was not visible from above. Allow ribbon bend room on both long sides of each connector until it is known.

---

## Still open

- **The LCD connector's latch.** How much room its latch needs to open was not visible from above. The ribbon enters from the encoder side (−X) on this board, and from the speaker side (+X) in the next version, per the owner.
- **The buttons' press travel** is not known; size the lid posts' clearance once it is.

## How it was measured (to repeat it)

1. Capture: `bin/qc_views capture --motor --views 36 --no-canon`.
2. Photogrammetry: `tools/mvs.py runs/views_070 --cameras camera camera2 --zmax 70 --block block2575`.
3. Height map and top views: `tools/measure_objects.py` (`heights`, and `ortho` at each surface's height). The main PCB used its fitted tilted plane, 0.55°: it stands on its leads.
4. Shiny buttons: **calipers** for the heights (surround 1.2, centre 1.5) and the centre diameter (2.0). The camera's view-agreement method (`measure_objects.consistency_height`) had read the surround at 0.83: 0.37 low on a 1.2 mm shiny part. That method was checked on the bench (−0.17 against 0) and the 25.00 block (24.06). Its top-view fit of the centre read Ø 3.3, so on the shiny dome it took another edge. The surround diameter and the button positions come from the top views.
5. Fits: `tools/case_parts.py` (edges seeded from the close-ups, then refined).
6. Drawing: `tools/case_drawing.py`.
7. STEP: `tools/case_step.py` with `.venv-cad`.
