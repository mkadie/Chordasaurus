# Word and phrase prediction (apps `perkins_words`, `perkins_phrases`)

- `predict.py` — `WordPredictor` (adaptive: corpus frequency + the user's own use, learns new words after
  their 2nd use, user counts in `<data dir>/predict_user.json`) and `PhrasePredictor` (phrases whose words
  start with the line typed so far; the user's saved Phrases first). Stdlib only.
- `en_words.tsv` — 10 217 words with their Zipf frequency: the top 10 000 English words of wordfreq's "large"
  list (lowercase letters, at most one apostrophe, single letters only "a" and "i") plus every word of
  `aac/library/hs-words.vocab`. Regenerate with `make_wordlist.py` (needs `pip install wordfreq`, dev
  machine only; the device reads the TSV).
- `blocklist.txt` — words never offered as prompts (they can still be typed). Edit freely.
- Speech: prompts are spoken lowercase; `bin/precache --words 10000` puts them in the speech cache so a
  prompt never waits for Piper (an uncached word costs the board ≈ 0.3 s, RESULTS 2026-11-17).

## Licence and credits of `en_words.tsv`

The word list is derived from the data of **wordfreq** by Robyn Speer (doi:10.5281/zenodo.7199437) and is
therefore licensed **CC BY-SA 4.0** (https://creativecommons.org/licenses/by-sa/4.0/). wordfreq's data
includes Google Books Ngrams (http://books.google.com/ngrams), the Leeds Internet Corpus, Wikipedia,
ParaCrawl, OPUS OpenSubtitles 2018 (data from the OpenSubtitles project), and the **SUBTLEX** word lists by
Marc Brysbaert et al. — SUBTLEX is freely available data
(http://crr.ugent.be/programs-data/subtitle-frequencies). The code in this directory is the repository's own.
