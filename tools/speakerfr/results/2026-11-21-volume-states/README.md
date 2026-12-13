# 2026-11-21 10:00–10:45 PST — two output states on UNO Q 1 (and a kernel oops)

Raw takes (not in git): `~/chord_braille_data/scratch_2026-11-21/loud/` on the Ventuno
(`friends_v*.wav`, `r2_*`, `w_cond_*`, `x_cond_*`, `rs_cond_r*`, `e_cond_*`, `f_cond_*`, `g_cond_*`,
`sweep_cond.wav`, `sweep_rode.wav`, `sweep2_cond.wav`; condenser = `plughw:Microphone,0` ch0, RØDE =
`plughw:NTG,0` ch1). Board-side tone files: `/tmp/tone1k_m{20,12,3}.wav`, `/tmp/tone1k_m12_{44100,48000}.wav`,
`/tmp/t3_*.wav` (22 050 Hz unless the name says otherwise, S16 mono, 0.6 s). RESULTS.md has the tables.

- `word_peaks.py` — the state probe (one cached word via `bin/say-inject 1,2 9`, peak dBFS).
- `tone_bursts.py` — mixer-sweep / ladder analysis (1 kHz bursts via `aplay`, service stopped).
- `mixer-state-quiet-r1.txt`, `mixer-state-loud-1823.txt` — `amixer -c 0 contents` + `hw_params` in the two
  states: **identical** (0 differing lines).
- `kernel-oops-sdw_slave_port_free.txt` — the oops at 18:42:30 UTC when the service's stream was closed
  after `HPHL Switch` / `LO Switch` / `LO_RDAC Switch` / `RX_HPH PWR Mode` had been cycled under it.

**13:15 PST addendum.** Default set to 77 (−7) at the user's request; that session was LOUD (−7.5 … −11 at 77, −11/−13.7
at 74 live). `clip_ratio.py` added (HF−LF: clean +1.5, saturated +13 … +16). Takes must be S32_LE to compare with the
references (`word_peaks.py` now scales by dtype). Raw takes: `~/chord_braille_data/scratch_2026-11-21/loud/s77_cond_*`,
`s74live_cond_*` (not in git).

**14:05 PST — RESOLVED.** The two "states" were a per-session ALSA period-boundary glitch in the service's pygame stream
(period 512 / buffer 1024): LOUD-session 1 kHz tone = phase jump every 11.61 ms (`m_cond_L_tone1k_*`), QUIET = none
(`k_cond_tone1k_via_service*`). Fixed with a 2048-frame period (`aac/app/speech.py` `AUDIO_BUFFER`); 24/24 restarts clean
(`fix_cond_*` at 77, `fix74_cond_*` at 74). The codec/class-H reading in this README and in RESULTS 10:00–11:48 is withdrawn.
