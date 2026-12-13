# Thumb lists and the compose buffer (2026-10-08)

**Supersedes** the "My people / My words / Device" proposal in
`aac/library/LIBRARY.md`. Decided by T-Rex: the thumbs open **user-building
tools** — configurable lists the user edits on the fly — so the user can build
anything, while the library stays a fixed, optimised base.

## Left thumb first, then a dot key: open a list

| key | list | order |
|---|---|---|
| 1 | **Phrases** — saved compositions land here | alphabetical |
| 4 | **Words** — high-school vocabulary tree (`aac/library/hs-words`) + the user's own words | category tree (library method), or alphabetical view |
| 2 | **Autocomplete** — standard (dictionary frequency) or integrated (the user's own usage weighs in) | ranked; top 6 on keys |
| 5 | **Letters** | alphabetical |
| 3 | **Numbers** | numeric |
| 6 | **Math** — numbers, symbols, algebra, trig, statistics, calculus (`aac/library/math.lib`) | category tree (library method); My formulas alphabetical |
| 7 | open — proposal: **People** (names of friends, family, teachers) | alphabetical |
| 8 | open — proposal: **History** (recently said, for repeat) | most recent first |

Right thumb first: unassigned — proposal: device controls (repeat, louder,
quieter, stop speaking, switch hold/tap, settings).

## Selecting from a list that changes

Lists grow and change, so learned key paths cannot be promised. Instead the
list is **alphabetical with jump blocks** (`aac/compose/blocks.py`):

- Dot keys 1–6 jump to up to six blocks of near-equal size, cut at a first
  letter where possible and labelled like a dictionary thumb index
  ("A–B", "C–G", "H–K"…). Pick a block; it splits again.
- Six items or fewer: each item sits on its own key.
- **Encoder** scrolls item by item at any level; encoder press selects.
- Left pinky (7) backs up a level; right pinky (8) is enter.
- Depth: 6 items in 1 press, 36 in 2, 216 in 3, 1 296 in 4.

This is a browse mode (keys released between steps), not the held sequence of
the library — the list moves, so a motor pattern would not be stable anyway.

## The compose buffer (`aac/compose/compose.py`)

Everything the user selects — braille words, library phrases, list items —
appends to one buffer. Backspace removes the last part.

- **One part, Enter:** said.
- **Two or more parts, Enter:** **Say / Save / Both** (keys 1 / 4 / 2). Save
  stores to Phrases, alphabetically, ready for next time.
- Consecutive letters or digits join without spaces, so spelling from the
  Letters list makes words.

Tests: `tests/test_compose.py`.
