# ASL test: words in ASL order, English out

T-Rex, 2026-12-04:

> "Add ASL Autocompleting test as a menu option and start building the software for that."

This builds on PLAN "Chords" (2026-11-28): "one based on ASL: select words, and the words join into phrases
following ASL."

Started 2026-12-04 on branch `spell-it`:
- `aac/asl/asl.py`: the engine;
- `apps.AslApp`, in the knob menu under Apps > **ASL test**;
- `tests/test_asl.py`;
- `asl/gloss.py` in AAC-Findability-Vocabulary-Research: the evaluation.

**A test version. Not on the board yet.**

## What it does

1. The person picks words with Talk's word tree, in the order they would sign them (ASL gloss order):
   `TOMORROW STORE I GO`, `BOOTH WHERE`, `I FINISH EAT`.
2. **After each word, the screen shows the English it makes so far, and the likely next signs.**
3. **The right thumb speaks the English** ("I will go to the store tomorrow."); the left thumb deletes, as
   in Talk.
4. **Knob turn:** hear the next-sign suggestions one at a time. **Knob press within 5 s:** take the one just
   heard. Otherwise the knob press opens the menu, as everywhere else.
5. **Spell it** (key 8 in the tree) works as in Talk, for names and words the tree lacks.

## How the English is made: rules, on the device, no network

`asl.english(glosses)`:
- **Tense from signs:**
  - YESTERDAY, FINISH, ALREADY, LAST, or a past form → past;
  - TOMORROW, WILL, LATER, NEXT, TONIGHT → future.
- **Questions:** a question word anywhere (usually last in ASL) goes first, with do-support. "?" as the last
  token makes a yes/no question.
- **Negation:** NOT → don't / doesn't / didn't / won't / can't.
- **No verb:** an adjective or place gets "be" (`I TIRED` → "I am tired"). EXIST gives "there is".
- **Subject:**
  - the pronoun before the verb, or one signed at the end; a repeated pronoun at the end is dropped;
  - no pronoun → "I" for want / need / like, otherwise the noun before the verb (`PRESENTATION START WHEN`);
  - a verb first with no subject → a command (`HELP ME`).
- **Signs ASL puts last:** NEED / WANT / CAN move before the verb (`I HELP NEED` → "I need help"); a
  preposition at the end moves before its noun.
- **English additions:**
  - "to" between verbs (want to learn) and after motion verbs (go to the store);
  - "the" before singular count nouns;
  - "at" before noon / midnight;
  - the time phrase at the end;
  - third-person -s and past forms (an irregular table plus -ed).
- **Parts of speech:** built-in lists first, then `aac/asl/pos.json` (about 5 000 common words tagged by
  the local 4B model, **unverified**), then the word tree's shelf (Actions = verb, Describing =
  adjective…).

**Next sign:** trigram / bigram / unigram counts over a gloss corpus (`aac/asl/gloss_ngrams.json`, built by
`asl/gloss.py ngrams` in AAC-Findability-Vocabulary-Research).

## Limits: read before showing it to anyone

- **ASL is a language of its own, not English in another order.** Space, movement and the face carry its
  grammar: yes/no and wh-questions are marked on the face, negation by a headshake, topics by raised brows,
  and classifiers place and move things. None of that can be typed as a list of words.
- **This is a bridge for someone who thinks in ASL order and wants English speech out.** It is not a
  translation of ASL.
- **The glosses used to test it are written by a local language model, and are not verified ASL.** The
  score says how well the rules undo *that model's* gloss style, not how well they serve signers.
- **Before anyone relies on it, Deaf ASL users must try it and say what is wrong.** The right people to judge
  it are Deaf signers, and the design should change on their word, not on this test.
- **Context the rules cannot see:** a dropped subject is guessed as "I", and tense with no time sign is
  present.

## Measured

Model-made glosses scored against the original sentences. The numbers, method and examples are in
`RESULTS.md` (2026-12-04, ASL test). In short, on 9 000 held-out model glosses:
- the rules give exactly the original English for 15-22 % of sentences, with a mean word error of
  0.37-0.43;
- ASL order needs about 20 % fewer picks than English;
- the right next sign is among the knob's 3 suggestions 37-39 % of the time.

## A chord, not a string

Christine Sun Kim's TED talk [The enchanting music of sign language](https://www.ted.com/talks/christine_sun_kim_the_enchanting_music_of_sign_language)
(2015) puts the first limit above better than we did: she compares English to one piano key at a time, and ASL to a
chord of hand shape, face, body and speed. This test keeps only the order of the words and loses the rest of the chord.
What a key press could carry besides the word is in [`EXPRESSION.md`](EXPRESSION.md).

## Next

- **Run it on the board:** the rules are fast (string work), but the lookup is not measured there.
- **A "?" key or gesture for yes/no questions.** In ASL the face marks them; here it needs a key. Today "?"
  comes from Little words > punctuation.
- **A gloss vocabulary:** signs with no single English word (FINISH, WILL, IX-pointing, CL:) need entries.
- **Real gloss data.** Ask Deaf ASL users for sentences, or use a published gloss corpus if its licence
  allows; ASLG-PC12 is one, but its glosses are rule-made from English, so it has the same weakness as
  ours.
