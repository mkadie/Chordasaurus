# chord_braille — copyright and license notices

Required Notice: Copyright (c) 2026 Michael Kadie (https://github.com/mkadie/Chordasaurus)

## License

chord_braille is **source-available for noncommercial use** under the
[PolyForm Noncommercial License 1.0.0](LICENSE.md): software, firmware, setup scripts, documentation, word
lists and hardware design files in this repository, **except** the third-party parts listed below, which keep
their own licenses.

- **Noncommercial use is free:** personal use, research, study, hobby projects, and use by charities,
  schools, public research, public safety or health organizations and government institutions. See the
  license for the exact terms.
- **Commercial use needs a separate commercial license** from the copyright holder. You can't sell it, or use it
  commercially, without talking to me. A for-profit care facility needs to license the design or buy licensed
  devices. Ask at <main@tssfaa.com> or through <https://github.com/mkadie>.
- Anyone who passes on a copy of any part of this work must pass on the license terms (or their URL) **and
  the Required Notice line above**.

## Third-party parts in this repository (their licenses, not PolyForm, apply)

| File | Origin | License |
|---|---|---|
| `aac/predict/en_words.tsv` | Derived from the data of **wordfreq** by Robyn Speer (doi:10.5281/zenodo.7199437). Its sources include Google Books Ngrams, the Leeds Internet Corpus, Wikipedia, ParaCrawl, OPUS OpenSubtitles 2018 and the SUBTLEX lists by Marc Brysbaert et al. Details: `aac/predict/README.md` | **CC BY-SA 4.0** (<https://creativecommons.org/licenses/by-sa/4.0/>). Share-alike: changes to this file stay CC BY-SA |
| `firmware/chord-braille/font5x7.h` (the glyph data) | The classic 5×7 ASCII glyph set, as used by the Adafruit GFX default font | Described as public domain. Confirm its provenance before a commercial release |

## Third-party software the unit installs or builds with (not in this repository)

These are downloaded or installed on each unit by `setup/unoq/install.sh` and `root.sh`, or come with the
Arduino UNO Q image. Each is used under its own license and is **not** covered by the PolyForm license.

| Component | How it is used | License |
|---|---|---|
| Piper (`piper-tts` 1.8.0) | text-to-speech server, its own process; not modified | GPL-3.0-or-later |
| onnxruntime | Piper's inference runtime | MIT |
| Piper voices `en_US-lessac-medium`, `en_US-lessac-low` | voice models, downloaded | see each voice's model card; check the dataset license before any commercial use |
| liblouis, python3-louis | braille translation (Debian packages) | LGPL-3.0-or-later |
| pygame | audio playback and the desktop front end (Debian package) | LGPL-2.1 |
| espeak-ng | offline speech fallback; Piper's phonemizer (Debian package) | GPL-3.0-or-later |
| Arduino Zephyr core; Arduino_RouterBridge, Arduino_RPClite, MsgPack, ArxContainer, ArxTypeTraits, DebugLog | compiled into the STM32 firmware binary on the unit (`bin/build-firmware`) | each library's own license; check them before distributing firmware **binaries** |
| Arduino App Lab, arduino-app-cli, arduino-cli, the UNO Q Debian image | the platform the unit runs on | Arduino's and Debian's licenses |

This table is a record, not legal advice. Have the licenses reviewed before any commercial release.
