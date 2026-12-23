# chord_braille — copyright and license notices

Required Notice: Copyright (c) 2026 Michael Kadie (https://github.com/mkadie/Chordasaurus)

## License

**The hardware is open source. The firmware is source-available and free for noncommercial use.**

| Part | What it covers | License |
|---|---|---|
| Hardware | `hw/`, `mech/`, `docs/PINMAP.md` and the BOM files: schematics, boards, gerbers, case, keys, drawings | [CERN-OHL-S-2.0](LICENSE-HARDWARE.txt) |
| Firmware and everything else | firmware, software, setup scripts, word lists, other documentation | [PolyForm Noncommercial 1.0.0](LICENSE.md) |

The third-party parts listed below keep their own licenses.

- **Hardware:** build it, change it, sell it. If you share or sell a changed version, share your design files under the
  same terms.
- **Firmware:** build it, fix it and modify it for free for noncommercial use: personal use, research, study, hobby
  projects, and use by charities, schools, public research, public safety or health organizations and government
  institutions. See the license for the exact terms.
- **You can't sell the firmware, or use it commercially, without talking to me.** A for-profit care facility needs to
  license the firmware or buy licensed devices. Ask at <main@tssfaa.com> or through <https://github.com/mkadie>.
- **Writing your own firmware is fine.** The pin map and schematics are here so you can.
- Anyone who passes on a copy of the PolyForm parts must pass on the license terms (or their URL) **and the Required
  Notice line above**.

Hardware notice: Copyright Michael Kadie 2026. This source describes Open Hardware and is licensed under the CERN-OHL-S v2.
You may redistribute and modify this source and make products using it under the terms of the CERN-OHL-S v2
(<https://ohwr.org/cern_ohl_s_v2.txt>). This source is distributed WITHOUT ANY EXPRESS OR IMPLIED WARRANTY, INCLUDING OF
MERCHANTABILITY, SATISFACTORY QUALITY AND FITNESS FOR A PARTICULAR PURPOSE. Please see the CERN-OHL-S v2 for applicable
conditions. Source location: <https://github.com/mkadie/Chordasaurus>

Both licenses start on 2026-12-19. Earlier copies of the hardware files were PolyForm Noncommercial.

## Third-party parts in this repository (their own licenses apply)

| File | Origin | License |
|---|---|---|
| `aac/predict/en_words.tsv` | Derived from the data of **wordfreq** by Robyn Speer (doi:10.5281/zenodo.7199437). Its sources include Google Books Ngrams, the Leeds Internet Corpus, Wikipedia, ParaCrawl, OPUS OpenSubtitles 2018 and the SUBTLEX lists by Marc Brysbaert et al. Details: `aac/predict/README.md` | **CC BY-SA 4.0** (<https://creativecommons.org/licenses/by-sa/4.0/>). Share-alike: changes to this file stay CC BY-SA |
| Library parts inside the `.sch` and `.brd` files in `hw/` | SamacSys (Component Search Engine), Autodesk/EAGLE, EasyEDA and microBuilder parts | Their owners' terms. microBuilder's are public domain, as stated in the files |
| The M3 self-tapping screw holes in the `mech/case/` panels | They follow Thomas Sanladerer's design (Made with Layers, <https://youtu.be/HgEEtk85rAY>). His thread cutter file is not included | His design, credited here |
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
