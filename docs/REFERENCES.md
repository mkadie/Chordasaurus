# References for the chord_braille write-up

Compiled 2026-11-19 by web search + fetch. Every URL below was either fetched
(page or PDF read) or returned verbatim by a search listing. Entries marked
**(not opened; from search listing)** were *not* read; their one-line summary
comes from the search engine's snippet or from a citing work and should be
checked before being quoted. Section 4 and 6 items with local PDFs were read
with `pdftotext`.

## How to cite in the write-up

- **Label every number with its source.** "p95 keypress-to-click 38 ms (ours,
  RESULTS 2026-11-18, N=400, governor=performance)" — not "38 ms".
- **Never quote a developer figure against a population figure.** Our own
  timings are one person, one unit, one bench. Deber et al.'s 11 ms JND is a
  population mean from 12 participants on a touch table. They can sit in the
  same paragraph; they cannot be compared as if measured the same way.
- **State what the cited study actually measured.** Most latency literature is
  touch/stylus/visual; none of it is a braille chord keyboard with audio and
  haptic feedback. Say "the closest published analogue is…" rather than
  "research shows…".
- **Standards: cite the clause, not the standard.** "EN 301 549 V4.1.0 draft,
  clause 4.2.1" is checkable; "EN 301 549 compliant" is a claim we cannot
  make without a conformance assessment.
- **Datasheet values go with the revision.** ST7789V v1.3 (2014/03); DRV2605L
  SLOS854D (rev. March 2018). Other revisions differ (see PAM8302A note).
- **Mark the "(not opened)" items** as such if they are quoted, or open them
  first.

---

## 1. Braille input and chording

**Perkins Brailler — key layout.** Duxbury Systems, DBT documentation
(undated). <https://duxburysystems.com/documentation/dbt12.7/Content/POPUPS/Perkins_Brailler.htm>
States that from left to right the keys produce dots 3, 2, 1, Space, 4, 5, 6.
Supports: our 6-dot key assignment and the "left hand = dots 1–3, right hand =
dots 4–6" convention.

