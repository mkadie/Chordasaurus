# 2026-11-21 ~08:20–08:40 PST — "scratchy" speech on UNO Q 1 after the reboot (RESULTS 2026-11-21 08:20)

Mics on the Ventuno, **by name** (the card numbers swapped since Friday): RØDE NTG = `plughw:NTG,0`
(main ch0 now clips at 0 dBFS — its gain knob is up; use the −20 dB safety **ch1**), USB condenser =
`plughw:Microphone,0` ch0 (gain 47 = 0 dB). Positions are not Friday's; compare ratios (H3 re fund,
level steps), not absolute dBFS.

- `ladder.sh` — Friday's 1 kHz burst ladder (`gen_tones.py`/`thd.py` from `../2026-11-20-volume/`),
  service stopped (one PCM!), plus a 3 s steady tone at −22 for crackle; restarts the service.
- `crackle.py <wav> <ch> [bg.wav]` — steady-tone envelope spread and notch-residual kurtosis vs background.
- `levels.py`, `analyze.py` — per-word band levels / crest / HF share of a speech take.
- `bands.py` — 1/3-octave levels over the two-word window at digital −10 vs −16 vs −10 again.
Raw takes: `~/chord_braille_data/scratch_2026-11-21/` (bg_*, sp1_*, sp_v74*, sp_v68*, tones/rec_*).
