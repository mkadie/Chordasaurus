# Auto-tuning — how we used microphones and cameras to test and improve sound and picture

A device for people who may not see its screen has to **sound** right, and its screen has to **stay** right for
the people helping them. Neither can be judged reliably by ear or eye alone, and nobody can listen to thousands
of words or watch a screen for eight hours. So we built a bench where the development computer drives the device
and **measures what actually comes out**: its sound through microphones, and its screen through a camera. Every
change was then judged by numbers, and the final call on sound was still made by ear.

Details and every number are in `RESULTS.md`. This document is the overview. The screen story has its own
write-up: [LCD_Mayham.md](LCD_Mayham.md).

---

## The bench

| Part | What it does |
|---|---|
| **Ventuno Q** (the development computer) | drives the unit, records, analyses, keeps the logs |
| **RØDE VideoMic NTG** and a **Realtek USB condenser mic** | listen to the unit's speaker from two positions. Uncalibrated, so we compare like with like |
| **4K USB webcam** (XIFT AC310) above the bench | photographs the unit's screen, 3840×2160, cropped to the panel |
| **Key injection** (`bin/say-inject`, UDP 5058) | presses the unit's keys from software, so tests run with no hands and repeat exactly |
| **Bench speaker** (`bench-say.sh`, Piper TTS) | speaks to the person at the bench when a test needs their hands or ears |
| **Vosk speech recognition** (`bench-listen.py`) | listens for "go", "stop" or "again" from the person at the bench |

**House rules that make the measurements trustworthy:**

- **One audio stream at a time** on the unit. A second stream froze the codec once, so measurement playback
  only happens with the talker stopped, or through the talker itself.
- **Percentiles, not averages.** Every test is repeated, and a stall once in ten tries must show up.
- **One change at a time**, and a result that changes nothing is written down too.
- **The person at the bench has the last word.** Numbers find the problems, and the ear chooses the fix.

---

## Sound

### 1. The "scratch" at the start of every word (2026-11-18)

**Heard:** "a big scratch sound before the audio is played, and then the word seems soft."
**Measured:** the condenser mic caught a 120 ms noisy burst at the start of each word. It had no pitch and was
centred at 4.7 kHz, and it was not in the speech file. Tones played through the same path showed the codec's
**compander** boosting the first 40 ms by **11 dB**.
**Fixed:** compander off. The spike disappeared from the first 10 ms on. Then the speaker voicing was **chosen
by ear** at the bench.

### 2. The speaker's frequency response, and a correction for it (2026-11-18, 2026-11-19)

**Method:** 10-second log sine sweeps (20 Hz – 20 kHz, Farina method), played on the unit and recorded by both
mics, **64 runs** in 16 minutes. Each run is turned into an impulse response. A 60 ms window keeps most room echoes
out, and harmonic distortion comes free from the same sweep. Repeatability was within **0.5 dB** (p5 to p95) above
500 Hz.
**Found:** the case changes everything. Inside the case, **2 kHz is 27.8 dB louder than 1 kHz**. A clean tone
therefore already measures as 20 % distortion, and the bare-board correction is wrong for a cased unit.
**Built:** a correction filter per configuration (`aac/app/speaker_eq.json`, `speaker_eq_case.json`), verified
with a corrected sweep. Tools: `tools/speakerfr/`, and its README has the exact commands.

### 3. How loud can it go? (2026-11-20)

**Measured** with 1 kHz bursts at stepped levels: the chain **hard-clips from about −13 dB below full scale**.
Piper's speech peaks reach full scale, so at the old setting the loudest syllables were already clipping.
That set the volume scale and the limits below.

### 4. The "loud, scratchy" sessions (2026-11-21)

**Heard:** some sessions sounded scratchy and louder.
**Measured:** in those sessions, 2 ms spikes 15–20 dB above the speech arrived every few milliseconds. Turning
the volume down did not clean them, so it was not a clipper. The spikes lined up with the audio buffer
boundaries: a **sample discontinuity at every ALSA period**, with pygame's 512-frame period.
**Fixed:** a 2048-frame period. Clean in **24 of 24** restarts.

### 5. Louder without distortion (2026-11-21)