**Perkins Brailler — origin.** Wikipedia, "Perkins Brailler" (fetched 2026-11-19).
<https://en.wikipedia.org/wiki/Perkins_Brailler>
Designed by David Abraham at Perkins School for the Blind, first sold 1951;
left index finger = dot 1. Supports: the historical lineage of the key layout.
(Secondary; Paths to Literacy history PDF is a primary-leaning alternative,
not opened: <https://www.pathstoliteracy.org/wp-content/uploads/2022/06/perkins_brailler_history.pdf>.)

**Eight-dot Braille — BANA position statement.** Judy Dixon, Braille Authority
of North America, adopted September 2007. <https://www.brailleauthority.org/eightdot/eightdot.pdf>
Eight-dot cell numbered 1,2,3,7 down the left and 4,5,6,8 down the right; 255
combinations vs 63; "still no accepted standard for eight-dot braille in the
United States". Supports: our dot-7/dot-8 keys and the decision not to claim a
standard 8-dot code.

**Refreshable braille display with dot-7/dot-8 keys.** HumanWare, *Brailliant
BI 40X Getting Started Guide* (2021–2024). **(not opened; from search listing)**
<https://cdn.shopify.com/s/files/1/1192/0390/files/BI_40X_EN-Getting_Started_Guide.pdf>
Six braille-input keys plus Backspace labelled Dot 7, Enter labelled Dot 8, two
space keys. Supports: our 8-key + thumbs layout being the industry norm for
braille-keyboard input.

**Refreshable braille display — dot 7/8 placement varies.** APH, *Refreshabraille
18 User's Guide*. **(not opened; from search listing)** <https://tech.aph.org/rbd_doc.htm>
Dot 7/8 keys are pressed with pinkies on some displays and thumbs on narrow
ones. Supports: our choice to make thumb/pinky assignment configurable rather
than fixed.

**Unified English Braille — the code standard.** International Council on
English Braille, *The Rules of Unified English Braille*, 3rd ed., 2024 (ed.
Matthew Horspool). <https://iceb.org/ueb.html> → PDF
<https://iceb.org/wp-content/uploads/2025/10/Rules-of-Unified-English-Braille-2024.pdf>
Definitive UEB rulebook, free download. Supports: UEB as the target code for
text output and the reason we do not hand-roll contraction tables.

**liblouis — braille translation library.** liblouis project, GitHub
(fetched 2026-11-19). <https://github.com/liblouis/liblouis>
"Open-source braille translator and back-translator"; LGPL-2.1 (tools
GPL-3.0); translation tables live in `tables/`. Supports: taking braille
translation from an established source (CLAUDE.md convention).

**Plover / Open Steno Project — chorded stenography.** openstenoproject, GitHub
(fetched 2026-11-19). <https://github.com/openstenoproject/plover>
"Open source stenotype engine", GPL-2.0+, claims "up to 200 WPM and beyond".
Supports: prior art for software-decoded chords on commodity hardware and for
the chord-release decoding model.

**Twiddler — one-handed chording, learning curve.** Lyons, Starner, Plaisted,
Fusia, Lyons, Drew, Looney, "Twiddler Typing: One-Handed Chording Text Entry
for Mobile Phones", CHI 2004. <https://wearables.cc.gatech.edu/publications/twiddler-chi04-abstract.html>
Ten novices over 20 sessions: chording overtook multi-tap by session 8 and was
still improving at session 20; an expert averaged ~60 wpm. Supports: chording
is learnable and rewards practice; a longitudinal, not one-shot, evaluation.

**Twiddler and BAT — practitioner comparison.** MIT Media Lab wearables group,
"Keyboards" page. <https://www.media.mit.edu/wearables/lizzy/keyboards.html>
Twiddler (HandyKey) ~50 wpm for one experienced user; BAT by Infogrip.
Supports: order-of-magnitude expectation for chord typing speed (single user,
not a population figure).

**BAT chord keyboard — braille-based chords.** NASA Spinoff, "Information
Technology" (Infogrip / Stennis Space Center). <https://spinoff.nasa.gov/node/9947>
Chordic one-handed keyboard "learned in about an hour". Seven keys (four
finger, three thumb) and "chord system is based on Braille" per Deskthority
**(not opened; from search listing)** <https://deskthority.net/wiki/Infogrip_BAT_Personal_Keyboard>.
Supports: precedent for braille-derived chords on a general-purpose keyboard.

**Microwriter — handheld chord word processor.** Wikipedia, "Microwriter"
(fetched 2026-11-19). <https://en.wikipedia.org/wiki/Microwriter>
Cy Endfield and Chris Rainey; demonstrated 1978, sold early 1980s; five finger
keys + thumb mode key, letter-shape mnemonics. Supports: hand-held chording
with mnemonic chords has 45 years of precedent.

**Twiddler3 — current commercial chord keyboard.** Tek Gear, keyboards page.
**(not opened; from search listing)** <https://www.tekgear.com/keyboards.html>
Twiddler3: 16 keys, Bluetooth. Supports: contrast with our wired-only
requirement.

## 2. AAC devices and phrase selection

**What AAC is.** ASHA Practice Portal, "Augmentative and Alternative
Communication (AAC)". <https://www.asha.org/practice-portal/professional-issues/augmentative-and-alternative-communication/>
Defines AAC as practice that "supplements or compensates for impairments in
speech-language production and/or comprehension"; names "rate enhancement
techniques such as word or phrase prediction" and stored-message banking.
Supports: our device is an aided, high-tech AAC device; phrase retrieval is a
recognised rate-enhancement strategy.

**AAC textbook.** Beukelman & Light, *Augmentative & Alternative
Communication: Supporting Children and Adults with Complex Communication
Needs*, 5th ed., Brookes, 2020, ISBN 978-1-68125-303-9. **(not opened; from
search listing)** <https://products.brookespublishing.com/Augmentative-and-Alternative-Communication-P1194.aspx>
Standard text; chapters on vocabulary selection and AAC systems. Supports:
general AAC terminology (core vs fringe vocabulary, message selection).

**Access to AAC — conceptual framework.** Higginbotham, Shane, Russell, Caves,
"Access to AAC: Present, past, and future", *AAC* 23(3):243–257, 2007,
doi:10.1080/07434610701571058. <https://researchconnect.buffalo.edu/en/publications/access-to-aac-present-past-and-future/>
Access is more than operating a device: interface, physical, cognitive and
social factors. Supports: framing latency and chord learnability as access
issues, not polish.

**Word prediction vs communication rate.** Trnka, McCaw, Yarrington, McCoy,
"Word Prediction and Communication Rate in AAC", IASTED Telehealth/AT 2008.
<https://www.eecis.udel.edu/~mccoy/publications/2008/trnka08at.pdf>
Keystroke savings do not automatically become rate gains because of scanning
overhead; an advanced predictor gave +58.6% rate in simulation. Supports: our
decision to measure selection *time*, not keystrokes saved, for the phrase
tree.

**Core vocabulary.** Banajee, DiCarlo & Stricklin, "Core vocabulary
determination for toddlers", *AAC* 19:67–73, 2003,
doi:10.1080/0743461031000112034. **(not opened; from search listing)**
Reference-list URL: <https://informahealthcare.com/doi/ref/10.1080/07434618.2016.1216596>
Small set of high-frequency words (pronouns, verbs, descriptors; no specific
nouns) covers most utterances. Supports: putting a small core set at the top
level of the tree.

**Menu depth vs breadth — the classic finding.** Zaphiris, "Depth vs Breadth
in the Arrangement of Web Links", HFES 44th Annual Meeting, 2000, pp. 139–144.
<https://ktisis.cut.ac.cy/bitstream/20.500.14279/2872/6/Zaphiris2000-Depth_Vs_Breath.pdf>
Replicates Miller (1981) / Kiger (1984) structures: completion time rises with
depth; 8×2 had the lowest time though not the top preference. Supports: our
shallow (≤3 press) tree with ~8 choices per level.

**Menu breadth — selection time grows with log(breadth).** Landauer & Nachbar,
"Selection from alphabetic and numeric menu trees using a touch screen:
breadth, depth, and width", CHI 1985, pp. 73–78. **(not opened; from search
listing)** <https://researchr.org/publication/LandauerN85>
Per-screen time rises roughly logarithmically with alternatives, so broader
and shallower wins overall. Supports: the 8/7/6 branching argument.
Secondary discussion (fetched): Dix et al., *HCI* online chapter "menu breadth
— not a case of Miller's 7±2" <https://hcibook.com/e3/online/menu-breadth>.

