# Spell it, and placing new words (2026-12-03)

The user asked for a **"Spell it"** entry for words the trees don't have. They asked for it to work like
old phones with predictive text: each key holds letters in alphabetical order, the select thumb shows the 8
most common or most used words those keys can spell, and the left thumb goes back one step. You hold a key
to pick one exact letter, and one key holds numbers and punctuation. Two follow-ups the same day: a word
that is spelled out joins the word list as soon as it is chosen, and an **edit mode** places new words into
categories.

Code: `aac/spell/spell.py` (engine), `aac/spell/tft_layout.py` (screen), `aac/spell/layout.py` (which
letters go on which key), `aac/app/device.py` (modes `spell` and `edit`). Tests:
`tests/test_spell.py` and `tests/test_spell_device.py`. No hardware is needed for any of it.

## Keys

| key (finger) | letters | | key (finger) | letters |
|---|---|---|---|---|
| 1 L index  | a b c d | | 4 R index  | p q r s |
| 2 L middle | e f g h | | 5 R middle | t u v |
| 3 L ring   | i j k l | | 6 R ring   | w x y z |
| 7 L pinky  | m n o   | | 8 R pinky  | numbers and punctuation |

The alphabet runs down the left hand and then down the right. No key holds more than 4 letters, so when
you hold a key, its letters land on the other hand's 4 keys in order. For example, hold `pqrs` and press
left index = p, left middle = q, and so on.

## Gestures

| state | gesture | does |
|---|---|---|
| letters | **tap** a key | adds that key (any of its letters); the best word is spoken |
| letters | **hold** a key ≥ 350 ms | shows and speaks its letters on the other keys |
| letters | hold + **second key** | adds exactly that letter (no wait needed once 120 ms have passed) |
| letters | hold key 8 + thumbs | pages through `. , ? ! ' - :` / `0–6` / `7 8 9 @ & / ;` |
| letters | **right thumb** | shows the 8 best words on the keys (index fingers first: 1 4 2 5 3 6 7 8) |
| letters | **left thumb** | deletes the last key; with nothing typed, done (back to the main menu) |
| choose | a key | enters that word (and a space); back to letters |
| choose | right / left thumb | the next 8 words / back to letters with the taps kept |
| any | **both thumbs** | cancel: the words entered in this Spell it session are taken back out |

- **Timing.** A tap counts on release and never waits for a timer. A second key within 120 ms of the
  first is fast typing (two taps), not a pick.
- **Word order** (revised later that day; see "Word order and vowels" below). One list, sorted by a
  score: English frequency + use × log₂(1 + times you chose it) + a small bonus for a whole word.
  Completions compete with whole words, so *h e l* gives *help* first. Every word you choose counts, so
  your words rise. Apostrophes are free: `d o n t` finds *don't*.
- **Spelled-out words.** A sequence of held letters is offered as written, first. Choosing it adds it to
  the word list at once (`WordPredictor.add_word`) and to the user list **New words**.
- **Punctuation.** Sentence punctuation picked with nothing typed is entered at once and joined to the
  previous word (*go.*).
- **Configuration.** The thumbs, hold time and overlap window are config values (`"spell"` in
  `hs10k.json`).

## Where it lives

- Left thumb + 3 opens Spell it. That slot was free in `hs10k.json`.
- A tree node of kind `spell` also opens it.
- The encoder menu has a **Spell it** item.

Every top-level key of `hs-words` is already a shelf, so no shelf was moved. In the v1 autofill word tree
of the findability study (7 top buttons), Spell it would be the 8th.

## Edit mode: placing new words

Encoder menu → **Place new words, N waiting**. For each New word in turn:

- **Hold keys to a category and release** (the same gesture as choosing a word). The word becomes a child
  of that node, on the first free key in the order 1 4 2 5 3 6 7 8. The device says where it went: "zyx
  placed under pronouns, keys 1 1 4".
- Right thumb = skip (the word goes to the back of the queue), left thumb = done, both thumbs = drop the
  word from New words. It stays in the word list.
- A full node says "go one level deeper".

Placements are kept in `<data dir>/tree_additions.json` and laid over the tree at every load. The library
files are never rewritten, and existing paths never move.

## Screen

The case puts the portrait TFT **between the two key columns**, 4 keys each side (`mech/case`, figure 1).
So the screen shows each key's letters, and the word that key will pick, **beside that key**:

- left-hand keys in the left column, right-hand keys in the right, one row per finger;
- the thumb line at the thumbs' end of the screen;
- the top word large, and the typed keys under it.

