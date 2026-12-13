#!/usr/bin/env bash
# Root-side audio watchdog for the UNO Q (chord-braille-audio-watchdog.service, system unit,
# long-running). Two jobs, one recovery:
#
# A. BOOT: card missing. MEASURED 2026-11-19 (RESULTS): in 7 of 8 boots the ADSP announced its audio
#    services within 0.5 s of "remote processor adsp is now up" and the sound card registered 0.4 s
#    later. In the eighth the announcement never came (no "PDR: Indication received from
#    msm/adsp/audio_pd", no APR services), q6afe never provided the 'audio' clock the LPASS LPI pin
#    controller needs, and codec, soundwire and the card sat in deferred probe for the whole boot
#    (mute device). Stopping and starting the ADSP remoteproc re-announced the services and the card
#    appeared within 0.3 s.
#
# B. RUNTIME: frozen playback stream. MEASURED 2026-11-21 08:06 (RESULTS): a second PCM (hw:,1) opened
#    and closed while chord-braille-aac held hw:,0 froze the service's stream — pcmC0D0p/sub0/status
#    kept `state: RUNNING` but `hw_ptr` stopped advancing, pygame blocked for ever on a full buffer,
#    every later ALSA open failed with EIO and the kernel logged `qcom-q6adm … DSP returned error[2]`,
#    `Failed to close copp -22`. A service restart did not help; a reboot did.
#    MEASURED 2026-11-22 17:49 (RESULTS): a FORCED recovery that stopped the service and then wrote
#    `stop` to the ADSP remoteproc with the sound card bound RESET THE WHOLE BOARD (journal cut off,
#    `last -x` says crash, back up speaking 35 s later). The ADSP restart is therefore only used at
#    boot, where the card never bound (A, measured safe 2026-11-19). The runtime recovery is a
#    CONTROLLED reboot (`systemctl reboot`: journal flushed, filesystems synced) — the same cure the
#    user applied by hand, minus the hand. CHORD_BRAILLE_AUDIO_RECOVERY=adsp re-enables the
#    experimental in-place path (stop service → ADSP stop/start → start service).
#
# WHAT IT WATCHES (every POLL s, after the boot check):
#   - /proc/asound/<NAME>*/pcm0p/sub0/status  (the card's first playback PCM = MultiMedia1, the
#     one the service holds): `state: RUNNING` with the same hw_ptr and trigger_time across two
#     samples POLL s apart = "frozen". Healthy: hw_ptr advances by rate*POLL frames (44100*3 =
#     132 300 measured 2026-11-21 17:52). appl_ptr - hw_ptr == buffer_size when healthy too, so
#     it is NOT a marker. `closed`, PAUSED, SETUP, XRUN … are "idle", never a trigger.
#   - the card's presence in /proc/asound/cards (runtime continuation of the boot check).
#   - new kernel journal lines matching `q6adm.*DSP returned error` (journalctl -k with a cursor
#     file, so each line is seen once and the call is cheap). A line ARMS the watchdog: if the
#     stream is not seen advancing within KERNEL_ARM polls it recovers; an advancing stream disarms.
#   Debounce: "frozen" or "missing" must be seen on DEBOUNCE (2) consecutive polls (>= 2*POLL s)
#   before recovery, so a paused-but-open stream or a card mid-reprobe is never mistaken for a wedge.
#
# RECOVERY, default (CHORD_BRAILLE_AUDIO_RECOVERY=reboot): log the reason, `systemctl reboot`.
#   The device is back and speaking ~35 s later (RESULTS 2026-11-19 boot budget). A reboot loop is
#   impossible by construction: the boot check only restarts the ADSP, the runtime trigger needs a
#   stream that ran and then stalled, and each boot is a fresh incident.
# RECOVERY, experimental (=adsp; bounded by ATTEMPTS per incident; one journal line per step):
#   1. systemctl --user -M <user>@ stop chord-braille-aac   (remembering whether it was active)
#   2. echo stop > remoteproc/state; sleep 1; echo start   ← RESET THE BOARD on 2026-11-22
#   3. wait for the card to re-register (<= 15 s)
#   4. start the service again if it was active, wait for its stream to open and advance (<= 30 s)
#   If every attempt fails the script exits 1 and systemd restarts it (RestartSec) with a fresh
#   incident, so the ADSP is never hammered faster than ATTEMPTS per RestartSec.
#
# FORCE A TEST ON THE BOARD (no wedge needed). With the default policy THIS REBOOTS THE BOARD:
#   sudo touch /run/chord-braille-audio-recover ; journalctl -u chord-braille-audio-watchdog -f
#   Afterwards: journalctl -b -1 -u chord-braille-audio-watchdog   (the previous boot's story)
# READ-ONLY CHECKS (any user):
#   setup/unoq/audio-watchdog.sh --probe            # samples the live PCM twice, prints the verdict
#   setup/unoq/audio-watchdog.sh --check A B [C …]  # verdict from saved status files (tests/)
#   setup/unoq/audio-watchdog.sh --check-journal F  # 'wedged' / 'clean' from a journal dump
#   setup/unoq/audio-watchdog.sh --fn NAME ARGS…    # call one decision function (tests/)
set -u
RPROC=${CHORD_BRAILLE_ADSP_RPROC:-}
ASOUND=${CHORD_BRAILLE_ASOUND_DIR:-/proc/asound}
CARDS=${CHORD_BRAILLE_ASOUND_CARDS:-$ASOUND/cards}
NAME=${CHORD_BRAILLE_ALSA_NAME:-ArduinoImola}
GRACE=${CHORD_BRAILLE_AUDIO_GRACE_S:-8}      # after the ADSP is up; good boots need 0.5 s
ATTEMPTS=${CHORD_BRAILLE_AUDIO_ATTEMPTS:-2}
POLL=${CHORD_BRAILLE_AUDIO_POLL_S:-3}         # >= 3 s so a healthy stream moves >= 130k frames
DEBOUNCE=${CHORD_BRAILLE_AUDIO_DEBOUNCE:-2}   # consecutive frozen/missing polls before recovery
KERNEL_ARM=${CHORD_BRAILLE_AUDIO_KERNEL_ARM:-4} # polls a kernel q6adm error waits for an advancing stream
RECOVERY=${CHORD_BRAILLE_AUDIO_RECOVERY:-reboot}  # reboot | adsp (see header)
USER_NAME=${CHORD_BRAILLE_USER:-arduino}
UNIT=${CHORD_BRAILLE_AAC_UNIT:-chord-braille-aac.service}
FORCE_FILE=${CHORD_BRAILLE_AUDIO_FORCE_FILE:-/run/chord-braille-audio-recover}
CURSOR=${CHORD_BRAILLE_AUDIO_CURSOR:-/run/chord-braille-audio-watchdog.cursor}
KERNEL_PATTERN='q6adm.*DSP returned error'