**Hick–Hyman law.** Hick, "On the rate of gain of information", *QJEP*
4:11–26, 1952; Hyman, "Stimulus information as a determinant of reaction
time", *JEP* 45:188–196, 1953. Summarised in Wikipedia, "Hick's law" (fetched).
<https://en.wikipedia.org/wiki/Hick%27s_law>
RT = b·log2(n+1) for equiprobable choices; does *not* apply to randomly
ordered lists that must be scanned. Supports: why the tree's branches must be
memorisable (fixed, ordered), not re-sorted.

**Fitts' law — original.** Fitts, "The information capacity of the human
motor system in controlling the amplitude of movement", *JEP* 47(6):381–391,
1954, doi:10.1037/h0055392. **(not opened; from search listing)**
<https://pubmed.ncbi.nlm.nih.gov/13174710>
Movement time grows with log of distance/width. Supports: keeping all 18 keys
under resting fingers so Fitts movement is ~zero.

**Fitts' law in HCI / ISO 9241-9.** Soukoreff & MacKenzie, "Towards a standard
for pointing device evaluation, perspectives on 27 years of Fitts' law
research in HCI", *IJHCS* 61:751–789, 2004. **(not opened; from search
listing)** <https://www.yorku.ca/mack/ijhcs2004.html>
Method recommendations aligned with ISO 9241-9 (2002). Supports: methodology
if we ever evaluate pointing-style selection.

## 3. Latency and human perception for input devices

**Direct-touch latency perception, 1 ms prototype.** Ng, Lepinski, Wigdor,
Sanders, Dietz, "Designing for Low-Latency Direct-Touch Input", UIST 2012,
pp. 453–464, doi:10.1145/2380116.2380174. **(not opened; from search
listing)** <https://researchr.org/publication/NgLWSD12>
Users could perceive latency well below 10 ms when dragging on a 1 ms
prototype (as cited by Schmid et al. and Deber et al.). Supports: the
"perceivable floor is lower than 100 ms" argument.

