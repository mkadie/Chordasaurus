# Chordasaurus

**A hand-held chord keyboard that talks.** You press several keys at once (a chord) to type a letter, a word or a
whole phrase, and it speaks what you type out loud. It is built for people who read braille, for people who cannot
speak, and for anyone who wants to get their thoughts out fast. It runs on an Arduino UNO Q and needs no network.

## Licensing

The hardware (schematics, boards, case, keys, BOM) is open source under [CERN-OHL-S-2.0](LICENSE-HARDWARE.txt).
The firmware and software are not open source: they are free for noncommercial use under
[PolyForm Noncommercial 1.0.0](LICENSE.md). [NOTICE.md](NOTICE.md) lists each folder and the third-party parts.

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
| Setting up a unit | [`Software_Bringup.md`](Software_Bringup.md), then [`setup/unoq/install.sh`](setup/unoq/install.sh) on the board |
| The software | [`aac/`](aac/) (the talker, on the Linux side), [`app/`](app/) (the Arduino App), [`firmware/`](firmware/) (the keys, knob and screen, on the MCU), [`bin/`](bin/) (board checks and flashing) |
| Write-ups | [`LCD_Mayham.md`](LCD_Mayham.md) (screens), [`autotuning.md`](autotuning.md) (sound and picture testing) |
| Videos and photos | [Chordasaurus on YouTube](https://www.youtube.com/playlist?list=PLUwFmgm2PZjk) · [photo album](https://photos.app.goo.gl/5TufGKTJtt29DNqZ9) |

## What's next

A chord chooses *what* to say. We want the same press to choose *how* to say it:
[`docs/EXPRESSION.md`](docs/EXPRESSION.md). For people who can't use ten keys, an upcoming project, `capture_emotion`,
will read timing, force, posture or face, taught by the person using it. It isn't public yet; the link will go here.

## Who we are

Assistive devices are our passion. We build them and give them away, one person, one device. The software was
written with the help of Claude (Anthropic), which shows in the commit trailers.

That didn't start from a blank prompt. I gave Claude my personal Python library and told it my coding standards, including
what I wanted to improve on, and that became the basis of how we work. The longer story is in the
[T-Rex Talker history](https://github.com/mkadie/T-Rex_Talker/blob/main/HISTORY.md#how-i-work-with-ai).

**What is here:** everything to build and run one: the full running software and firmware, the bring-up scripts,
the final design files (Fusion, STEP, 3MF, schematics, board files, gerbers, PDFs, BOM), the docs and photos. The
tests of the software run with no hardware attached: `pytest tests/ -q`. **What is not:** the scripts that
generated the design files and some docs (the CAD, schematic and BOM generators, measurement scripts) stay in our
private development repository, which this one is published from; docs that mention them refer to that repository.

## Credits

The case's M3 self-tapping screw holes follow Thomas Sanladerer's work at Made with Layers:
<https://www.youtube.com/@MadeWithLayers> (the self-tapping holes: <https://youtu.be/HgEEtk85rAY>). His thread cutter
file is his design and is not included here; see [`mech/case/README.md`](mech/case/README.md).

## License

**The hardware is open source. The firmware is source-available and free for noncommercial use.**

- **Hardware** (schematics, boards, case, keys): [CERN-OHL-S-2.0](LICENSE-HARDWARE.txt). Build it, change it, sell it, and
  share your changes under the same terms.
- **Firmware and software:** [PolyForm Noncommercial 1.0.0](LICENSE.md). Build it, fix it and modify it. You can't sell it,
  or use it commercially, without talking to me. A for-profit care facility needs to license the firmware or buy licensed
  devices: <main@tssfaa.com>.

See [`NOTICE.md`](NOTICE.md) for the details and third-party parts.