**Measured:** a peak limiter does **not** make this speech louder, because the word level stayed the same at
+4, +8 and +12 dB of lift. **The real lever is the strength of the speaker correction:** +6, +11 and +16 dB of
loudness at correction strength 0.5, 0.25 and off.
**Built:** the Volume menu walks that scale. On the 0–100 volume, 70 is full correction, 80 half, 90 a quarter,
and 100 none.

### 6. Which board is silent? (2026-11-21)

**Measured:** with the condenser mic, one primary board put out **nothing above the room's noise floor**, while
another unit's word sat **35 dB** above it. Its software, sound card and stream were all healthy.
**Proved** by swapping the top boards both ways: the silence followed **primary board 2**. That is a hardware
fault, found without opening anything.

### 7. Words the voice gets wrong (2026-12-03)

**Heard:** the unit said "cool" for "school".
**Measured:** a hiss metric counts 20 ms frames whose energy is mostly above 4 kHz, which is what an "s" sounds
like. The synthesized "school" had **none**. The fault turned out to be general: **any word starting with
s + p, t or k loses its "s"** in this voice, for example sport, spring and strong.
**Fixed:** speech-only respellings in Piper's phoneme notation, with the stress mark moved after the "s". The
screen and the keyboard still show the real word. The candidates were **played at the bench and the person
chose by ear**, then confirmed on the unit itself ("sounds perfect").
**Next:** a scheduled check of every word and phrase. It synthesizes each one, measures it, transcribes it with
Vosk, plays the doubtful ones through the unit's speaker into the microphone, and builds the substitution list
(`docs/speech-substitutions.md`, when done).

---

## Picture

### 1. Measuring a screen with a camera

One 4K webcam frame per step, cropped to the panel. The metrics:

- **Contrast:** the spread of grey levels in the middle of the picture.
- **Ghost:** the spread in the title area while the screen shows plain black or grey. Clean is under 10.
- **Black level:** how dark "black" really is.

Auto exposure: the camera's manual mode produced black frames. On the control screen the method repeated within
**81.2 → 80.8** over 3 minutes.

### 2. Finding a picture the screen was hiding (2026-11-21)

**Reported:** "the screen went dark, text corrupt."
**Measured:** raw controller commands, with one camera frame after each. The screen's memory held the
**complete, correct** picture, but the panel only showed it in the display-off state. That pointed at the panel's
drive and power, not at our firmware, in one evening and without guessing.

### 3. The fading, ghosting ribbon panels (2026-11-24 → 2026-12-01)

The camera ran fade tests of 3 to 10 minutes, register sweeps, six recovery methods, a qualification run for
fresh panels, and an overnight soak of 19 cycles. That found that the panel glass, not our electronics, was the
problem. It found that backlight power drives the damage, and that **a lit black screen** is the best way to
recover. That wash now runs whenever the screen blanks. The whole story is in **[LCD_Mayham.md](LCD_Mayham.md)**.

### 4. Watching a unit we could not reach (2026-12-03)

During the USB keyboard test, the unit was off the network and invisible to the computer. A camera time-lapse of
its screen showed it **lit and steady** on the first cable: powered, no data. On the second cable it was **dark**,
not booting. That was the clue that a bare computer USB port could not power it. A powered hub fixed it.

---

## Where it lives

| What | Where |
|---|---|
| Speaker sweeps, analysis, correction filters | `tools/speakerfr/`, `aac/app/speaker_eq*.json` |
| Speech shaping, limiter, volume scale, respellings | `aac/app/speech.py` (`shape`, `limit`, `SPEAK_AS`) |
| Screen sleep and the lit-black rest | `aac/app/panel.py` |
| Key injection, board checks | `bin/say-inject`, `bin/boardcheck` |
| Screen study data and figures | `docs/article/`, `LCD_Mayham/` |
| The plan for closed-loop speaker tuning | `docs/DSP-TUNING.md` |
| Every measurement, dated | `RESULTS.md` |

**Limits we know about:**

- The microphones are uncalibrated and sit in different positions, so we trust differences between runs on the
  same microphone, not absolute levels.
- The camera metric uses auto exposure.
- There is no temperature control. That matters for the screen hypothesis.
- The final judgement on sound is one person's ear, on purpose: that person is the user.