**Latency and dragging performance.** Jota, Ng, Dietz, Wigdor, "How fast is
fast enough? A study of the effects of latency in direct-touch pointing
tasks", CHI 2013, pp. 2291–2300, doi:10.1145/2470654.2481317. **(not opened;
from search listing)** <https://dblp.uni-trier.de/rec/conf/chi/JotaNDW13.html>
Performance degrades as latency rises; commercial devices then at ≤125 ms.
Supports: latency affects *performance*, not just feel.

**Latency JNDs by task and form factor.** Deber, Jota, Forlines, Wigdor, "How
Much Faster is Fast Enough? User Perception of Latency & Latency Improvements
in Direct and Indirect Touch", CHI 2015, pp. 1827–1836.
<https://www.tactuallabs.com/papers/howMuchFasterIsFastEnoughCHI15.pdf>
Mean JNDs: dragging 11 ms direct / 55 ms indirect; tapping 69 ms direct /
96 ms indirect; improvements as small as 8.3 ms were noticeable. Supports: our
tap-like interaction's closest published threshold is the ~69 ms tapping JND;
an indirect device (ours: key → speaker) sits nearer the 96 ms figure.
Population means, 12 participants — do not compare with our single-user p95.

**Latency perception while inking.** Annett, Ng, Dietz, Bischof, Gupta, "How
Low Should We Go? Understanding the Perception of Latency While Inking",
Graphics Interface 2014, pp. 167–174. <https://sites.ualberta.ca/~wfb/publications/C-2014-GI-Latency.pdf>
Inking perception threshold ~50 ms, worse than non-inking tasks. Supports:
thresholds are task-dependent; we must measure our own task.

**Text-input latency on a physical keyboard.** Schmid, Bierschneider,
Hoffmann, Liu, Wimmer (Univ. Regensburg), "Effects of Text Input Latency on
Performance and Task Load" (year not confirmed from the PDF read).
<https://epub.uni-regensburg.de/55007/1/text-input-latency.pdf>
20 ms vs 200 ms: copy-typing unaffected, error-correction significantly
slower, fast typists notice latency more, frustration/effort higher. Supports:
keyboard latency harms correction and load before it harms raw speed — the
case for a percentile budget, not a mean.

**Early response-time guideline.** Shneiderman, "Response time and display
rate in human performance with computers", *ACM Computing Surveys* 16(3),
1984. **(not opened; from search listing)** <https://www.cs.umd.edu/users/ben/papers/Shneiderman1984Response.pdf>
Recommends 50–150 ms end-to-end for simple tasks such as typing (as cited by
Schmid et al.). Supports: the historical 100 ms rule — and why it is now
considered outdated.

**Haptic/audio/visual feedback simultaneity.** Kaaresoja, Brewster, Lantz,
"Towards the Temporally Perfect Virtual Button: Touch-Feedback Simultaneity
and Perceived Quality in Mobile Touchscreen Press Interactions", *ACM TAP*
11(2), art. 9, 2014. **(not opened; from search listing)**
<https://dblp.uni-trier.de/rec/journals/tap/KaaresojaBL14.html>
Related PhD thesis: Kaaresoja, *Latency guidelines for touchscreen virtual
button feedback*, Univ. Glasgow 2016 **(not opened)** <https://theses.gla.ac.uk/7075>.
Secondary summaries give tactile 5–50 ms, audio 20–70 ms, visual 30–85 ms
latency budgets — **unverified against the paper**. Supports: DRV2605L click
should fire before the Piper audio, and both within tens of ms.

**Why percentiles, not means.** Dean & Barroso, "The Tail at Scale",
*Communications of the ACM* 56(2):74–80, 2013. <https://research.google/pubs/pub40801/>
Rare slow episodes dominate perceived latency; design for the tail. Supports:
reporting p95/p99 for every interaction (CLAUDE.md convention). Note: a
systems paper, not an HCI study — the analogy is ours.

## 4. Speaker measurement and correction

**Exponential sine sweep — the method we used.** Farina, "Simultaneous
measurement of impulse response and distortion with a swept-sine technique",
AES 108th Convention, Paris, Feb 2000, paper 5093. **(not opened; from search
listing)** <https://aes2.org/publications/elibrary-page/?id=10211>
Log-sine sweep + deconvolution separates the linear IR from each harmonic
distortion order along the time axis. Supports: the `tools/speakerfr` sweep
and deconvolution design.

