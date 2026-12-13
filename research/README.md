# Research moved

The vocabulary research that started here moved to its own repository on 2026-12-06, with its git history:
**[AAC-Findability-Vocabulary-Research](https://github.com/mkadie/AAC-Findability-Vocabulary-Research)** (private for now).

| was here | is now |
|---|---|
| `research/findability/` | `findability/`: tree testing with simulated personas, the human survey |
| `research/audiences/` | `audiences/`: trade-show and high-school trees |
| `research/audiences/gloss.py`, `pos.py`, `research/asl-phrases/` | `asl/` |
| `docs/papers/` | `papers/` |

That repository serves more than one device. chord_braille is one adapter there (`adapters/chord_braille/`): it
exports the word trees and ASL data this repository uses (`aac/library/hs-research.lib`, `tradeshow-research.lib`,
`aac/asl/pos.json`, `aac/asl/gloss_ngrams.json`). The device never runs that repository's code.

Three offline analyses here still read the study's sentences and trees: `aac/library/shelf_use.py`,
`aac/spell/layout.py` and `aac/spell/simulate.py adapt`. They find it through `AAC_RESEARCH`, else a checkout
next to this one (`../AAC-Findability-Vocabulary-Research`). Nothing on the unit and no test needs it.
