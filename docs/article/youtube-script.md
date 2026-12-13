# YouTube: "This popular tiny IPS screen erases itself in 5 minutes — and here's why" — DRAFT OUTLINE

*Target 8–12 min. Every claim maps to a RESULTS entry; every visual is a real bench frame (figures/) or a live shot.*

## Cold open (0:00–0:40)
Live shot: the UI on the ribbon panel, crisp. Jump cut: five minutes later, two thirds of it gone. Fill the screen
black — the picture is still there, in white. "We did not break this screen. We only showed it a picture."

## The device (0:40–1:30)
chord_braille in the hand; what the screen is for; why hundreds of units need it to just work.

## The chase (1:30–5:00) — montage with the log timestamps on screen
1. "It's the driver." Datasheet timing fixed (CS/DC settle), init rebuilt, VCOM/inversion/frame-rate/VDV sweeps.
   Result: 35–43 % every time. (fig1)
2. "It's the board." Modified plate (backlight on 3.3 V), new UNO Q. The used panel holds (0.5 %). (fig3)
3. "So it's fixed?" Next panel, same plate: 71 % in ten minutes, the whole UI printed on black. (fig4)
4. "The panel bought a year later is the one that fails."

## The reveal (5:00–7:30)
Residual DC image sticking explained in 60 s with a whiteboard: pixel voltage vs common, ions drifting, charge
trapped at the alignment layer; why rest clears it and why no register can. Then the measured cycle, by eye and
by camera together: 5 min on → 64 % gone; 10 min truly off → back to 100 %. (fig5) "Backlight off doesn't count."

## The fix (7:30–9:30)
Sleep timer: display OFF after idle, redraw on wake. Live demo on the device: use it, leave it, come back — clean.
(pending) the complement "wash" if it wins overnight. The 20-minute qualification test any maker can run with a
webcam before soldering a panel in.

## What we don't know yet (9:30–10:30)
Virgin panels (pending), lot codes, temperature. Invite viewers with the same module to run the test.

## Shot list
- Bench wide: three units, webcam rig.
- Macro: FPC connector, the 12-pin tail, the module label.
- Screen recordings: the log scrolling, the metric numbers appearing per photo.
- The strips fig1–fig5 as full-frame inserts.