log() { echo "audio watchdog: $*"; }
have_card() { grep -q "$NAME" "$CARDS" 2>/dev/null; }
status_path() { ls -d "$ASOUND"/"$NAME"*/pcm0p/sub0/status 2>/dev/null | head -n 1; }

# --- pure decision logic (tested from fixture files by tests/test_audio_watchdog.py) -------------

# read_status FILE -> "missing" | "closed" | "<STATE> <hw_ptr> <trigger_time>" | "idle"
read_status() {
  local f=$1
  [ -r "$f" ] || { echo missing; return; }
  awk -F': *' '
    NR==1 && $0 ~ /^closed/ { print "closed"; done=1; exit }
    /^state/        { s=$2 }
    /^hw_ptr/       { h=$2 }
    /^trigger_time/ { t=$2 }
    END { if (done) exit
          if (s == "") print "idle"; else printf "%s %s %s\n", s, (h==""?"-":h), (t==""?"-":t) }' "$f"
}

# judge FILE_A FILE_B  (two samples >= POLL s apart) -> advancing | frozen | closed | missing | idle
# A stream that was closed/missing/idle a poll ago and is RUNNING now has just opened: advancing.
judge() {
  local a b sa sb
  sa=$(read_status "$1"); sb=$(read_status "$2")
  case "$sb" in missing|closed|idle) echo "$sb"; return;; esac
  set -- $sb; b="$1 $2 $3"
  [ "$1" = RUNNING ] || { echo idle; return; }
  case "$sa" in missing|closed|idle) echo advancing; return;; esac
  set -- $sa; a="$1 $2 $3"
  [ "$a" = "$b" ] && echo frozen || echo advancing
}

# decide COUNT VERDICT -> "NEWCOUNT ACTION"; ACTION is 'recover' once a trigger verdict has been seen
# on DEBOUNCE consecutive polls, else 'wait'. Anything else resets the count.
decide() {
  local n=$1 v=$2
  case "$v" in
    frozen|missing) n=$((n + 1));;
    *) n=0;;
  esac
  [ "$n" -ge "$DEBOUNCE" ] && echo "$n recover" || echo "$n wait"
}

