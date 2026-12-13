#!/usr/bin/env bash
# Route the UNO Q's PM4125 line-out so ALSA playback reaches JMISC 32/34 -> PAM8302A -> speaker.
#
# Measured 2026-11-18 (RESULTS.md): the image's UCM profile (Arduino-Imola.conf, header "TODO:
# 1. LineOut") enables the DSP mixer, the RX macro path and the LO/HPHL switches, but NOT the
# codec's 'LO_RDAC Switch'. Without it every write fails with EIO ("no backend DAIs enabled"
# in older kernels); with it hw:0,0 / hw:0,1 / plughw play, 22 050 Hz mono included.
# Idempotent; run before any playback (ExecStartPre of chord-braille-aac.service).
#
# Volume: 'RX_RX0 Digital Volume' 84 = 0 dB (1 dB/step, max 124 = +40 dB). The PAM8302A has a
# fixed 24 dB gain and the GSPK2307P speaker is rated 0.5 W (DECISIONS: input <= ~0.13 Vrms),
# so stay QUIET until the line-out level has been measured. -10 dB chosen by ear 2026-11-18
# (-20 was "soft"); the compander (below) had been putting +20 dB onset peaks through the amp
# at -20, so -10 without it is no louder at the peaks. Override with CHORD_BRAILLE_RX_DB (dB, <= 0).
# Measured 2026-11-20 (RESULTS): the chain HARD-CLIPS from ~-13 dB re full scale (analog limit: same clip
# at the same level through different digital/file splits), and Piper's speech peaks at 0 dBFS -- so -10
# already clips the loudest syllables, and raising CHORD_BRAILLE_RX_DB only clips more. More loudness means
# a peak limiter in speech.shape(), not gain; -13/-14 here would give clean peaks, 3-4 dB quieter.
# Default -7 (77) since 2026-11-21 at the user's request ("all clearly understandable" at -10/-14; wants
# louder). Measured 2026-11-21 (RESULTS): the codec analog side has TWO per-session states 6 dB apart
# (QUIET ~80 %, LOUD ~20 %); at 77 a QUIET session is +7..+11 dB with the first clipping products, a LOUD
# session clips 6 dB deeper. Accepted knowingly. Clean loudness still means a limiter in speech.shape().
# 13:50 same day: the "LOUD state" was a pygame 512-frame period glitch (speech.AUDIO_BUFFER, RESULTS 13:20-13:50), now
# fixed; with it gone, 77 measured a steady +10 dB clipping ratio (the -13 knee, as predicted) in 12/12 sessions, so the
# default is BACK AT -10 (74: clean, +2 dB ratio) until loudness comes from a limiter in speech.shape(), not gain.
#
# Compander OFF (2026-11-18, RESULTS): with 'RX_COMP1 Switch' on, every utterance started with
# ~100 ms of broadband noise 10-20 dB above the word ("a big scratch, then the word seems soft");
# a 1 kHz tone showed an 11 dB onset spike that vanished with the compander off, and the user
# confirmed the scratch gone. It is a headphone-path dynamics block; the line-out does not need it.
set -u
# Card BY NAME: the codec was card 0 on device 1 and card 2 on device 2 (2026-11-21, newer image with
# PipeWire). CHORD_BRAILLE_ALSA_CARD still overrides; else the index of the first ArduinoImola card.
NAME=${CHORD_BRAILLE_ALSA_NAME:-ArduinoImola}
CARD=${CHORD_BRAILLE_ALSA_CARD:-$(awk -v n="$NAME" '$0 ~ n {print $1; exit}' /proc/asound/cards)}
CARD=${CARD:-0}
DB=${CHORD_BRAILLE_RX_DB:--10}
alsaucm -c Arduino-Imola-1.0 set _verb HiFi set _enadev LineOut >/dev/null 2>&1 || true   # harmless if the profile name changes
amixer -q -c "$CARD" cset name='RX_CODEC_DMA_RX_0 Audio Mixer MultiMedia1' 1
amixer -q -c "$CARD" cset name='RX_CODEC_DMA_RX_0 Audio Mixer MultiMedia2' 1
amixer -q -c "$CARD" cset name='RX_MACRO RX0 MUX' AIF1_PB
amixer -q -c "$CARD" cset name='RX INT0_1 MIX1 INP0' RX0
amixer -q -c "$CARD" cset name='RX INT0 DEM MUX' CLSH_DSM_OUT
amixer -q -c "$CARD" cset name='RX_COMP1 Switch' 0   # compander OFF: see header
amixer -q -c "$CARD" cset name='RX_HPH PWR Mode' LOHIFI
amixer -q -c "$CARD" cset name='LO_RDAC Switch' 1          # <- the missing one
amixer -q -c "$CARD" cset name='LO Switch' 1
amixer -q -c "$CARD" cset name='HPHL Switch' 1
amixer -q -c "$CARD" cset name="RX_RX0 Digital Volume" $((84 + DB))
echo "audio route: line-out on, compander off, RX digital volume ${DB} dB"
