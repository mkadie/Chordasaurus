# tools/speakerfr — measure the speaker chain and derive the correction

Runs on the **dev machine** (the Ventuno, where the measurement mics are), not on the board;
that is why it is not in `bin/`. Needs numpy + scipy here, `aplay` on the board, and the two
USB mics (`arecord -l`: Realtek condenser = card 1, RØDE VideoMic NTG = card 2; check the
numbers, they move). First measurement and its numbers: RESULTS.md 2026-11-18.

Method: Farina log sine sweep 20 Hz–20 kHz, 10 s, deconvolved with its inverse filter into an
impulse response; 60 ms window after the direct arrival (room reflections mostly out),
1/6-octave smoothing, 1/12-octave table. Harmonic distortion comes free from the sweep's
pre-echoes (HD2/HD3 columns). Repeated runs give percentiles, not a mean.

```
systemctl --user stop chord-braille-aac        # on the board: ONE PCM open at a time (kernel oops otherwise)
amixer -c 2 cset name='Mic Capture Volume' 0    # Rode: its default +24 dB clips on the 2 kHz peak
python3 gen.py                                  # sweep_-12.wav, sweep_-24.wav, tone1k_-12.wav, sweep_params.npz
scp sweep_*.wav tone1k_-12.wav arduino@<board>:/tmp/
./rec.sh tone /tmp/tone1k_-12.wav 4             # level check: no channel may reach 0 dBFS
./loop.sh                                       # 20 min: 3x -12 dBFS, 1x -24 dBFS, a room-noise take every 8 runs
python3 agg.py                                  # per mic+level: median / p5 / p95, SNR, HD2 -> summary.npz
python3 eq.py [mean|rode|rt]                    # eq_table.json (-> aac/app/speaker_eq.json), eq_fir_48000.npy, eq_fir_22050.npy
python3 verify_gen.py && scp sweep_eq_-12.wav arduino@<board>:/tmp/ && ./rec.sh veq /tmp/sweep_eq_-12.wav 14
python3 fr.py rec_veq_rode.wav 1                # the corrected chain: should be flat within a few dB from 400 Hz up
python3 chart.py                                # speaker_response.html
systemctl --user start chord-braille-aac
```

Caveats that are part of the result: the mics are uncalibrated and sit at two different
positions, so where they disagree (13 dB at 2 kHz, 9 dB above 12 kHz on 2026-11-18) neither is
"the" response — `eq.py mean` averages them in dB. The Rode's main channel clips; `agg.py`
analyses its −20 dB safety channel (ch 1). The −24 dBFS runs exist to prove both the chain and
the mics are linear (they were: shapes equal within 1 dB), so a difference between mics is
position, not compression.
