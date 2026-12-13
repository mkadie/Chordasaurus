#!/usr/bin/env bash
# Wait for the UNO Q's codec card before the AAC service opens audio. ExecStartPre of
# chord-braille-aac.service, before audio-route.sh.
#
# Why (RESULTS 2026-11-19): on 1 of 8 boots the kernel never registered the sound card — the
# ADSP's "audio_pd up" notification was missed, the LPASS pin controller had no 'audio' clock,
# and every audio device stayed in deferred probe. The service came up at boot+20 s, pygame
# found no card, and the device was mute until a reboot. The root-side watchdog
# (audio-watchdog.sh) restarts the ADSP in that case; this script gives it time, so the first
# word is not lost. Always exits 0: a device with keys and haptics but no sound is better
# than no device, and Player retries the mixer by itself.
set -u
CARDS=${CHORD_BRAILLE_ASOUND_CARDS:-/proc/asound/cards}
WAIT=${CHORD_BRAILLE_AUDIO_WAIT_S:-45}
NAME=${CHORD_BRAILLE_ALSA_NAME:-ArduinoImola}
i=0
while [ "$i" -lt $((WAIT * 4)) ]; do
  if grep -q "$NAME" "$CARDS" 2>/dev/null; then
    echo "audio wait: card $NAME present after $((i / 4)).$(( (i % 4) * 25 )) s"   # no bc on the image
    exit 0
  fi
  sleep 0.25; i=$((i + 1))
done
echo "audio wait: card $NAME NOT present after ${WAIT} s — starting without sound (Player retries)"
exit 0