Pressing the right thumb only changes which line of each key is bright. The word you already see next to
a key is the word that key picks. Previews, drawn with the firmware's own 5×7 font:

- `docs/spell/tft-128x160-handheld.png`
- `docs/spell/tft-128x160-desk.png`
- `docs/spell/tft-240x320-handheld.png`

**Today's firmware draws only two text fields** (`set_mode`, `set_status`), so the device shows a
two-line summary there (`Speller.tft_text()`: the top word / next words; `Hold pqrs` / `1p 2q 3r 7s`;
`Choose` / `1the 4then …`). The per-key layout needs one new firmware command that draws ~20 positioned
text items (`tft_layout.layout()` produces them), plus a reflash.

Found while rendering: the firmware font's **`d` had no stem** (`0x70`; the classic 5×7 font has `0x7f`),
so every "d" on the TFT drew like "o". It is fixed in `font5x7.h` and takes effect on the next reflash.

## Measured (RESULTS 2026-12-03 "Spell it")

| | presses per word |
|---|---|
| chosen layout (`abcd efgh ijkl mno pqrs tuv wxyz`) | 4.30 |
| phone-like grouping | 4.30 |
| best of 7 140 layouts with 2–6 letters per key (loses one-hand-holds, other-hand-picks) | 4.25 |
| letters per word, for comparison | 4.25 |

- **Layout barely matters.** The chosen layout is the best of the 21 with 3–4 letters per key.
  Autocompletion makes Spell it cost about one press per letter, including the select thumb and the pick.
- **Study sentences** (327, findability): 20.7 presses per sentence when every word is spelled.
- **Against the tree:** spelling only the content words costs 16.2 presses per sentence, against 9.9
  through the v1 autofill tree (whose tree was built to hold those words). Spell it is the fallback, not
  the main path.
- **Speed on this PC:** word-list lookup p95 1.2 ms (max 2.6 ms); building the index takes 42 ms, once.
  **Not yet measured on the board.**

## Word order and vowels (2026-12-03, later)

The user asked for three things:
- order the words by use, with the user's choices adjusting the weights as they go;
- let vowels be skipped, matching a word by its consonants;
- measure a practised user who puts a vowel or a held letter in only when it helps.

Measured with `aac/spell/simulate.py`, which runs the device's own `SpellDict`:

| result | presses per word |
|---|---|
| exact-length first (the earlier rule) | 4.30 |
| one list ordered by score (exact +0.5, extra 0) | 4.19 |
| a penalty on letters still to type | only made it worse |

**Learning** (study sentences typed twice):

| | 1st pass | 2nd pass |
|---|---|---|
| per-word use counts | 4.04 | 3.58 |

