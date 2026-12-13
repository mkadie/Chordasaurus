# Speaker DSP tuning — closed-loop, on the UNO Q (planned 2026-10-07)

> **Status 2026-11-18: SUPERSEDED by a direct measurement.** The chain measured linear
> (±1 dB between −12 and −24 dBFS), so the correction is one inverse filter from the measured
> response and the closed-loop optimiser below was not needed. No JBL reference was used; the
> target is flat with a +8 dB boost cap. What was done, with the numbers: RESULTS.md
> 2026-11-18 12:40 and 14:00; tooling `tools/speakerfr/` (README has the commands); filter
> `aac/app/speaker_eq.json`. This file stays as the plan, for the write-up's "what changed and
> why" (docs/WRITEUP-NOTES.md).

**A documented development step** (write-up, documentation score). T-Rex's plan:
use a good portable speaker (JBL) as the audio reference, measure it and our
amp + speaker with the same USB microphone, and let the UNO Q search for the
DSP settings that bring ours closest to the reference.

## Rig

```
              ┌──────────── line-out (PM4125, JMISC 32/34) ───────────┐
UNO Q (Linux) ┤                                                       ├─ A: JBL portable via 3.5 mm aux   (reference)
  control     │                                                       └─ B: our amp + GSPK2307P speaker   (device under test)
              └── USB hub ── T-Rex's USB microphone (fixed gain, AGC off)
```

- **Feed both speakers from the same line-out** (aux into the JBL, not
  Bluetooth). The DAC and source chain then cancel out of the comparison and
  only the amp + speaker differ. Bluetooth adds codec processing and latency.
- **Same microphone, same position, same distance** for A and B. The mic's own
  response then cancels too — the method needs a consistent mic, not a
  calibrated one. Disable any AGC/noise suppression on the mic; fix its gain.
- Speaker on the same spot, mic on-axis at a fixed distance (start at 30 cm;
  record it). Quiet room; note the room. A tape mark on the bench is enough.
- The mic needs USB host mode on the UNO Q (the hub on the bench). Product
  firmware never needs it.

## Measurement

- **Logarithmic sine sweeps** (exponential sweep, Farina method), 20 Hz–20 kHz,
  several repeats averaged; deconvolve to an impulse response, then a
  smoothed magnitude response (1/6 or 1/3 octave).
- **Level-match A and B** in the band where both work (e.g. 1–4 kHz) before
  comparing shape; otherwise the fit chases loudness, not tone.
- Also record **Piper speech** through both, for listening and for the
  write-up video.

## The target — honest limits

- **The JBL is not flat.** Portable speakers are tuned bass-heavy; "closest to
  the JBL" copies that tuning, which is a choice, not neutrality. Record it as
  such, or compare against a flat target as a second run.
- **The small speaker cannot follow the JBL below its resonance.** DR-002 puts
  the GSPK2307P's resonance near 1.7 kHz (±20 %). Boosting below that buys
  distortion and excursion, not bass. The objective therefore weights the band
  that carries speech intelligibility (roughly 1–4 kHz first, then up to
  ~8 kHz) and **excludes** the region below the speaker's usable range.
- **Power ceiling:** the speaker is rated 0.5 W continuous (DR-002). Every
  candidate setting is constrained so EQ boost + gain stay under it; a limiter
  is part of the chain, not an afterthought.

## The search ("learning") — what it actually is

Closed-loop optimisation on the hardware: the UNO Q proposes DSP parameters,
plays the sweep through B, records, scores, and proposes the next set.

- **Parameters:** a high-pass below the usable band, 4–6 peaking biquads
  (frequency, gain, Q), shelf, overall gain, limiter threshold.
- **Score:** band-weighted log-spectral distance between B (processed) and A,
  over the allowed band, plus penalties for boost beyond a cap (start +9 dB)
  and for predicted power over 0.5 W.
- **Optimiser:** Bayesian optimisation or CMA-ES — derivative-free, robust to
  measurement noise, tens to a few hundred trials. Each trial is one sweep, so
  the whole run is minutes to an hour, unattended.
- Runs on the UNO Q itself in Python (numpy/scipy). Call it what it is in the
  write-up: **closed-loop, hardware-in-the-loop optimisation** — no
  overclaiming of "AI".

## CPU or GPU? — measured, not assumed (`bin/dspbench`)

T-Rex's hypothesis: the GPU should beat the CPU on DSP math if the library is
good, unless the CPU has built-in DSP support. It does have some — the A53's
**NEON** SIMD, which numpy/scipy use — and the sibling project measured the GPU
at 0.54× the CPU, but on a vision model, not DSP. So `bin/dspbench` runs both:

| workload | shape | expectation (to test) |
|---|---|---|
| A — run-time | 1 stream, 256-sample blocks, 6 biquads | CPU: an IIR cascade is sequential in time, and the copy to the GPU likely costs more than the math |
| B — tuning | K candidate filters × a 32 768-sample sweep, + FFT | GPU has a chance: one work-item per candidate |

The GPU result is checked against the CPU reference (`aac/dsp/kernels.py`,
tested against scipy); a fast wrong answer fails. Transfer time is reported
separately from kernel time. Percentiles, governor recorded. Whatever wins
each workload runs it, and the write-up reports the table either way.

## Where the result lives

- **Software EQ in the Linux audio path**, applied to Piper's output before the
  line-out (in-process filter, or a PipeWire/ALSA filter chain). This keeps the
  tuning independent of which amplifier the audio chat chooses.
- The fitted parameters are a small config file in the repo, versioned with
  the measurement that produced them.

## Document (for the submission)

- Rig photo and diagram; mic model, distance, room.
- Plots: JBL vs ours (raw), ours (tuned) vs JBL, the error per band, the
  optimiser's convergence.
- The final filter, as parameters and as a frequency-response plot.
- Before/after audio and video of the same Piper sentence.
- The limits above, stated plainly.

## Open

- Amplifier: PAM8302A (decided 2026-10-09). Fixed gain, no on-chip DSP, so all
  tuning is the software EQ + limiter fitted here.
- Repeatability: re-run on 3 units; how much unit-to-unit spread in the
  speaker, and whether one tuning fits all 750.