**Sweeps vs MLS — the reference treatment.** Müller & Massarani,
"Transfer-Function Measurement with Sweeps", *JAES* 49(6):443–471, June 2001.
**(not opened; from search listing)** <https://aes2.org/publications/elibrary-page/?id=10189>
Argues sweeps are preferable to MLS for most transfer-function measurements;
covers pre-emphasised sweeps. Supports: sweep choice, windowing of the IR.

**Sweep refinements.** Farina, "Advancements in impulse response measurements
by sine sweeps", AES 122nd Convention, 2007. **(not opened; from search
listing)** <https://angelofarina.it/Public/papers/226-AES122.pdf>
Practical pitfalls of the sweep method (pre-ringing, time-variance). Supports:
our two-mic / two-level repeat as a sanity check.

**Inverse filtering — audibility of artefacts.** Norcross, Soulodre, Lavoie,
"Subjective investigations of inverse filtering", *JAES* 52(10):1003–1028,
Oct 2004. **(not opened; from search listing)** <https://aes2.org/publications/elibrary-page/?id=13022>
Inverse filters can improve or degrade quality; artefacts are worst when the
IR is non-minimum-phase. Supports: choosing a minimum-phase inverse and
limiting correction depth.

**Minimum-phase inversion is the usual loudspeaker EQ.** Karjalainen &
Paatero, "Equalization of Loudspeaker and Room Responses Using Kautz Filters:
Direct Least Squares Design", *EURASIP J. Adv. Signal Processing* 2007,
art. 60949. **(not opened; from search listing)**
<https://asp-eurasipjournals.springeropen.com/counter/pdf/10.1155/2007/60949.pdf>
States minimum-phase inversion of the measured response is commonly applied
and usually sufficient for loudspeaker EQ. Supports: our minimum-phase FIR.

**Cepstral method for minimum-phase.** Oppenheim & Schafer, *Discrete-Time
Signal Processing*, 3rd ed., Pearson 2010, ch. 13 "Cepstrum Analysis and
Homomorphic Deconvolution". **(not opened; from search listing)**
<https://www.pearson.com/en-us/subject-catalog/p/discrete-time-signal-processing/P200000003226>
Textbook derivation of the real-cepstrum minimum-phase reconstruction.
Supports: the `shape()` implementation.

**Small-driver low-frequency limit.** Small, "Closed-Box Loudspeaker Systems
— Part I: Analysis", *JAES* 20(10):798–808, Dec 1972. **(not opened; from
search listing)** <https://aes2.org/publications/elibrary-page/?id=2022>
Closed-box system is a 2nd-order high-pass set by resonance and damping.
Supports: why a 23 mm driver cannot be equalised flat below its resonance and
why we cap boost.

**Speech Intelligibility Index.** ANSI/ASA S3.5-1997 (R2020), *Methods for
Calculation of the Speech Intelligibility Index*. **(not opened; from search
listing)** <https://blog.ansi.org/speech-intelligibility-index/>
SII weights band audibility by importance across critical / third-octave /
octave bands (0–1 scale). Supports: weighting our correction toward the
speech-important bands rather than flat 20–20k.

**Long-term average speech spectrum.** Byrne, Dillon, Tran, Arlinger et al.,
"An international comparison of long-term average speech spectra", *JASA*
96(4):2108–2120, 1994, doi:10.1121/1.410152.
<https://scholars.uky.edu/en/publications/an-international-comparison-of-long-term-average-speech-spectra/>
Speech spectra are similar across 12 languages; proposes a universal LTASS.
Supports: using an LTASS-shaped target instead of a flat one for TTS playback.

**Active speech level.** ITU-T Recommendation P.56, *Objective measurement of
active speech level*; editions 03/93, 12/11 (superseded), 07/26 in force
(prepublished). <https://www.itu.int/rec/T-REC-P.56>
Defines active speech level (Method B) so levels of speech signals are
comparable. Supports: stating our TTS output level as an active speech level,
not a peak or RMS of a sweep.

## 5. Text-to-speech

**Piper — the engine we run.** OHF-Voice, `piper1-gpl`, GitHub (fetched
2026-11-19). <https://github.com/OHF-Voice/piper1-gpl>
"Fast and local neural text-to-speech engine" embedding espeak-ng for
phonemization; GPL-3.0; original `rhasspy/piper` (MIT) archived Oct 2025 and
redirects here. Supports: offline, CPU-only TTS on the UNO Q. Note: the README
does not name the model architecture.

