# Chord encodings for a 10-key pocket AAC device (draft, 2026-10-08)

Paper section for the write-up. The device has **8 finger keys** (index,
middle, ring, pinky on each hand; the pinkies are backspace and enter in
Perkins mode) and **2 thumb keys**, duplicated top and bottom, plus an encoder.
Encoding is software configuration (handoff), so the same hardware can carry
several. Claim discipline still applies: an encoding is "supported" only when
it is selectable on the device.

**Citations are from memory and must be checked before submission.**

## How we compare encodings

| criterion | why it matters for AAC |
|---|---|
| Output unit | letters (spell anything, slow) vs words or phrases (fast, bounded vocabulary) |
| Learnability | strangers at a booth; users with cognitive load |
| Expert rate | AAC rates are far below speech rates; every selection saved counts |
| Motor load | simultaneous vs sequential presses; how many fingers held at once |
| Eyes-free | blind users; users looking at their listener |
| Existing users and tools | community, dictionaries, translation tables |

## 1. Perkins braille — chosen default

Six dot keys plus space; the layout of the Perkins Brailler (1951) and of
braille notetakers. 63 cells per chord; Grade 2 contractions raise the rate.
Translation through **liblouis**, one table per language. Strengths: an
established standard with existing users, eyes-free, and our backspace/enter
on the pinkies follow the dot 7/8 convention. Limit: output is letters and
contractions, so phrase speed depends on the user's braille fluency.

## 2. Stenographic, reduced to 10 keys

Stenotype theory (and the open-source **Plover** / Open Steno Project) writes
whole syllables or words in one stroke across ~22 keys: initial consonants,
vowels, final consonants, asterisk. Speed comes from **one stroke per word**.

T-Rex's mapping idea: 8 finger keys, with the **thumbs as bank shift**
(none / left / right / both = 4 banks × 8 = 32 virtual keys ≥ 22).

- **Honest limit:** a real steno stroke presses keys from several sections at
  once. With banks, one steno stroke becomes 2–3 physical chords, which gives
  up much of the one-stroke advantage. A 10-key chord has at most 1 023
  combinations per stroke; a steno stroke has far more.
- **Where it could still win:** a reduced theory designed for 10 keys
  (sections chosen so common syllables fall within one bank), reusing Plover's
  dictionary machinery. That is research, not v1.
- **Status:** stays open for v1 (PLAN unknown 4). Demonstrable as "steno-style
  mode" only if a working subset is on the device.

## 3. Letter-chording layouts built for few keys

Several published layouts fit 8 fingers + 2 thumbs almost exactly:

- **ASETNIOP** — 10 keys: the home row's 8 fingers plus thumbs; common letters
  are single keys, the rest are two-key chords. Designed for touchscreens.
- **ARTSEY** — 8 keys for one hand (2 × 4), frequency-ordered, popular in the
  mechanical-keyboard community. On our device, one hand per instance.
- Historical lineage: Engelbart's 5-key chord keyset (1968), the Microwriter
  (Endfield and Rainey, 1978), the Twiddler and BAT one-handed keyboards,
  GKOS (6 keys), Velotype (syllabic, Netherlands).

These are for people who want to **spell** but don't read braille. ASETNIOP is
the natural second encoding: same topology, no braille knowledge needed, and it
satisfies the "≥2 selectable encodings" claim.

## 4. Sequential codes (Morse)

Morse is used by some AAC users with one or two switches. It is sequential, not
chorded, and needs only two keys, so it is the accessibility floor: any user who
can operate two of our ten keys can communicate. Cheap to add.

## 5. Ordered-hold phrase selection — "the library" (T-Rex, new)

### The idea

Phrases are shelved like a library: 8 top classes, each with sub-classes, down
to a single phrase. The user **presses and holds keys in sequence**. Each newly
pressed key chooses among the keys not yet held, so the choices narrow 8, 7, 6,
…, and **releasing everything commits**. Frequent phrases are short sequences
learned as motor patterns; anything else is reachable by reading the menu
level by level.

