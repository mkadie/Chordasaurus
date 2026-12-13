# Braille input — full implementation (2026-10-08)

**Priority (T-Rex):** a complete Perkins braille implementation first. It is a
well-defined problem, it demonstrates the hardware without new design
decisions, and it is the foundation for a device that meets a student's
communication needs **through high school**.

## Pipeline

```
keys ──► STM32: chord resolution (aac/braille/chord.py is the reference)
           │ one chord per all-keys-released, never on a timer
           ▼ bridge
Linux: BrailleEditor (aac/braille/engine.py)
           │ cells → liblouis back-translation of the whole line
           ├─► speak (Piper)   ├─► show (TFT via STM32)   └─► haptic (DRV2605L)
```

- **Keys:** dots 1–6 on index/middle/ring; space on either thumb; backspace
  (dot 7, left pinky) and enter (dot 8, right pinky), the notetaker convention.
  Top and bottom key sets map to the same ids.
- **Chords:** everything down between the first press and the final release
  is one chord, so rollover is free. Tested.
- **Translation:** liblouis 3.29 (Debian/Ubuntu `liblouis-bin`, `python3-louis`,
  `liblouis-data`). UEB Grade 2 default (`en-ueb-g2.ctb`), Grade 1 on toggle
  (`en-ueb-g1.ctb`). The line is stored as cells and back-translated **whole**
  at each word boundary, so capital passages, numeric mode and end-of-word
  contractions come out right. Round trips tested: "The cat sat.",
  "The knowledge of 12 people", "HELLO THERE friend", "I'll be there at 3:30."
- **Echo:** word (default), cell, or off.
- **Space + letter commands:** L read line, W read word, R repeat, C clear,
  G grade 1/2, E echo mode, S save the line to Phrases, H help. Configurable.
- **Rejects** (dots with a pinky in literary mode, unknown commands) give a
  haptic "reject", never a guess.
- **Other languages:** one liblouis table plus one Piper voice per language —
  the multilingual path, under claim discipline.

## Through high school — what that adds

| need | how | status |
|---|---|---|
| Literary English, contracted and uncontracted | UEB G2 / G1 | **built, tested** |
| Numbers, capitals, punctuation | UEB via liblouis | **built, tested** |
| Saving and reusing what was typed | Space+S → Phrases list; compose buffer | built |
| Computer braille (8-dot) for code, URLs, email | dots 7/8 as dots in a computer-braille mode | to do |
| **Mathematics** (algebra through precalculus, often calculus) | **for now: the Math building-block list** (`aac/library/math.lib`, 180 entries, written symbols + correct speech). Braille math input (UEB technical / Nemeth) later | Math list **built** |
| Spelling practice, training | training mode stages (handoff) | designed |

**Math is the real gap.** Typing math in braille and getting *correct speech*
needs braille → structure (MathML), not just characters. liblouis ships UEB
math rules and Nemeth definitions, but back-translating math to spoken
structure is far less mature than literary text. MathCAT (MathML → speech and
braille) is the reference for the other direction. Plan: v1 handles arithmetic
and simple expressions as linear text, the Equations list holds the user's
formulas, and full Nemeth/UEB-technical input is stated as future work.
Do not claim math support beyond what is demonstrated.

## Tests

`tests/test_braille.py` (skips if liblouis is not installed), 23 cases with the
rest of the suite. On the UNO Q: `apt install liblouis-bin python3-louis
liblouis-data`, then `./hil run python3 -m pytest tests`.