**VITS — the model family Piper voices use.** Kim, Kong, Son, "Conditional
Variational Autoencoder with Adversarial Learning for End-to-End
Text-to-Speech", ICML 2021, arXiv:2106.06103. <https://arxiv.org/abs/2106.06103>
Parallel end-to-end TTS with VAE + normalizing flows + adversarial training +
stochastic duration predictor; MOS near ground truth on LJ Speech. Supports:
describing Piper voices as VITS models exported to ONNX (the Piper↔VITS link
comes from secondary sources, e.g. sherpa-onnx docs
<https://k2-fsa.github.io/sherpa/onnx/tts/piper.html> **(not opened)**).
Official code: <https://github.com/jaywalnut310/vits> **(not opened; from
search listing)**.

## 6. Platform

**Arduino UNO Q — official product docs.** Arduino, docs.arduino.cc (fetched
2026-11-19). <https://docs.arduino.cc/hardware/uno-q/>
Qualcomm Dragonwing QRB2210 (4× Cortex-A53 @ 2.0 GHz, Debian) + STM32U585
(Cortex-M33 @ 160 MHz, 2 MB flash, 786 kB SRAM, Zephyr); links pinout PDF and
STM32U585 datasheet. Only a 4 GB variant is listed on this page; the 2 GB /
16 GB eMMC variant appears in retailer listings (Waveshare, not opened).
Supports: hardware description.

**Zephyr board port for UNO Q.** Zephyr Project docs, "Arduino UNO Q" (fetched).
<https://docs.zephyrproject.org/latest/boards/arduino/uno_q/doc/index.html>
MCU linked to QRB2210 by internal UART and SPI; QRB2210 acts as SWD debug
adapter via OpenOCD + ADB forwarding. Supports: the MPU↔MCU transport under
the Bridge.

**Arduino App Lab + arduino-app-cli.** Arduino, App Lab docs (fetched)
<https://docs.arduino.cc/software/app-lab/>; `arduino/arduino-app-cli`, GitHub
(fetched) <https://github.com/arduino/arduino-app-cli>; `arduino/arduino-app-lab`
**(not opened; from search listing)** <https://github.com/arduino/arduino-app-lab>.
CLI + daemon that manages Linux + MCU "Apps" on hybrid boards (GPL-3.0-or-later);
Bricks are reusable components. Supports: the app packaging we ship.

**Arduino_RouterBridge.** arduino-libraries, GitHub (fetched 2026-11-19).
<https://github.com/arduino-libraries/Arduino_RouterBridge>
Zephyr multithreading wrapper over Arduino_RPClite giving the sketch a
`Bridge` object for RPC call/notify/provide with the Linux-side Router; MPL-2.0.
Supports: the MCU↔MPU RPC path and its latency budget.

**ArduinoCore-zephyr.** arduino, GitHub (fetched 2026-11-19).
<https://github.com/arduino/ArduinoCore-zephyr>
"Arduino Core based on Zephyr+llext", Apache-2.0; targets UNO Q, Portenta,
Giga, Nano. Supports: the sketch runtime and why sketches load as llext
modules.

**ST7789V TFT controller — datasheet.** Sitronix, *ST7789V 240RGB×320 dot 262K
Color … Single-Chip TFT Controller/Driver*, Version 1.3, 2014/03 (mirror).
<https://dl.espressif.com/dl/schematics/LCD_ST7789.pdf>
Table 9 reset timing: TRW reset pulse ≥10 µs; TRT reset cancel ≤5 ms, or 120 ms
when reset starts in Sleep Out; pulses <5 µs rejected, >9 µs reset. Table
"serial interface": TSCYCW write clock cycle ≥66 ns (~15 MHz), TSCYCR read
≥150 ns; 120 ms wait after Sleep Out. Supports: the firmware 0.1.4 fix (init
at slow bus, draw at full speed) and the cold-boot blank-TFT diagnosis.

