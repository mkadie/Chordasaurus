# 2026-11-20 — volume headroom test (where does the chain clip?)

Result: hard clipping from ≈ −13 dB re full scale; Piper's speech peaks at 0 dBFS, so the shipped
digital −10 dB already clips the loudest syllables. Full table and findings: RESULTS.md 2026-11-20 03:50.

- `gen_tones.py` — 1 kHz bursts (0.6 s, 10 ms fades) at −12/−10/−6/−3/0 dBFS, 48 kHz S16 mono.
- `thd.py <wav> <ch>` — finds the burst by 1 kHz band energy (the aplay close click is louder than a
  quiet tone and rings the case at 1.85 kHz), reports fundamental dBFS, raw THD, case-corrected THD
  (harmonics divided by the in-case response from `../2026-11-19-case/agg_final.txt`), H2–H5.
- `run.sh` — stops `chord-braille-aac`, steps (digital dB, file dBFS) from −22 to 0 dB effective,
  records Rode card 2 + Realtek card 1 (3 s, whole seconds only!), stops at case-corrected THD > 10 %
  or > 3 dB compression or a missing measurement, restarts the service (which restores −10 dB).
- `run2.sh` — the refinement around the onset, no early stop.

Mics: Rode gain 0, safety channel 1 primary; Realtek gain **6** during the test (0 = digital mute),
back to 24 afterwards. Raw takes: `~/chord_braille_data/voltest_2026-11-20/`.
