# Chordasaurus: Few Keys, Every Word, Whole Phrases (Hackster write-up)

**Status:** merged on 2026-12-13 with T-Rex's Hackster draft (project 82255f, private), for T-Rex to edit. This file
and the Hackster story now say the same thing, in the same order; change one, change the other. Contest: *Build the
Autodesk University 2027 Product* (Hackster), closes **20 Dec 2026, 11:59 PM PT**. Lines marked **TODO(T-Rex)** need
you. The applications list (What it does) is **generated from the code** by `bin/apps-list`; a test fails if it falls
behind, so do not edit it by hand.

---

## Title and elevator pitch (Hackster basics)

- **Title:** Chordasaurus: Few Keys, Every Word, Whole Phrases
- **Elevator pitch:** 18 keys and a knob that braille, chord-type into any computer, or speak aloud, with word and
  phrase prediction that finishes what you start.
- **Cover image:** in the Hackster draft (T-Rex).
- **Repository:** https://github.com/mkadie/Chordasaurus: the running software and firmware, the bring-up scripts and every design file
  (Fusion, STEP, 3MF, schematics, board files, BOM, PDFs).

## Things used in this project (Hackster components list)

**Hardware components** (one unit; the full list with every passive is the BOM,
[`hw/BOM-chord_braille-v2.xlsx`](https://github.com/mkadie/Chordasaurus/blob/main/hw/BOM-chord_braille-v2.xlsx)):

- Arduino UNO Q, 2 GB × 1
- Chordasaurus primary board × 1: rev3 as built on the units shown; rev4 is the quality-of-life revision going
  forward (knob lug holes, screen connector turned, centred 8-pin screen option)
- Chordasaurus bottom board, rev3 × 1
- Samtec FTSH-130 board-to-board plug, 2 × 30, 1.27 mm × 2
- 2.4" IPS LCD, 240 × 320, ST7789, 12-way FPC × 1
- E-Switch PTS526 tactile switch × 18 (10 top, 8 back)
- Rotary encoder with push switch, EC11 × 1
- Speaker, 23 mm, 8 Ω 1 W × 1; PAM8302A amplifier × 1
- DRV2605L haptic driver × 1, with its vibration motor (KOTL Z3OC1T8219731) × 1
- 3D-printed case: top panel, tub, screen bezel, 18 key caps and one support frame with board locators × 1 set
- M3 × 35 socket-head screws (self-tapping into the panel) × 4
- 5 V USB-C power supply (power bank or a computer's USB port), with its USB-C cable × 1
- For the first bring-up only: a USB-C hub, keyboard, mouse and monitor on the UNO Q; after that it is set up over
  the LAN or USB

**Software apps and online services:**

- The Chordasaurus software suite running on the UNO Q (talker, braille, chorded keyboard, firmware): https://github.com/mkadie/Chordasaurus
- Autodesk Fusion: the boards (Fusion Electronics) and the printed case
- Arduino App Lab and `arduino-app-cli` on the UNO Q

**Hand tools and fabrication machines:**

- Soldering iron (the board-to-board plugs and headers)
- PCBWay 3D printing service (the case and keys)
- CadQuery: used to model the printed case

## Why I built it

**Assistive devices are our passion.** What started as a helpful hobby is growing quickly, to the point where we
legitimately need to run a clinical trial of our technology, publish academic papers, and find other sources of
funding. Until now we have built devices and given them away: one person, one device, and then the spares go too.
This one is where we get serious. We are entering against very talented people as much for the recognition that will
help us grow as for the prize.

Braille devices are expensive because of the output side, not the input side. A braille keyboard is six to eight
switches; a refreshable braille display needs a precise mechanism for every cell. Small markets keep the price high,
and the high price keeps the market small.

I wanted to break that loop from the input side. Chorded typing is fast once learned, and it is useful to far more
people than braille readers: blind and low-vision users, non-speaking people who need a talker, and anyone who wants
fast one-hand text entry. If one device serves all of them, more units get built, and the cost per unit comes down.

This goes back to my 1995 graduate thesis, a talker I built for two non-verbal people. Chordasaurus is the same idea
with 30 years of better parts: a few keys, every word, and whole phrases.

**Why this device, for AU 2027:**
- **It is a braille device, and braille is something we want in our ecosystem** of assistive devices.
- **Braille leads to chording,** and chording is great for our communication work and our research. *Chording* means
  pressing several keys at once to make one thing, the way a chord on a piano is several notes at once: six keys
  pressed together make one braille cell, and the same idea lets a few keys make a whole word or phrase.
- **It is interesting and meaningful at an engineering-focused conference.** AU is a room full of people who design
  and build things; this is a device they can pick up, try and take apart.
- **It is very good for cyberdeck explorations** (portable, hand-built computers): a pocket keyboard, screen, speaker
  and Linux computer that works with no network.

The AU 2027 brief asks for a handheld that fits in carry-on luggage and stays useful after the conference. Plug
Chordasaurus into a laptop and it is a keyboard. Hold it on its own and it talks.

## What it does

Chordasaurus is a hand-held box with 18 keys, a knob, a screen, a speaker and a vibration motor, built around an
Arduino UNO Q. Your fingers sit on eight keys on the back and your thumbs on ten keys on the front. Every menu is
spoken, so the screen is optional. Everything works with **no network at all**: with hundreds of these in one hall,
WiFi and Bluetooth would be crowded, so everything that matters runs on the device and over a USB cable.

- **Chord input.** Press several keys at once to say a whole word or phrase, which is much faster than one letter at
  a time: a brain dump at the speed of your hands. Plugged into a computer by USB, it types.
- **Perkins braille with word and phrase prediction.** Six dot keys plus space, in the standard Perkins layout.
  Everything pressed between the first key down and the last key up is one chord. liblouis translates the line (UEB).
  As you type, the device offers words and phrases that finish what you started, speaks them, and one chord accepts.
- **Text to speech, tuned in software and hardware.** An offline neural voice (Piper) runs on the board, with a
  correction filter built from measuring the speaker in its case.
- **Provisions for visually impaired users.** Visually impaired mode is on by default: every menu, key and choice is
  spoken, braille is typed Perkins-style, and haptics confirm presses. The screen is a mirror, never the only copy.
- **AAC.** A word tree of about 2,800 words and phrase lists for someone who cannot speak. Tap a key to open a
  category, or hold a chord to jump straight to a word.
- **A notebook and an information store and exchange** for the conference floor: notes typed by chords, and a "Who I
  am" card you choose to share with another unit. *Who I am is built; Notes and Exchange are in the menu and not built
  yet.*
- **A link to a word-search game,** *It's Categorically Obvious*, so you can test and configure the device while
  playing. If you allow it, play also collects data to make assistive devices easier and faster to use. *The game's
  word menus import onto the device today; the play link and the opt-in data sharing are designed, not built.*

The device has many input schemes, but they serve three uses. Every app in the code says which use it serves, and
this list is generated from that:

<!-- apps-list:begin -->
<!-- Generated by bin/apps-list from aac/app/apps.py. Do not edit between these lines. -->

**1. Chorded input, for demonstration at an event**

- **Chords classic**: held key sequences pick from a phrase library, about 400 phrases within three presses
- **Chords ordered**: one press per level picks 1 of 8; the device names the choices; thumbs speak or add
- **Notes *(not built yet)***: a notebook typed by chords, for the conference floor
- **Exchange *(not built yet)***: store what you want to share (Who I am) and exchange it with another unit
- **USB keyboard**: plugged into a computer, the device types into it (Braille keys, Perkins style; Chords, the Talk categories; Spell it keys)

**2. Braille with text to speech, for visually impaired users**

- **Perkins**: a Perkins braille keyboard: UEB grade 2 from six keys; in visually impaired mode every word is read back
  - **Perkins with words**: grade 1, the most likely word spoken after every letter; the right thumb accepts it
  - **Perkins with phrases**: after an accepted word, the best phrase that continues the line is spoken

**3. AAC: a voice for people who cannot speak**

- **Talk**: the word tree on 8 keys: tap to open a category, hold a chord to jump straight to a word, Spell it for the rest
  - **ASL test**: words picked in ASL order; the English sentence they make is spoken
  - **Test Hardware App**: the library talker as first built: compose, browse, braille mode
- **Phrases**: whole sentences said at once: one key for “Yes.”, two or three for the rest

<!-- apps-list:end -->

Press the knob to open the spoken menu; turn it to move. A press with no turn flips the screen 180 degrees between
desk and hand-held grip.

**Use video:** https://youtu.be/RYt4QuFraj4 (embedded in the Hackster story here).

**Build video:** https://www.youtube.com/watch?v=NC1ijwIueTs (embedded in the Hackster story here).

## How it works

Two custom boards stack around a flipped UNO Q. The primary board plugs into the UNO Q's JMISC and JMEDIA connectors
through two Samtec plugs and carries the 2-inch 240 × 320 ribbon screen, the ten top keys, the knob, the PAM8302A
amplifier and 23 mm speaker, and the DRV2605L haptic driver. The bottom board sits on the UNO Q's shield headers and
carries the eight recessed back keys. A printed case in four parts holds it all, with 18 printed key caps.

The UNO Q has two brains, and each does what it is good at. The STM32 reads the keys and the knob, drives the
vibration motor, and draws the screen; it is alive within a second of power. No hardware SPI reaches the JMISC pins,
so the screen is bit-banged. The Linux side (Qualcomm QRB2210) runs Piper speech, liblouis, word and phrase
prediction, the spoken menus, the USB keyboard and a per-day event log for tuning. The two talk over the UNO Q's
Bridge.

Word prediction ranks about 10,200 English words by how common they are and by your own use, and it learns a new word
after you use it twice. Phrase prediction offers phrases whose words start with what you have typed, with your own
saved phrases first. Every prompt word is cached as speech ahead of time, so a prompt never waits for Piper.

The phrase library is a set of trees in which no word is reused on a path: a high-school vocabulary of 1,790 words,
a math list of 180, everyday adult phrases, and an AU 2027 shelf of 106 phrases for the conference itself. Every entry
has a screen label, a spoken form and a written form. The menus are built from readable outlines and are moving to
the open AAC standard (Open Board Format), so other AAC apps and therapists can read them.

## Design decisions

- **Grip.** Fingers on the back, thumbs on the front. The front keys work on a desk; the recessed back keys work in
  the hand. Thumbs are space, and the outer keys are backspace and enter.
- **Back key position, chosen by printing.** I printed two layouts, a straight column and one that follows the finger
  wrap from ANSUR II hand data, and compared them by feel. The finger-wrap layout won.
- **Key caps that say what they do.** In a first-run tutorial held in the hand, people's fingers showed that both
  sides of the key map were mirrored. We fixed the firmware, relabelled every key cap to say what the key does, and a
  test now keeps the caps and the firmware in step.
- **Usable before speech is ready.** The STM32 starts the keys, haptics and status screen about 1 second after
  power-on. I cut the time to speech from about 68 seconds to about 34.
- **Power.** v1 runs on external 5 V USB. Lithium batteries that travel on aircraft, plus the timeline and shipping
  risk, would have been both a distraction and a likely gotcha. The board keeps a footprint for a v2 power path.
- **Supply resilience.** The firmware drives two screen types, and the haptic driver has second sources on LCSC with
  TI direct as a backup.

## Designed in Fusion

I use Fusion almost daily for electronics and 3D plastic design. On this project I used it for both: the circuit
boards in Fusion Electronics (rev4 routed by hand in Fusion) and the printed case, with Claude helping after I gave it
access to my previous designs. It has let me do this work at a rate I never imagined, which also means I have eaten my
toy budget; a free Fusion licence would let the work continue.

- **The case:** every printed variant (panels, five key sets) is a component in one design, switched by configuration
  ([`mech/case/fusion/chord_braille_variants.f3d`](https://github.com/mkadie/Chordasaurus/blob/main/mech/case/fusion/chord_braille_variants.f3d)). The contest design,
  [`mech/case/fusion/chord_braille_candidate.f3d`](https://github.com/mkadie/Chordasaurus/blob/main/mech/case/fusion/chord_braille_candidate.f3d),
  has the case, the 18 PCBWay keys and the boards as reference blocks, each its own component.
- **The boards:** Fusion Electronics, with part libraries for the UNO Q connectors and both screens.
- **Exploded-view animation,** made in Fusion's Animation workspace, from assembled to exploded:
  https://youtu.be/JqtC0BCRixw

![The case in Fusion](photos/fusion-design.png)
*The case in Fusion: the contest top panel with braille key caps, the screen bezel and the knob.*

![The contest design in Fusion](photos/fusion-window.png)
*The contest design in Fusion ([`chord_braille_candidate.f3d`](https://github.com/mkadie/Chordasaurus/blob/main/mech/case/fusion/chord_braille_candidate.f3d)).*

## Developed on Arduino boards, tuned by microphone and camera

All development was done on an Arduino UNO Q or a Ventuno Q. An ARM host is a better fit for ARM embedded work, not by
a lot but by enough, and the Ventuno is small and cost me about $300.

A device for people who may not see its screen has to sound right, and its screen has to stay right for the people
helping them. So the bench measures what actually comes out: the development computer presses the device's keys from
software, two USB microphones listen from two positions, and a 4K webcam above the bench photographs the screen. The
final call is still made by ear.

![Two microphones and the webcam aimed at the device](photos/bench-mics-and-camera.jpg)
*The RØDE VideoMic NTG in front, a USB condenser mic on the boom arm, and the 4K webcam above, looking down at the
screen.*

- **Speaker response.** 64 log sweeps showed the 23 mm speaker has nothing below 300 Hz and a strong peak at 2 kHz.
  The chain measured linear within 1 dB, so one inverse filter, with boost capped at +8 dB, flattens it. Measured
  again inside the case, the case-specific filter brings the response from a 36 dB spread to 9 dB.
- **Clip point.** Clipping starts about 13 dB below full scale, and Piper peaks at full scale, so more loudness needs
  a peak limiter, not more gain.
- **Words the voice gets wrong.** The voice said "cool" for "school". A hiss measure showed that any word starting
  with s plus p, t or k lost its "s". Speech-only respellings fixed it, and the screen still shows the real word.
- **Fault finding.** When a unit went silent, board swaps checked by microphone showed which primary board was at
  fault.
- **The screen.** The camera measured image sticking on the ribbon panel: five minutes of a static picture cost 64% of
  the contrast. So the screen sleeps when idle and rests on a lit black frame that re-aligns it.
- **Negative results are written down too:** one boot in eight had no sound card; the player had never applied the
  voice filter; opening a second audio stream wedges the audio DSP.
- **Details in the repository:** [`autotuning.md`](https://github.com/mkadie/Chordasaurus/blob/main/autotuning.md) (the speaker), [`LCD_Mayham.md`](https://github.com/mkadie/Chordasaurus/blob/main/LCD_Mayham.md) (the screen),
  [`RESULTS.md`](https://github.com/mkadie/Chordasaurus/blob/main/RESULTS.md) (all results, negative ones included).

**Autotuning video:** https://www.youtube.com/watch?v=UvHst8E4qbw (embedded in the Hackster story here).

## Build it yourself

On Hackster each step starts "Step N:".

1. **Order the boards.** The JLCPCB pack for both rev3 boards (Gerbers, BOM, pick-and-place) is in
   [`hw/as-built/rev3/jlc`](https://github.com/mkadie/Chordasaurus/tree/main/hw/as-built/rev3/jlc). The Samtec plugs (J1) are left off the assembly order. The rev3 knob (ENC1) lug holes were
   too small, so we had to cut the lugs off. Rev4 ([`hw/rev4-wip`](https://github.com/mkadie/Chordasaurus/tree/main/hw/rev4-wip)) makes one fix and two quality-of-life changes so the
   screen sits centred: it enlarges those holes, turns the screen's ribbon connector around, and adds a centred
   through-hole option for a common 8-pin screen.
2. **Solder.** Hand-solder the two Samtec FTSH-130 plugs on the underside of the primary board, and the UNO R3 headers
   on the bottom board.
3. **Order the enclosure.** Upload [`mech/case/release/pcbway_upload_cabled_contest`](https://github.com/mkadie/Chordasaurus/tree/main/mech/case/release/pcbway_upload_cabled_contest) to PCBWay: the panel, tub and
   bezel STEPs and the 18 key STEPs (labels from user testing), printed by PCBWay's 3D printing service. The same folder has the support frame with board locators
   ([`SupportFrameWLocators.step`](https://github.com/mkadie/Chordasaurus/blob/main/mech/case/release/pcbway_upload_cabled_contest/SupportFrameWLocators.step)),
   which replaces the earlier spacer frame and tube spacers.
4. **Fit the keys.** Each key cap is named for its switch number. Press SW1 to SW10 into the top panel and SW11 to
   SW18 into the tub until their anchors bottom out.
5. **Stack the boards.** UNO Q onto the primary's Samtec plugs, the support frame between the primary and bottom
   boards (its locators hold both boards in place), then the bottom board onto the UNO Q's shield headers.
6. **Close it up.** Lower the stack into the tub with the USB-C in its slot. Put the panel on and drive the four
   M3 × 35 screws in from the back; they cut their own thread. Connect the screen, fold it onto its seats, and press in
   the bezel. On a rev3 primary board the screen needs a ribbon cable extender to reach its connector; on rev4 it plugs
   straight in.
7. **Load the software.** [`Software_Bringup.md`](https://github.com/mkadie/Chordasaurus/blob/main/Software_Bringup.md) takes a new UNO Q to a working talker in 11 steps: Arduino's setup,
   SSH, the code from GitHub (https://github.com/mkadie/Chordasaurus), two setup scripts, build and flash the firmware on the board, set the app as the boot
   default, pick the screen type, and fill the speech cache.
8. **Check it.** All 18 keys click and return, the knob turns and clicks, and the Test Hardware app passes.

Files: the BOM for one unit is [`hw/BOM-chord_braille-v2.xlsx`](https://github.com/mkadie/Chordasaurus/blob/main/hw/BOM-chord_braille-v2.xlsx) (and
[`.csv`](https://github.com/mkadie/Chordasaurus/blob/main/hw/BOM-chord_braille-v2.csv)); schematics (PDF) are
[`primary-rev4.pdf`](https://github.com/mkadie/Chordasaurus/blob/main/hw/schematics/primary-rev4.pdf),
[`primary-rev3-as-built.pdf`](https://github.com/mkadie/Chordasaurus/blob/main/hw/schematics/primary-rev3-as-built.pdf) and
[`bottom-rev3.pdf`](https://github.com/mkadie/Chordasaurus/blob/main/hw/schematics/bottom-rev3.pdf); assembly is [`mech/case/ASSEMBLY.pdf`](https://github.com/mkadie/Chordasaurus/blob/main/mech/case/ASSEMBLY.pdf); the
pin map is [`docs/PINMAP.md`](https://github.com/mkadie/Chordasaurus/blob/main/docs/PINMAP.md).

## Where it stands, and honest limits

- **Units:** 4 of the 5 from the PCB run are built (rev3 boards, printed case). Once the fifth is done, 4 of the 5 go
  to local people who will try them and help improve them for special-needs use.
- **Working:** keys, knob, haptics and screen (key map firmware 0.3.9, screen layout 0.4.0); offline speech; Talk,
  Phrases and Spell it, with hybrid tap-or-chord input in Talk; Perkins braille with word and phrase prediction; the
  USB keyboard.
- **Not built yet:** Notes and Exchange (in the menu); the game's play link and opt-in data (designed; importing the
  game's word menus works).
- **rev4 board:** routed in Fusion, checked by script, not ordered.
- **Tests:** 337 automated tests pass with no hardware attached.
- **Speed:** keys, haptics and screen alive about 1 second after power-on, speech about 34 seconds.
- **Limits:** flattening this speaker costs loudness, and the two microphone positions disagree by 10 to 13 dB at
  2 kHz, so there is no single "true" response for a speaker this directional. English only for now (UEB braille and
  an English voice). Bluetooth keyboard mode and an internal battery are designed for, not built. One tester so
  far on the back-key feel; more, especially braille users, would make it stronger.
  **TODO(T-Rex):** that tester count is from October; update it if more people have tried it.

The printed plastics are working better than expected, and the software does more than we had planned. Building it
has also fed many quality-of-life and speed-of-use upgrades back from our other open-source assistive devices.

## Built for 750 units at AU 2027

- **No refreshable cells.** Speech and the screen do the checking a braille display would do, so the most expensive
  part of a braille device is simply not there.
- **More users per design.** The same unit is a braille keyboard, a talker for non-speaking users, and a fast chord
  keyboard for sighted users. A bigger market spreads the tooling and board costs over more units.
- **Prediction lowers the learning curve.** New users get whole words and phrases from a few chords, so they are
  useful on day one instead of after weeks of practice.
- **Built for production.** Two-layer boards, LCSC parts with second sources, a printed or moulded shell, and USB power
  with no lithium shipping burden.
- **Published.** Schematics, code and CAD are public so others can build, adapt and drive the cost down further.

## What's next

- **A clinical trial** of the device: we are going to suggest it for the trial we are working on.
- **Academic papers** from the measurements and the vocabulary research.
- **Funding** beyond our own pocket, so that one-person-one-device can become more people.
- **Expression:** the same press that chooses the words should choose how they are said, starting with how long a key is
  held ([`docs/EXPRESSION.md`](https://github.com/mkadie/Chordasaurus/blob/main/docs/EXPRESSION.md)). An upcoming
  project, `capture_emotion`, takes the idea to people who can't use ten keys.
- **Rev5:** the speaker and the knob swap places so the knob is within thumb reach.

## Files and links

- **Repository:** https://github.com/mkadie/Chordasaurus: the running software ([`aac`](https://github.com/mkadie/Chordasaurus/tree/main/aac), [`app`](https://github.com/mkadie/Chordasaurus/tree/main/app)), the firmware
  ([`firmware/chord-braille`](https://github.com/mkadie/Chordasaurus/tree/main/firmware/chord-braille)), the bring-up ([`Software_Bringup.md`](https://github.com/mkadie/Chordasaurus/blob/main/Software_Bringup.md), [`setup/unoq`](https://github.com/mkadie/Chordasaurus/tree/main/setup/unoq)) and every design
  file. [`FILES.md`](https://github.com/mkadie/Chordasaurus/blob/main/FILES.md) maps where each file is.
- **Videos:** Chordasaurus playlist on YouTube (linked in the Hackster story).
- **Photos:** Chordasaurus photo album: <https://photos.app.goo.gl/5TufGKTJtt29DNqZ9>
- **License:** the hardware is open source (CERN-OHL-S-2.0). The firmware is free for noncommercial use (PolyForm Noncommercial 1.0.0). Third-party parts keep their own licenses ([`NOTICE.md`](https://github.com/mkadie/Chordasaurus/blob/main/NOTICE.md)).
- **Credit:** the case's M3 self-tapping screw holes follow Thomas Sanladerer's work at Made with Layers:
  https://www.youtube.com/@MadeWithLayers

## Hackster attachments

- **Code:** "Chordasaurus software, firmware and design files", linked to https://github.com/mkadie/Chordasaurus (the
  old chord_braille link was removed on 13 Dec).
- **Schematics:** primary board schematic and layout, rev4; bottom board schematic and layout, rev3 (unchanged in
  rev4). All EAGLE-format files from Fusion.
- **CAD:** [`mech/case/fusion/chord_braille_candidate.f3d`](https://github.com/mkadie/Chordasaurus/blob/main/mech/case/fusion/chord_braille_candidate.f3d) (the contest asks for the Fusion design file).

## Submission checklist (delete before publishing)

- [x] Cover image: in the Hackster draft (T-Rex).
- [x] Build video: in the Hackster draft (T-Rex).
- [x] Merge this file with the Hackster draft (13 Dec).
- [x] Code repository public (Chordasaurus, 12 Dec), and the Hackster code link points at it.
- [x] Exploded-view animation from Fusion: https://youtu.be/JqtC0BCRixw.
- [x] Bench photos (§ Developed on Arduino boards).
- [x] Use video: https://youtu.be/RYt4QuFraj4.
- [ ] Fusion `.f3d` in the Hackster CAD section: `mech/case/fusion/chord_braille_candidate.f3d`.
- [ ] Fusion and bench photos uploaded into the Hackster story.
- [ ] PCBWay enclosure linked.
- [ ] Schematics as PDF on the page too: `hw/schematics/*.pdf` (or Fusion's own PDF export).
- [ ] Components list checked against `hw/BOM-chord_braille-v2.csv`.
- [ ] Register for the contest and submit by 20 Dec, 11:59 PM PT (T-Rex).