**DRV2605L haptic driver — datasheet.** Texas Instruments, *DRV2605L 2- to
5.2-V Haptic Driver for LRA and ERM with Effect Library and Smart-Loop
Architecture*, SLOS854D, May 2014 rev. March 2018. <https://www.ti.com/lit/gpn/drv2605l>
I²C slave address 0x5A (7-bit); ERM and LRA; 6 ERM + 1 LRA licensed effect
libraries; real-time playback mode; "Fast Startup Time" with Figure 9 "Startup
Latency for ERM and LRA" (value not extracted). Supports: haptic click
implementation and the haptic-before-audio ordering.

**PAM8302A audio amplifier.** Diodes Incorporated, product page / datasheet.
**(not opened; from search listing — page returned 403 on fetch)**
<https://www.diodes.com/part/view/PAM8302A>
2.5 W filterless class-D mono amp; supply 2.0–5.5 V (Rev 5, Sept 2020) or
1.8–5.5 V (Rev 6, May 2021) — revisions disagree on the minimum. Supports: amp
headroom and why the measured response is driver-limited, not amp-limited.

**PM4125 codec on the QRB2210 — kernel support.** Linux kernel devicetree
binding `qcom,pm4125-codec.yaml` (fetched). <https://www.kernel.org/doc/Documentation/devicetree/bindings/sound/qcom,pm4125-codec.yaml>
Codec IC in the PM4125/PM2250 PMIC with RX/TX SoundWire slaves; maintainer
Alexey Klimov (Linaro). Driver series: "[PATCH v4 0/4] Add PM4125 audio codec
driver" **(not opened; from search listing)**
<https://patchew.org/linux/20250915-pm4125._5Faudio._5Fcodec._5Fv1-v4-0-b247b64eec52@linaro.org>;
board sound node "[PATCH 3/4] arm64: dts: arduino-imola: add support for
sound" (Feb 2026) **(fetch timed out; from search listing)**
<https://patchew.org/linux/20260209142428.214428-1-srinivas.kandagatla@oss.qualcomm.com/20260209142428.214428-4-srinivas.kandagatla@oss.qualcomm.com>.
Supports: the board's 44.1 kHz stereo mixer path and the "line out tied to
left channel" caveat (from the v1 cover letter, not verified in code).

**The contest.** Hackster.io, "Invent the Future with Arduino UNO Q and App
Lab" (Qualcomm-sponsored). **(not opened; page returned 403; from search
listing)** <https://www.hackster.io/contests/invent-the-future-with-arduino-uno-q-and-app-lab>
Submissions 3 Mar–30 Aug 2026; "Best Social Impact" category. Supports:
CONTEST.md framing.

## 7. Accessibility standards

**WCAG 2.2.** W3C Recommendation, 12 December 2024 (fetched).
<https://www.w3.org/TR/WCAG22/>
SC 1.3.3 Sensory Characteristics (A): instructions must not "rely solely on
sensory characteristics"; SC 1.4.1 Use of Color (A): colour is not "the only
visual means of conveying information". Supports: the CLAUDE.md rule that no
single channel carries the only copy of a distinction (TFT text ↔ speech ↔
haptic). Note: WCAG is written for web content; we cite the principle, not
conformance.

**EN 301 549 — functional performance.** CEN/CENELEC/ETSI, *Draft EN 301 549
V4.1.0 (2025-11) Accessibility requirements for ICT products and services*
(fetched PDF). <https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.00_20/en_301549v040100ev.pdf>
Clause 4.2.1 Usage without vision: "Where ICT provides visual modes of
operation, the ICT shall provide at least one mode of operation that does not
require vision"; 4.2.10 limited cognition; 5.1.3 Non-visual access to closed
functionality incl. 5.1.3.1 auditory output of visual information and 5.1.3.2
auditory output delivery including speech. Supports: our device is "closed
functionality" ICT and must be fully operable with speech + haptics alone.
(Draft; V3.2.1 (2021-03) is the published edition.)

**ISO 9241-171 — software accessibility.** ISO 9241-171:2008 *Ergonomics of
human-system interaction — Part 171: Guidance on software accessibility*,
withdrawn and replaced by ISO 9241-171:2025 (fetched).
<https://committee.iso.org/standard/39080.html>
Guidance for accessible software incl. alternatives to colour and sound-only
cues. Supports: cite the 2025 edition if used; the 2008 text is withdrawn.

**ISO 9241-9 (pointing devices).** See Soukoreff & MacKenzie 2004 in §2.

---

## 8. Expression and tone of voice (added 2026-12-17, for `EXPRESSION.md`)