# kernel_decide ARMED VERDICT -> "NEWARMED ACTION". ARMED is the number of polls left to see the
# stream advance after a kernel q6adm error (0 = not armed). advancing -> disarm (wait); the
# countdown reaching 0 without it -> recover.
kernel_decide() {
  local armed=$1 v=$2
  [ "$armed" -gt 0 ] || { echo "0 wait"; return; }
  [ "$v" = advancing ] && { echo "0 wait"; return; }
  armed=$((armed - 1))
  [ "$armed" -le 0 ] && echo "0 recover" || echo "$armed wait"
}

# check_sequence F1 F2 [F3 …] -> the debounced outcome over consecutive pairs: 'recover' or the last
# pair's verdict. Two frozen samples alone = 'frozen' (one observation); three = 'recover'.
check_sequence() {
  local n=0 action=wait verdict prev=$1; shift
  for f in "$@"; do
    verdict=$(judge "$prev" "$f"); prev=$f
    set -- $(decide "$n" "$verdict"); n=$1; action=$2
    [ "$action" = recover ] && { echo recover; return; }
  done
  echo "$verdict"
}

# journal_wedged FILE -> 'wedged' if a kernel line matches the q6adm error, else 'clean'
journal_wedged() { grep -Eq "$KERNEL_PATTERN" "$1" 2>/dev/null && echo wedged || echo clean; }

case "${1:-}" in
  --check) shift; check_sequence "$@"; exit 0;;
  --check-journal) journal_wedged "$2"; exit 0;;
  --fn) shift; "$@"; exit 0;;
  --probe)
    p=$(status_path); [ -n "$p" ] || { echo "missing (no $NAME card under $ASOUND)"; exit 0; }
    t=$(mktemp -d); cp "$p" "$t/a"; sleep "$POLL"; cp "$p" "$t/b"
    echo "$p: $(read_status "$t/a") -> $(read_status "$t/b") : $(judge "$t/a" "$t/b")"; rm -rf "$t"; exit 0;;
  --help|-h) sed -n '2,/^set -u/p' "$0" | grep -v '^set -u' | sed 's/^# \{0,1\}//'; exit 0;;
esac

# --- board side ----------------------------------------------------------------------------------

if [ -z "$RPROC" ]; then
  for r in /sys/class/remoteproc/remoteproc*; do
    [ "$(cat "$r/name" 2>/dev/null)" = "adsp" ] && RPROC=$r
  done
fi
[ -n "$RPROC" ] || { log "no adsp remoteproc found; nothing to do"; exit 0; }

user_ctl() {  # user_ctl VERB … -> systemctl --user as $USER_NAME (needs linger; falls back to runuser)
  systemctl --user -M "$USER_NAME@" "$@" 2>/dev/null && return 0
  runuser -u "$USER_NAME" -- env XDG_RUNTIME_DIR="/run/user/$(id -u "$USER_NAME")" systemctl --user "$@"
}
new_kernel_lines() {  # prints kernel lines not seen before (cursor file keeps the position)
  journalctl -k -q --no-pager -o cat --cursor-file="$CURSOR" 2>/dev/null
}
restart_adsp() {
  echo stop > "$RPROC/state"; sleep 1
  echo start > "$RPROC/state"
}
wait_card() { for i in $(seq 1 60); do have_card && return 0; sleep 0.25; done; return 1; }
wait_stream() {  # the service's stream open and advancing within ~30 s
  local p t
  for i in $(seq 1 10); do
    sleep "$POLL"; p=$(status_path); [ -n "$p" ] || continue
    t=$(mktemp -d); cp "$p" "$t/a"; sleep "$POLL"; cp "$p" "$t/b"
    v=$(judge "$t/a" "$t/b"); rm -rf "$t"
    [ "$v" = advancing ] && return 0
  done
  return 1
}