### The numbers

A held key cannot be pressed again, so a sequence of *k* keys is an ordered
selection from 8: P(8, *k*) = 8! / (8 − *k*)!.

| depth *k* | sequences at that depth | cumulative |
|---|---|---|
| 1 | 8 | 8 |
| 2 | 56 | 64 |
| 3 | 336 | 400 |
| 4 | 1 680 | 2 080 |
| 5 | 6 720 | 8 800 |
| 6 | 20 160 | 28 960 |
| 7 | 40 320 | 69 280 |
| 8 | 40 320 | 109 600 |

- **Correction to "8! options":** 8! = 40 320 is reached at depth **7**. The
  8th press has only one key left, so it adds no information. If commit-on-
  release is allowed at every depth, the space is 69 280 distinct selections
  (109 600 counts the forced 8th press separately).
- One full selection carries about 15.3 bits, versus about 6 bits for one
  Perkins chord. Information is not the bottleneck; motor and reading time is.
- **400 phrases within three presses.** A few hundred core words and phrases
  cover most everyday use (core-vocabulary research; to cite), so the shallow
  levels are where design effort pays.
- **Implementation note:** a sequence prefix is a Lehmer code (factorial number
  system), so a node ID converts to and from its key sequence arithmetically.

### Prior art — closest relatives, and what seems new

- **Minspeak / semantic compaction** (Baker, 1980s): short sequences of
  multi-meaning icons retrieve words and phrases. Same "sequence → stored
  message" principle, on a selection grid.
- **LAMP** (Language Acquisition through Motor Planning): consistent motor
  patterns per word are central to learning. This supports fixed, never-
  reordered key paths.
- **Marking menus** (Kurtenbach and Buxton, 1990s): novices see the menu after
  a short hesitation; experts perform the same gesture without looking.
  This is exactly the novice-to-expert path the library needs.
- Chord-to-stored-text and group-then-item chord keyboards appear in old
  patents (US4694280, US5535421; Semantic Compaction's US5748177). All are
  long expired.
- **Not found in a quick search:** ordered, held, no-reuse key sequences as a
  hierarchical phrase selector on a chord keyboard. **Run a proper prior-art
  search before the write-up says "novel".**
- The library analogy has a direct ancestor: Dewey's classification (10
  classes, 10 divisions, 10 sections).

### Hold versus tap — the counter-case (T-Rex, 2026-10-08)

The obvious alternative is **press-and-release taps with key reuse**: 8^k
sequences in k presses (8^7 ≈ 2.1 million, 8^8 ≈ 16.8 million), against
P(8, k) for held keys. Capacity per press is 3 bits for every tap, but only
log2(9 − i) bits for the i-th held key (3, 2.8, 2.6, 2.3, 2.0, 1.6, 1.0, 0).

**But capacity is not where the two differ for AAC; the terminator is.**
Holding has an implicit end: releasing everything commits, so **every node can
be both a phrase and a category** (release at "A" says one thing; continue to
"A, B" goes deeper). A tap sequence has no natural end. It needs one of:

- **a commit press** (+1 press per selection), or
- **a timeout** (adds its full length to every selection), or
- **a prefix-free tree**: each key at a node is a phrase *or* a sub-category,
  never both. No terminator, but shallow keys taken by categories cannot also
  be phrases.

Presses needed to reach a vocabulary of N:

| N | hold (release commits) | tap + commit press | tap, fixed depth / prefix-free |
|---|---|---|---|
| 8 | 1 | 2 | 1 |
| 50 | 2 | 3 | 2 |
| 400 | 3 | 4 | 3 |
| 2 000 | 4 | 5 | 4 |
| 8 000 | 5 | 6 | 5 |
| 40 000 | 7 | 7 | 6 |