**A chord of meaning.** Christine Sun Kim, *The enchanting music of sign language*, TED Fellows Retreat, Aug 2015.
<https://www.ted.com/talks/christine_sun_kim_the_enchanting_music_of_sign_language> Transcript read in full.
Supports: comparing ASL's simultaneous parts to a piano chord. It is a talk by a Deaf artist, not a study.

**Tone of voice is missing from AAC.** Pullin & Hennig, "17 Ways to Say Yes", *AAC* 31(2):170–180, 2015,
doi:10.3109/07434618.2015.1037930. <https://pmc.ncbi.nlm.nih.gov/articles/PMC4487598/> Passages read, not the whole
paper. Supports: people who use speech devices have very little control over tone.

**Choosing a voice with the face.** Székely et al., "WinkTalk", SLPAT workshop at NAACL-HLT, pp. 5–8, 2012.
<https://preview.aclanthology.org/moar-dois/W12-2902.pdf> Read as a tool's summary. Supports: the idea has been tried;
its ten test users generally preferred picking the voice by hand.

**Faces do not reliably show emotions.** Barrett et al., "Emotional Expressions Reconsidered", *Psychological Science in
the Public Interest*, 2019, doi:10.1177/1529100619832930. <https://pmc.ncbi.nlm.nih.gov/articles/PMC6640856/> Passages
read; a published correction (doi:10.1177/1529100619889954) was not opened. Supports: the user teaches the device, and
the device does not guess feelings.

## Gaps — claims we may want to make that I could NOT find support for

1. **Perceivable latency for a physical key → audio/haptic response.** All
   located studies are touch/stylus with *visual* feedback (Ng 2012, Jota 2013,
   Deber 2015, Annett 2014) or physical keyboard with visual echo (Schmid et
   al.). Nothing found for key-press → speech onset or key-press → haptic
   click thresholds. Kaaresoja 2014 is the closest and was not opened.
2. **Depth-vs-breadth for *non-visual* (auditory/haptic) menus.** Miller/
   Kiger/Landauer–Nachbar/Zaphiris are all visual menus. No study found on
   optimal branching for spoken or braille-announced hierarchies.
3. **The "no-reuse tree" (8, 7, 6 … choices per level).** No prior art or
   literature found for a selection tree that forbids re-using a key at the
   next level; treat as our design, not an established technique.
4. **"~400 phrases within three presses" as a sufficient phrase inventory.**
   No AAC source found that states a target phrase count; core-vocabulary
   studies count *words*, not phrases.
5. **Per-user latency percentiles as an accessibility metric.** Only "The Tail
   at Scale" (server systems) supports percentiles; no HCI/AT paper found that
   uses p95 for a single user's input device.
6. **Haptic-before-audio ordering budget (5–50 ms tactile, 20–70 ms audio).**
   Only secondary summaries (Immersion white paper via search snippet); the
   primary Kaaresoja paper was not opened.
7. **23 mm 0.5 W speaker bandwidth.** No datasheet or primary source for the
   specific driver; Small 1972 gives the theory but was not opened. Our sweep
   measurement is the only evidence.
8. **Speech level target for a conference hall.** ITU-T P.56 defines how to
   *measure* active speech level; no source found for a recommended playback
   SPL / intelligibility target for a personal AAC device in a noisy hall.
9. **Piper = VITS.** The official piper1-gpl README does not say so; only
   secondary sources (sherpa-onnx, deepwiki) do. Open `TRAINING.md` or cite
   the original rhasspy/piper README before stating it.
10. **UNO Q 2 GB variant.** The official docs page lists only 4 GB; the 2 GB /
    16 GB SKU (02016) appears only in retailer listings.
11. **Kernel version where the PM4125 codec driver landed.** A config site
    claims 6.12.57 (Nov 2025); not confirmed on kernel.org.
12. **Braille chord typing speed on Perkins-style keyboards.** No wpm figures
    found for braille-display keyboard entry to compare with Twiddler/Plover.
13. **Wired-USB vs BLE congestion at "hundreds of units in one hall".** Not
    searched; no source listed. If stated, it needs a BLE coexistence
    reference or our own measurement.
14. **Fitts 1954 and Hick 1952 primary texts** were not opened; bibliographic
    data comes from PubMed/Wikipedia listings.