# recover REASON -> 0 when the stream is back, 1 after ATTEMPTS failures. Default policy: a
# controlled reboot (does not return).
recover() {
  local reason=$1 n=0 was_active=no
  if [ "$RECOVERY" != adsp ]; then
    log "RECOVER ($reason): controlled reboot now — the in-place ADSP restart reset the board with the card bound (RESULTS 2026-11-22); set CHORD_BRAILLE_AUDIO_RECOVERY=adsp to retry it"
    sync; systemctl reboot; sleep 60; exit 1
  fi
  user_ctl is-active --quiet "$UNIT" && was_active=yes
  while [ "$n" -lt "$ATTEMPTS" ]; do
    n=$((n + 1))
    log "RECOVER ($reason) attempt $n/$ATTEMPTS: stopping $UNIT for $USER_NAME (was active: $was_active)"
    user_ctl stop "$UNIT" || log "  stop $UNIT failed (continuing)"
    log "  restarting ADSP $RPROC"
    restart_adsp
    if wait_card; then log "  card $NAME re-registered"; else log "  card $NAME NOT back after 15 s"; fi
    new_kernel_lines >/dev/null   # discard lines the restart itself produced
    if [ "$was_active" = yes ]; then
      log "  starting $UNIT"
      user_ctl start "$UNIT" || log "  start $UNIT failed"
      if wait_stream; then log "  stream RUNNING and advancing — recovered"; return 0; fi
      log "  stream not advancing after start"
    else
      have_card && { log "  card back; $UNIT left stopped as it was"; return 0; }
    fi
  done
  log "giving up after $ATTEMPTS attempts ($reason); exiting for systemd to retry later"
  return 1
}

# 1. wait for the ADSP itself (it comes up ~11 s after the kernel starts)
for i in $(seq 1 120); do
  [ "$(cat "$RPROC/state" 2>/dev/null)" = "running" ] && break
  sleep 0.25
done
# 2. give the good-boot path its time
booted=no
for i in $(seq 1 $((GRACE * 4))); do
  have_card && { log "card $NAME present (no action)"; booted=yes; break; }
  sleep 0.25
done
# 3. boot recovery: card missing
if [ "$booted" = no ]; then
  n=0
  while [ "$n" -lt "$ATTEMPTS" ]; do
    n=$((n + 1))
    log "card $NAME missing $GRACE s after the ADSP came up — restarting $RPROC (attempt $n/$ATTEMPTS)"
    restart_adsp
    if wait_card; then log "card $NAME present after ADSP restart (attempt $n)"; booted=yes; break; fi
  done
  [ "$booted" = yes ] || { log "card $NAME still missing after $ATTEMPTS ADSP restarts — giving up"; exit 1; }
fi

# 4. runtime: poll the stream, the card and the kernel log
new_kernel_lines >/dev/null        # start the cursor at "now"
log "watching $NAME pcm0p every ${POLL}s (frozen hw_ptr / missing card / kernel '$KERNEL_PATTERN')"
count=0; prev=""; last=""; armed=0
while :; do
  sleep "$POLL"
  if [ -e "$FORCE_FILE" ]; then
    rm -f "$FORCE_FILE"; log "forced recovery requested via $FORCE_FILE"
    recover forced || exit 1; count=0; prev=""; continue
  fi
  if new_kernel_lines | grep -Eq "$KERNEL_PATTERN"; then
    [ "$armed" -gt 0 ] || log "kernel: '$KERNEL_PATTERN' seen — recovering unless the stream advances within $KERNEL_ARM polls"
    armed=$KERNEL_ARM
  fi
  if ! have_card; then verdict=missing
  else
    p=$(status_path); cur=$(mktemp)
    if [ -n "$p" ]; then cp "$p" "$cur"; else : > "$cur"; fi
    if [ -n "$prev" ]; then verdict=$(judge "$prev" "$cur"); else verdict=first; fi
    rm -f "$prev" 2>/dev/null; prev=$cur
  fi
  set -- $(decide "$count" "$verdict"); count=$1; action=$2
  [ "$verdict" != "$last" ] && [ "$verdict" != advancing ] && [ "$verdict" != first ] && log "pcm0p: $verdict"
  last=$verdict
  if [ "$action" = recover ]; then
    log "pcm0p $verdict on $count consecutive polls (>= $((count * POLL)) s)"
    recover "stream-$verdict" || exit 1
    count=0; armed=0; rm -f "$prev" 2>/dev/null; prev=""; last=""; continue
  fi
  set -- $(kernel_decide "$armed" "$verdict"); armed=$1
  if [ "$2" = recover ]; then
    log "kernel q6adm error and pcm0p not advancing for $KERNEL_ARM polls (last: $verdict)"
    recover kernel-q6adm-error || exit 1
    count=0; armed=0; rm -f "$prev" 2>/dev/null; prev=""; last=""
  fi
done
