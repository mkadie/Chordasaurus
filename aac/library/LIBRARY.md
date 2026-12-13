# The library — no-reuse phrase trees (started 2026-10-08)

Implements the ordered-hold selector from `docs/ENCODINGS.md`. T-Rex used a
similar structure in his 1990s full-language AAC device.

## Files

| file | what |
|---|---|
| `build_library.py` | outline → keys assigned, validated → `out/*.json` (firmware/Linux), `out/*.csv`, `out/*.md` (printable map) |
| `core-shelves.lib` | shelves 1–7, the general core shared by adult profiles |
| `shelf8-talk-about.lib` | shelf 8, general build: topics |
| `shelf8-au2027.lib` | shelf 8, event build: Autodesk University 2027, to depth 3 |
| `general-adult.lib`, `event-au2027.lib` | profiles = which shelves are included |

`python3 build_library.py *.lib` rebuilds; `tests/test_library.py` checks that
every profile builds, no path reuses a key, and growing a list never moves an
existing path.

## Layout

```
  shelf keys (pinned)          7 Feelings              8 topic shelf (swappable)
                     3 Hello  2 Wants  1 Yes  |  4 No  5 Help  6 Question
                         left ring/middle/index   right index/middle/ring
```

Yes and No sit on the two index fingers — the strongest, and a symmetric pair.
Pressing and releasing a shelf key alone says its head phrase ("Yes.",
"Help!"), so the eight most urgent utterances are one press.

**Children are listed most-used first and get keys automatically**: strongest
free finger first (index, middle, ring, pinky); at equal strength, the hand
opposite the previous key, because alternating hands is faster. Authors write
ordered lists, not key codes. `key=` pins a node where a mnemonic matters.

## Thumbs: the user's own shelves

> **Superseded 2026-10-08** by `docs/COMPOSE.md`: the left thumb opens
> user-editable lists (Phrases, Words, Autocomplete, Letters, Numbers,
> Equations, two open). The table below is kept for history.

The thumbs are outside the 8, so a thumb pressed **first** opens a second set
of shelves for what the user adds — the part that lets them say anything while
the core stays fixed:

| start with | shelf set | contents |
|---|---|---|
| left thumb | **My people** | names of friends, family, care team, colleagues — user-added |
| right thumb | **My words** | places, things, the user's own phrases, favourites |
| both thumbs | **Device** | repeat last, louder, quieter, stop speaking, spell mode, switch hold/tap |

A thumb pressed **during** a sequence is still cancel (nothing spoken). Order
ambiguity on "both thumbs" needs the chord-timing window; to test.

User-added items **append**; they never displace what is learned. A
"recently used" branch is the one deliberately dynamic list, and it is labelled
as such.

## Tiers — one tree that grows

| tier | depth | capacity | intended for |
|---|---|---|---|
| T1 | 1 | 8 | single-press essentials |
| T2 | ≤2 | 64 | **starter, built** (`general-adult`) |
| T3 | ≤3 | 400 | core conversation; **event shelf built to here** |
| T4 | ≤4 | 2 080 | everyday adult vocabulary |
| T5 | ≤5 | 8 800 | broad vocabulary (~8 000 target) |

**"The next level starts where the last left off" is true by construction.**
A deeper tier only adds children under existing nodes, and appended children
never move existing paths (tested). So T2 → T3 → T4 is growth, not
replacement, and a user's motor patterns survive every upgrade. What it costs:
a node's head phrase must stay sensible as its category grows underneath it.

## Profiles — many lists, one mechanism

Different users need different trees, not different software: a profile is
just a set of included shelves. Planned axes:

- **Language and cognitive level:** emergent (T2, icon-led, short phrases);
  conversational (T3–T4); full language (T5 plus spelling).
- **Age:** child, teen, adult — different topics and register.
- **Setting:** event, school, work, care — the swappable shelf 8.

## Group descriptions: words and icons