So holding matches or beats tap-with-commit up to about 40 000 phrases, and ties
the prefix-free tap tree to about 8 000. That covers the depths where an AAC
user actually lives. Reuse only pays above roughly 10 000 phrases.

**Time model** (assumptions to measure, not facts):

- Hold, depth k: (k − 1) × Δp + release, where Δp is the interval between
  presses of *different* fingers (an arpeggio; no release between presses).
- Tap, depth k: k × Δt (+ commit or timeout), where Δt includes a release, and
  is longer when the same finger repeats.
- Example at Δp ≈ Δt ≈ 150 ms, depth 3: hold ≈ 0.4 s; tap + commit ≈ 0.6 s;
  tap + 600 ms timeout ≈ 1.05 s.
- **Novices** read a menu at every level (on the order of seconds per level);
  that dominates both modes, so the difference is an **expert** effect.

**What favours tap:** no sustained hold, so better for users with weakness,
tremor or fatigue; no order ambiguity between near-simultaneous presses;
higher capacity per press at depth.

**What favours hold:** implicit commit, every node usable as a phrase, a
natural undo (lift the last key to step back a level), one motor gesture per
phrase, and no repeated-finger slowdown.

**Proposal: one library, two input modes.** Define the library on the
no-reuse tree. Hold mode commits on release. Tap mode enters the *same*
sequence as taps and commits with a thumb key (or a per-user timeout). Same
paths, same learned patterns, so a user can switch with their condition or
fatigue, and the comparison becomes a clean within-subject experiment.

**Measure, don't argue:** the firmware already timestamps every press and
release per key. Run the same target phrases at depths 2–4, memorised and
menu-guided, in hold mode and both tap variants; record time from first press
to commit, and errors. A browser harness on an NKRO keyboard can collect
first numbers before the hardware exists.

### Design decisions to make

1. **Commit and confirm.** Recommended default: **commit on full release, no
   confirm step**, because AAC speed matters more than anything else. Abort by
   tapping a thumb key while still holding (nothing is spoken). Haptic tick
   per level; the TFT shows the current node. A **confirm option** in the Mode
   menu for new users, and per-phrase "confirm" for high-stakes phrases.
2. **Key meaning across levels.** At each node the children sit on the keys
   not yet held, so a key cannot mean the same thing at every level. Options:
   children labelled by key identity (stable where possible), or by position
   among the remaining keys (stable list order, shifting keys). Test both for
   memorability.
3. **Near-simultaneous presses.** Order must be resolved between presses that
   land within a few tens of ms. Options: require a minimum gap (the
   chord-timing calibration already measures this per user), or treat
   near-simultaneous pairs as their own branch, or map both orders to the same
   node. Affects both speed and error rate.
4. **Motor load.** Deep selections mean holding 5–7 keys while sequencing the
   next. Most users should live at depth 2–4. Measure fatigue and errors by
   depth.
5. **Thumbs as shelves.** Thumb keys are outside the 8: none / left / right /
   both could select four separate libraries (×4 capacity), or be reserved for
   cancel and repeat. Decide which.
6. **Never reorder automatically.** Prediction and frequency can suggest new
   placements, but paths the user has learned must not move (LAMP). Recents
   and favourites get their own fixed branch.
7. **Eyes-free.** On hesitation, speak the current level's category names (after
   speech is ready); before that, the screen and haptics carry it.
8. **Out-of-library words.** Switch to Perkins or ASETNIOP to spell, then
   offer to shelve the new phrase.

### Implementation

Started in `aac/library/` (see LIBRARY.md): outline files, automatic key
assignment, tiers that grow without moving learned paths, thumb-first user
shelves, and the AU 2027 event shelf.

### Evaluation plan (for the write-up)

- Build a starter library: ~400 phrases at depth ≤3, then a deeper catalogue.
- Measure novice time per selection with menus versus expert time from memory,
  per depth, and errors.
- Booth version: "say your first phrase in 60 seconds", alongside the braille
  "type your name" challenge.
