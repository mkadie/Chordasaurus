# Image sticking on a popular 1.14" IPS SPI module (ST7789T3): measurements, mechanism, mitigation — DRAFT OUTLINE

*Draft 0, 2026-11-25. Numbers from data.md / RESULTS.md. Sections marked (pending) wait for the virgin-panel
qualification and the overnight protocol comparison.*

## Abstract (draft)
A widely sold 135×240 IPS module on a 12-pin FPC (Hansheng HS20HS072RX, Sitronix ST7789T3) loses up to two thirds
of its displayed contrast within five to ten minutes of showing a static picture and prints that picture onto a
subsequent black fill. We show with a webcam-metered bench across three driver boards, two controller families and
four panels that the effect is independent of the host, bus timing, initialisation registers (VCOM, inversion mode,
frame rate, VDV) and backlight supply; that it varies enormously between panels of the same part (0.5 % to 71 %
contrast loss in ten minutes), tracking purchase lot; and that it is fully reversible: ten minutes with the panel in
DISPOFF/SLPIN restore full contrast after a five-minute stress, while ten minutes with only the backlight off restore
nothing. The behaviour matches residual-DC image sticking (ion drift under a pixel/common offset). For an embedded
device the practical mitigation is a duty cycle: blank the panel (display off, not backlight off) after short idle
periods and redraw on wake. (pending: results on never-energised panels; which active "wash" recovers fastest.)

## 1. The device and why the panel matters
- chord_braille: a hand-held braille chord keyboard / AAC talker on the Arduino UNO Q; the TFT is the sighted
  helper's status screen. Hundreds of units intended → a panel that degrades in minutes is disqualifying.
- The module: HS20HS072RX, ST7789T3, IOVCC/VCI 1.65–3.3 V, backlight 4 white LEDs in parallel, 80 mA @ 3.0 V.

## 2. Setup
- Three rigs (table in data.md). Bit-banged SPI from an STM32U585 (firmware 0.3.6), CS/DC/SCL timing per the
  ST7789T3 datasheet; init leaves the factory NVM (VCOM, VRH, VDV, gamma) in place; alternative "generic" init
  with explicit PORCTRL/GCTRL/VCOMS/… for the register sweeps.
- Instrument: a 4K USB webcam over the bench, fixed crop per panel, metrics: inner-region std (contrast), title-band
  std on a fill (ghost), fill brightness. Repeatability: the ST7735 control held 81.2 → 80.8 over 3 min.
- Protocols: fade (W pattern n min, then black), ghost check (UI → grey → black → UI), stress/rest cycle,
  recovery protocols A–F, qualification sequence for a fresh panel.

## 3. Results
3.1 The failing unit: 35–43 % loss in 3 min under every register variation (VCOM, column vs dot inversion, 39 Hz,
    VDV ±0.4 V, backlight off); black fill comes up bright with the reverse image. Timing fixes (CS/DC settle,
    clock) changed nothing. (fig1)
3.2 Control: ST7735 module, same bus, 0.5 %, no ghost. (fig2) — different glass and controller, so it clears the
    bench, not the ST7789 drive.
3.3 Same plate, two panels: used panel 0.5 %/10 min with a dark black; newer-lot panel 71 %/10 min, the whole UI
    printed bright. (fig3, fig4) → host, bus, firmware, plate held constant; the glass is the variable.
3.4 Reversibility: 10 h rest → clean by eye; the measured cycle: 5 min stress −64 %, 10 min DISPOFF rest → flat
    grey (band 1.1), fresh contrast 44.7 vs 45.0. (fig5)
3.5 Backlight off alone does not recover (protocol A). (pending) B–F, rest curve.
3.6 (pending) Never-energised panels: qualification results, lot numbers.

## 4. Mechanism
Residual DC / ion drift image sticking: literature summary (RC mismatch between pixel and storage paths, gate
feed-through, ion trapping at the alignment layers; saturates in minutes; relaxes with the field removed; mitigated
in-panel by inversion schemes and LC purity). Why the controller registers cannot fix it on a bad panel; why the
effect tracks lot (LC material / alignment layer / VHR), not the driver.

## 5. What a product can do
- Sleep policy: idle → DISPOFF + SLPIN (+ backlight off) within 1–2 min; redraw on wake; wake at every link.
  (implemented: chord_braille PR #13.)
- Active wash (pending D): complement image for as long as the picture was shown.
- Screening: the 20-min qualification sequence rejects a bad panel before assembly.
- What does NOT help: VCOM trim, inversion mode, frame rate, VDV, bus timing, backlight supply.

## 6. Limitations / open
Sample size (4 ribbon panels so far); one camera metric; no temperature control; lot codes to be recorded from the
FPC labels; the orange panel's days-long non-recovery (it was never truly blanked before the sleep timer existed).

## 7. Reproducibility
Firmware, service, scripts and raw logs in the repository (branches st7789-init / display-sleep; scripts in
scratchpad/cam to be moved under tools/tft/bench/).