Every node has a screen label (the group description) and an `icon` keyword.
The 160 × 128 TFT can show a label plus a small icon per remaining key.
Symbol sets and their licences matter for a 750-unit product (check before
use): **OpenMoji** (CC BY-SA) and **Mulberry Symbols** (CC BY-SA, adult-oriented)
allow commercial use with attribution and share-alike; **ARASAAC** is
non-commercial (CC BY-NC-SA) — fine for the open design, not for a sold unit.

## Building the best lists — the research problem

This is the part that could be a PhD. Formally: place N phrases on the tree to
minimise the **expected selection cost** Σ frequency(phrase) × cost(path),
where cost(path) counts presses and finger effort, **subject to** groupings a
person can predict (semantic coherence) — a frequency-optimal tree that nobody
can navigate is worthless. Inputs worth using:

- core-vocabulary studies (a few hundred words cover most everyday use);
- AAC-style message corpora for phrase frequencies (e.g. Vertanen and
  Kristensson's crowdsourced AAC corpus — verify the reference);
- the user's own logs, later: which paths they actually use.

Measure a list by coverage (share of real utterances reachable within k
presses), expected presses per utterance, and navigation time for novices.

## High-school words (`hs-words.vocab` → `hs-words.lib`), draft 2

The Words list (left thumb + 4) for a student through high school: **1 843
entries, no duplicates**, in a no-reuse tree: **7 categories + Spell it**
(2026-12-04; draft 1 had 8 shelves and 1 790 entries). 46 sub-categories, 263
heads at depth 3, 1 291 entries at depth 4 and 235 at depth 5. Depth 5 is used
only in the two topic shelves (6 and 7), which are too large for depth 4.

| key | shelf | entries | sub-categories |
|---|---|---|---|
| 1 | People | 186 | pronouns, family, friends, school staff, helper (1-7 and 1-8 left free) |
| 4 | Actions | 260 | moving, core verbs, thinking, talking, senses, free time, jobs and tasks |
| 2 | Describing | 248 | judging, size and amount, feelings, colors and shapes, qualities, adverbs, my opinion |
| 5 | Little words | 206 | pointing words, position, questions, social words, time order, punctuation, word endings |
| 3 | Needs (says "I need") | 209 | basic needs, medical, my supports, safety, body, calm down (3-7 free) |
| 6 | Things, places and time | 351 | food, clothes, technology, at home, places, time, stuff |
| 7 | My topics | 382 | classes, school, learning, sports and games, music and shows, after school, world |
| 8 | Spell it | 1 | no children: a `kind=spell` node that opens the Spell it mode (`docs/SPELL.md`) |

What moved (draft 1 → draft 2):
- **Needs** = People/body, People/safety and School/my supports, plus Describing/feelings' *hungry* and
  *comfortable* groups (hungry, thirsty, hot, cold…), the hospital group from places, glasses, wheelchair,
  walker, crutches, cane, toilet, bathroom, and Interests' stress group. New: bathroom words, position
  (move me, sit up), rest, pain words (sharp, throbbing, numb…), fever, nurse, *leave me alone*, and a
  *calm down* sub-category (overwhelmed, too loud, earplugs, therapy). Help, stop and wait stay in
  Actions; tired and quiet stay in Describing: they are core words on learned paths.
- **People, Actions, Little words** keep every path. **Describing** keeps every path except the two
  groups that moved to Needs (*confused* is pinned to its old key 2-5-7).
- **Things, places and time**: food, technology and stuff keep their paths (pizza is still 6-1-5-4);
  getting around folds into places, and Time becomes the *time* sub-category (6-7) with weather and
  holidays inside it.
- **My topics** = School + Interests, regrouped into 7 sub-categories; learning and after school are
  unchanged groups. No word was cut; only category labels ("days and times", "weather words"…) went.
- In the source, a head with no leaves followed by **indented groups** goes one level deeper
  (`compact_to_lib.py`); those groups hold at most 4 leaves.

Design rules used:

- **Core before fringe.** Pronouns, core verbs, describing words and little
  words take the four strongest keys — the words that build most sentences.
- **Every group head is a word.** Releasing on "parent" says "parent";
  continuing reaches mom, dad, brother… So the heads cost no extra depth.
- **Needs, safety and self-advocacy are first-class** (shelf 3): bathroom, pain,
  hurt, bully, private, unwanted touch, not okay; extra time, explain again,
  I'm stuck, my device.
- **Word endings and prefixes** (-s, -ed, -ing, -er, un-, re-…) are entries
  that join to the word before or after, so a small root vocabulary grows.
- **Teen life:** driving, college, career, relationships, identity, mental
  health — a student's life through grade 12, not a primary-school board.

**Provenance:** authored for this project, organised for the tree; not copied
from any published list. Before release, check coverage against the Dolch and
Fry sight-word lists, a core-vocabulary study, and an academic word list, and
record the gaps. The source is `hs-words.vocab` (one line per group); edit
that, then `python -X utf8 compact_to_lib.py hs-words.vocab` and
`python -X utf8 build_library.py hs-words.lib` (writes `out/hs-words.*`);
`tests/test_hs_words.py` fails if the generated files are stale.

**Two views of the Words list.** The tree is fixed and learnable. Words the
user adds, and every word in the tree, are also reachable **alphabetically**
with jump blocks (`docs/COMPOSE.md`); the encoder press at the list root
switches views. So additions never disturb learned paths.

Review copy: `out/vocabulary-high-school.xlsx` (one row per node, with keys;
not made by the build, regenerated by hand on 2026-12-04; a depth-5 row's
Group reads "head › sub-head").

## Top level for the first release: 7 categories + Spell it (proposal, 2026-12-03; accepted and built 2026-12-04)

**Status: accepted and built on 2026-12-04** — see "High-school words" above for the tree as built
and what moved. Changes from this proposal: Needs also took Describing's *hungry* and *comfortable*
groups; the Needs shelf head says "I need". The text below is the proposal as written.

T-Rex asked for **7 good categories plus Spell it**, including People, Needs and Actions, grounded in AAC
research where it exists. Today's word tree (`hs-words`) has 8 shelves and neither Needs nor Spell it.

**Measured** (`python -X utf8 aac/library/shelf_use.py`): the share of the 1 617 words in the 327
findability study sentences that each shelf supplies, and each shelf's share of English frequency over
its own words.

| shelf today | key | study sentences | conference | everyday | English freq. |
|---|---|---|---|---|---|
| Little words | 5 | 32.2 % | 30.5 % | 34.7 % | 55.6 % |
| Actions | 4 | 22.2 % | 24.7 % | 18.4 % | 14.6 % |
| People | 1 | 16.3 % | 17.1 % | 15.2 % | 12.5 % |
| *not in the tree (Spell it's job)* | — | 14.5 % | 16.3 % | 11.9 % | — |
| Describing | 2 | 7.0 % | 6.8 % | 7.3 % | 9.9 % |
| Things and places | 6 | 4.4 % | 2.4 % | 7.5 % | 2.2 % |
| Time | 7 | 1.7 % | 1.1 % | 2.7 % | 2.1 % |
| School | 3 | 1.6 % | 1.1 % | 2.3 % | 1.7 % |
| Interests | 8 | 0.1 % | 0.1 % | 0.0 % | 1.4 % |

- **The four core shelves supply 78 %** of the words: pronouns, core verbs, describing words and little
  words. This matches the core-vocabulary finding: a few hundred high-frequency words, mostly pronouns,
  verbs, descriptors and function words, make up most of what people say (Banajee et al. 2003; Stuart,
  Beukelman & King 1997 for older adults; Balandin & Iacono 1999 for adults at work). Keep them, on the
  keys they have now.
- **Time, School and Interests together supply 3.4 %**, less than a quarter of what Spell it has to
  cover. They are topic (fringe) vocabulary: they stay, but one level down.
- **Spell it would be the 4th most used top-level key.** The 235 missing words are inflections ("going",
  "made", "works"), event words ("session", "keynote", "badge"; the AU 2027 list covers many) and other
  everyday words ("room", "thanks", "way", "restroom").
- **Caveat:** the study sentences have no medical or care content, so they cannot measure Needs. Its place
  comes from the research below, not from these numbers.

**Proposed top level** (keys 1, 4, 2, 5 and 6 keep their content and their learned paths):

| key | finger | category | from | basis |
|---|---|---|---|---|
| 1 | L index | **People** | as now | Fitzgerald-key "who" column (yellow); pronouns are core |
| 4 | R index | **Actions** | as now | Fitzgerald-key verbs (green); verbs are core |
| 2 | L middle | **Describing** | as now (feelings stay here) | Fitzgerald-key descriptors (blue) |
| 5 | R middle | **Little words** | as now | function words, questions and social words (white, purple and pink); 32 % of use |
| 3 | L ring | **Needs** *(new)* | People/body, People/safety, School/my supports + new | adult and ICU boards lead with basic needs, pain, comfort, help (UNL AAC-for-ICU boards); PODD-style "something's wrong" / "I need" |
| 6 | R ring | **Things, places and time** | Things and places + Time | nouns (orange); together 6.1 % of use |
| 7 | L pinky | **My topics** | School + Interests | thematic (schematic) groups; swappable per user (school, work, hobbies) like the phrase tree's topic shelf |
| 8 | R pinky | **Spell it** | the Spell it mode (a `kind=spell` node) | every adult board carries an alphabet for words the board lacks; here it opens Spell it |

**Why this shape:**
- **Grammatical categories for the core, a pragmatic one for Needs, thematic ones for topics.** This is
  the usual mix. The Fitzgerald key organises core words by part of speech. Urgent and care messages are
  grouped by purpose. The research on taxonomic vs schematic layouts (Fallon, Light & Achenbach 2003;
  Drager et al. 2003) finds young children do better with thematic groups and is mixed beyond that. This
  device targets readers from high school up, so taxonomic core plus thematic topics is defensible, not
  proven.
- **Needs is first-class even though everyday sentences rarely use it**, for the same reason Help is a
  pinned phrase shelf: when it is needed it is urgent, and it must not be behind a topic. Needs holds
  *words* (pain, bathroom, cold, medicine, stop); the Core phrases list keeps whole sentences.

**Open choices:**
1. **Spell it on a pinky.** By use it ranks 4th, ahead of Describing, so a stronger finger is arguable.
   Proposed: key 8, because it is one press per spelled word, not one per letter, and because the core
   shelves keep their keys.
2. **Capacity.** Each shelf holds about 260 words at depth ≤ 4 (7 sub-categories × 37). Things and places
   + Time is 354 words, and School + Interests 420. Merging them needs depth 5 for some groups, or cuts.
   Needs starts from about 108 moved words plus new ones.
3. **Needs vs the phrase tree.** The adult phrase tree (Core phrases, left thumb + 2) already has Wants and
   Help shelves. Needs in the word tree holds single words for building sentences; the two should not
   drift apart.

**Research to verify before citing:** the Modified Fitzgerald key's colours vary by source
(PrAACticalAAC; Goossens, Crain & Elder is the alternative). The adult core lists (Balandin & Iacono
1999; Stuart, Beukelman & King 1997) were found through secondary listings and have not been opened.

## Research trees: `hs-research.lib`, `tradeshow-research.lib` (2026-12-04, Settings > Word tree)

T-Rex, 2026-12-04: "try the re-homed variant too as alternate menu choice".

**These are alternates to `hs-words`, not replacements.** Settings > Word tree switches between them. The
choice is kept in `config_chord.txt` (`words =`), and `hs10k.json` lists them under `word_trees`.

**How they were made** (`audiences/` in AAC-Findability-Vocabulary-Research, README there; exported by its `adapters/chord_braille/export.py`):
- **The sentences are imagined.** A local model (qwen3.8-27b) wrote about 4 300 sentences per audience (trade
  show, high school). The trees are built from the words used at least twice.
- **The same 7 categories + Spell it as `hs-words`.** The 27B sorted the words into them and organised each
  category.
- **Promoted:** each sub-category's button is its most used word, so pressing it says that word.
- **Re-homed:** a word moved to the category where the simulated people looked for it, when they looked
  there at least 0.10 more often. High school: I, we, like to Little words; need, want to Needs; do, next to
  Actions; water to Things. Trade show: I, my, have to Little words; need to Needs; where to Things.
- **Cleaned for the device** (`build.py device`): contraction pieces ("ve", "ll", "didn") removed, and the
  top-level keys pinned to `hs-words`'s, so switching never moves a category under the fingers.

**What is measured:** only simulated people (the 27B playing personas), on the 30 most used words. The
re-homing used those same answers, so its gain is partly by construction (RESULTS 2026-12-04, audience trees).
**No real user has tried them.** They hold about 850-860 words against `hs-words`'s 1 840, so more words
need Spell it.

## Math (`math.lib`) — left thumb + 6, library method

180 entries; each has a screen label, a spoken form and a written form
("×" / "times" / " × "). The compose buffer writes symbols and speaks words:
`x² + 2x` is said "x squared plus two x".

| key | shelf | contents |
|---|---|---|
| 1 | Numbers | 0–9, tens, big numbers, point/negative/percent/degrees, fractions, π e ∞ i |
| 4 | Operations | + − × ÷ = ± ! — one level, two presses |
| 2 | Algebra | variables, functions, expressions, lines (y = mx + b), solve/simplify/factor, logs |
| 5 | Grouping and powers | ( ) [ ] { }, ² ³ ^ ⁻¹, √ ∛ ⁿ√, absolute value |
| 3 | Compare | < > ≤ ≥ ≠ ≈ ∝ — one level |
| 6 | Geometry and trig | sin cos tan, reciprocals, inverses, θ α β ∠, ⊥ ∥ ≅ ∼, measures, key formulas |
| 7 | Statistics and calculus | mean median mode σ Σ, probability, lim → d/dx ∫ Δ, sets |
| 8 | My formulas | the user's saved equations, alphabetical |

Math stays a building-block list for now (T-Rex): linear, written as symbols,
spoken correctly per part. Two-dimensional layout (stacked fractions,
matrices) and Nemeth/UEB-technical braille input are future work.

## Status (2026-10-08)

- Built: shelves 1–7 to depth 2 (56 phrases + 7 heads); topic shelf to depth 2;
  **AU 2027 shelf to depth 3** (7 groups × 6 = 42 phrases). Event build: 106 nodes.
- Placeholders `{name}`, `{contact}` are filled from the user's lists.
- Next: My people / My words / Device shelves, T3 for shelves 1–7, an icon
  pass, and a starter list review by T-Rex.


## v0 category trees for the Chords ordered app (copied 2026-12-01)

`words_v0.tree` (449 words) and `phrases_v0.tree` (227 phrases) are **v0 from the findability study**
(the findability study, 2026-11-30, now `findability/` in AAC-Findability-Vocabulary-Research): indented text, two spaces per level, up to 8 children
per node in dot order 1-8, every node sayable. They are a baseline to score, not a design; the study's method
(its README) is what improves them. Read by `aac/app/ordered_tree.py`; the Chords ordered app (`aac/app/apps.py`)
walks them one finger press per level. `bin/precache --ordered` puts every prompt they produce in the speech cache.
