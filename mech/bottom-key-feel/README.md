# Bottom-key feel models A and B (2026-10-07)

**Result 2026-10-08: B wins** (T-Rex, both prints held). Both holds worked well.

Print both, hold both, pick by feel. **This is a development step to record in
the write-up**: two candidate finger layouts, printed and compared on real hands.

| variant | dot keys (bottom) | pinky keys |
|---|---|---|
| **A** | one straight column per hand, all three at 38 mm in from the side face | same in A and B |
| **B** | per-finger insets that follow the wrap: index 34.1, middle 40.6, ring 37.4 mm; fanned −5.3° / −1.6° / +1.7° | same in A and B |

Pinkies (backspace / enter) are identical in both, at 25.7 mm in, +6.6°, so
the comparison changes one variable.

## Body and print

- 104 × 84 × 24 mm stand-in for the device, 3 mm × 45° edge chamfers. W is 104,
  not narrower, because B's middle fingers reach within ~1.5 mm of the centre
  line — that is itself a finding (see below).
- Cap tops recessed **1.0 mm** below the bottom face; caps 16 × 12 mm (long axis
  along the finger), 1.0 mm well clearance per side, 1 mm × 45° well mouth.
- Caps are fixed dummies: they test **where** fingers land, not switch feel.
- Print **bottom face up**, device top on the bed (STLs are already oriented).
  No supports. Checker: both PASS, bed contact 7 644 mm², no open edges.
- Labels on the bottom face read correctly when held: variant letter by the
  user edge, **L / R are the hands** — they appear swapped because you are
  looking at the bottom.

## Assumptions to test (all parameters at the top of `feel_models.py`)

- Grip: hands at the ends, palms on the side faces, fingers under, index toward
  the far edge and pinky toward the user.
- Thickness 24 mm (wrap length). Stack height is not known yet.
- Finger-length ratios (0.90 / 1.00 / 0.95 / 0.77 of middle) and curl factor 0.85
  are assumptions; only middle-finger length is in ANSUR II (DR-002).

## What to note while testing (feeds DR-007)

1. Which variant each tester prefers, and their hand size (small / medium / large).
2. Does the 1.0 mm recess find the finger without catching it? Try 0.5 and 1.5.
3. Pinky reach to the user-edge keys.
4. **Centre conflict:** B's middle fingers land at the centre line, where the LED
   window and the UNO Q's bottom-board footprint also want to be (handoff check
   "LED window vs recessed keys"). A leaves a ~16 mm centre strip free.
5. Whether 24 mm is comfortable to wrap; the real stack decides the final value.

`python3 feel_models.py` rebuilds everything into `out/`.