- The per-word use counts are what learns the user. They are on.
- **Learning the global weights did not help.** The first learner ("the chosen word beats everything
  listed above it") made it worse: 3.84. It learned when people stop (the moment the word appears), not
  what they prefer.
- The second learner ("the word should have shown up one tap sooner") pushed the use weight down, because
  missed words are mostly first-time words. With the use weight frozen it is neutral: 3.63 vs 3.58.
  `adapt` is off by default; the code stays.

**Vowels optional.** Any vowel after the first letter may be left out. Full-word typists:

| setting | presses per word |
|---|---|
| vowels optional off | 4.19 |
| on, skip weight −1.5 | 4.19 |
| on, skip weight 0 | 4.40 |
| typing consonants only, best case | 4.37 |

**No gain**: 7 shared keys rely on the vowels to tell words apart, and people stop after about 2 taps
anyway. **Off by default** (`skip_vowels`); when switched on its weight is 0, which is the best for
someone who means to skip vowels.

**A practised user** (`simulate.py expert`):
- **Setup:** half the study sentences typed 3 times as warm-up, then the other half measured. Each word is
  measured after its warm-up uses.
- **Typing strategies:**
  - full: every letter typed;
  - optional vowels on, letters typed;
  - consonants only;
  - optimal: per letter, a tap, a held exact letter, or (for a vowel) leaving it out, whichever brings the
    word on screen soonest;
  - optimal without vowel skipping.

| typist | mean | p50 | p90 | never used | used 3–5× | used 6×+ |
|---|---|---|---|---|---|---|
| all letters, vowels optional off | 3.87 | 3 | 6 | 5.80 | 4.28 | 3.20 |
| all letters, vowels optional on | 4.04 | 3 | 6 | 6.15 | 4.60 | 3.29 |
| consonants only | 4.82 | 3 | 9 | 7.77 | 6.49 | 3.62 |
| optimal (vowels + held letters when they help) | 3.91 | 3 | 6 | 5.71 | 4.41 | 3.27 |
| optimal, no vowel skipping (taps + held) | **3.82** | 3 | **5** | 5.65 | 4.15 | 3.20 |

- **Distribution** (all letters typed): 58 % of words at 3 presses (1 tap + select + key), 18 % at 4,
  13 % at 5, 7 % at 6, 3 % at 7 or more.
- **Not a bell curve.** It is piled at the minimum of 3, with a tail made of words the user had never
  used.
- **Mixing held letters in** helps a little (3.87 → 3.82, p90 6 → 5); held letters were used in 5 % of
  words.
- **Vowel skipping does not help even the ideal user**, because the lists it adds crowd everyone's lists.
- The measured half had no words used 1–2 times: every warm-up word was typed 3 times.

## Spell it is for words the trees can't reach (T-Rex, 2026-12-03)

> "When you go to spelling you are often going to be typing new words / words that can't be reached by
> the regular trees. Make a note, and maybe this should be a configuration option."

**This changes how to read every number above.**
- Those numbers weigh words by how often they occur in English, so common words dominate, and most common
  words are already in the trees.
- The real Spell it workload is the rest: rarer words, names and new words.

Measured with `aac/spell/simulate.py tree` (presses per word, full-word typist, weighted by English use):
- The hs10k trees reach 1 586 single words, 1 556 of them in the dictionary.
- 8 661 dictionary words are not in any tree.

| tree words | exact-word bonus | out-of-tree words | tree words spelled anyway |
|---|---|---|---|
| keep | 0.5 | 5.61 | 3.58 |
| lower −1 | 0.5 | 5.28 | 4.04 |
| **lower −2 (default)** | 0.5 | **5.20** | 4.84 |
| lower −4 | 0.5 | 5.18 | 6.13 |
| hide | 0.5 | 5.18 | 8.76 |
| keep | 2.0 | 5.65 | 3.67 |
| lower −2 | 2.0 | 5.32 | 4.67 |

- **Out-of-tree words cost more to spell:** 5.61 presses vs 4.19 over all of English.
- **Lowering tree words by −2 gets almost all of hiding's gain** (5.20 vs 5.18). A tree word spelled
  anyway, out of habit or because the user can't find it, still shows up: 4.84 presses, against 8.76
  letter by letter when hidden.
- **A bigger bonus for whole words does not help these words** (2.0 is worse than 0.5).
- **Words the trees lack entirely** (names, jargon: "braille" and "Perkins" are not in the dictionary)
  are spelled letter by letter, whatever the setting. The dictionary learns them on first use.

**The setting:** `"spell": {"tree_words": "keep"}` in the config, one of:
- `keep` (default since 2026-12-10): tree words ranked like any other;
- `lower` (the default until 2026-12-10): tree words get the `tree` weight, −2;
- `hide`: never offered.

The device gathers tree words from the base tree and every list tree, plus words the user places with the
edit mode.

**Still to do:** the practised-user and learning numbers above should be rerun on an out-of-tree workload.
That needs a realistic sample of what people actually spell; the study sentences are mostly tree words.

## Who I am (Settings menu, 2026-12-03)

Spell it is also how the device types text fields. Settings > Who I am > Name / Email / About me opens Spell it
with its words going into that field instead of the sentence:
- left thumb with nothing typed = save;
- both thumbs or an empty field = unchanged;
- names get capitals;
- an email joins without spaces and teaches the word list nothing.

The symbol key has a fourth page for addresses: `_ + = ( ) # %`. See `aac/app/whoami.py` and
`tests/test_whoami.py`.

## Open points

- **Which way round the device is held.** That decides the screen rows (`grip`) and which thumb is which;
  check on a unit.
- **Short whole words can be buried by common longer ones.** With the exact-word bonus at 0.5, "com" ranks 44th
  after c-o-m (come, company, … come first). Held letters get it in 6 presses + 2. The simulation says the scored
  list wins overall. Watch for this with people.
- **The floor is 3 presses** (tap, select, key). For a practised user, 58 % of words sit there. A thumb
  that takes the top word directly would make those 2 presses. Measure how often the wanted word is first
  before changing the gestures.
- **The firmware command** for the per-key screen.
- **Speech in choose mode** reads all 8 words. Measure whether blind users want fewer.
