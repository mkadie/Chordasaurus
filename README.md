# Chordasaurus

**A hand-held chord keyboard that talks.** You press several keys at once (a chord) to type a letter, a word or a
whole phrase, and it speaks what you type out loud. It is built for people who read braille, for people who cannot
speak, and for anyone who wants to get their thoughts out fast. It runs on an Arduino UNO Q and needs no network.

[![Exploded view of the case in Autodesk Fusion](docs/photos/fusion-design.png)](https://youtu.be/JqtC0BCRixw)

*The case in Autodesk Fusion. Click for the exploded-view animation.*

## What it does

- **Chorded typing:** braille-style chords, faster than one key at a time.
- **Braille with speech** for blind and visually impaired users: every word is read back.
- **AAC** (augmentative and alternative communication): a voice for people who cannot speak, with word and phrase
  menus.
- **Speech on the device itself**, tuned for its small speaker, with no internet needed.

The full list of apps is in [`docs/HACKSTER.md`](docs/HACKSTER.md) (§4).

## The hardware

18 keys (10 on top, 8 on the back for the fingers when you hold it in both hands), a knob, a screen, a speaker and
haptics, on two custom boards around an Arduino UNO Q, in a 3D-printed case. Every key is labelled in print and in
raised braille; [`docs/KEY-LABELS.md`](docs/KEY-LABELS.md) explains the labels and how user testing changed them.

## Start here

| | |
|---|---|
| The contest write-up | [`docs/HACKSTER.md`](docs/HACKSTER.md) |
| Fusion design | [`mech/case/fusion/chord_braille_candidate.f3d`](mech/case/fusion/chord_braille_candidate.f3d), steps in [`docs/FUSION-CANDIDATE.md`](docs/FUSION-CANDIDATE.md) |
| Schematics and BOM | [`hw/schematics/`](hw/schematics/), [`hw/BOM-chord_braille-v2.xlsx`](hw/BOM-chord_braille-v2.xlsx) |
| Assembly and key labels | [`mech/case/ASSEMBLY.md`](mech/case/ASSEMBLY.md), [`docs/KEY-LABELS.md`](docs/KEY-LABELS.md) |
| Printed parts | [`mech/case/release/`](mech/case/release/) (STEP and 3MF, the PCBWay set) |
| Write-ups | [`LCD_Mayham.md`](LCD_Mayham.md) (screens), [`autotuning.md`](autotuning.md) (sound and picture testing) |
| Videos and photos | [Chordasaurus on YouTube](https://www.youtube.com/playlist?list=PLUwFmgm2PZjk) · [photo album](https://photos.app.goo.gl/5TufGKTJtt29DNqZ9) |

## Who we are

Assistive devices are our passion. We build them and give them away, one person, one device. The software was
written with the help of Claude (Anthropic), which shows in the commit trailers.

**What is here:** the results: the Fusion design, the printed-part files, schematics, board files, BOM, the
write-ups and photos. **What is not:** the software, firmware, generator scripts and lab notes stay in our private
development repository, which this one is published from. Docs that mention a script or a code path refer to
that repository.

## Credits

The case's M3 self-tapping screw holes follow Thomas Sanladerer's work at Made with Layers:
<https://www.youtube.com/@MadeWithLayers> (the self-tapping holes: <https://youtu.be/HgEEtk85rAY>). His thread cutter
file is his design and is not included here; see [`mech/case/README.md`](mech/case/README.md).

## License

[PolyForm Noncommercial 1.0.0](LICENSE.md): free for non-commercial use. See [`NOTICE.md`](NOTICE.md) for
third-party parts.
