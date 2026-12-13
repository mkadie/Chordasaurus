#!/bin/sh
# chord_braille USB keyboard, root half (2026-12-02; rebuilt 2026-12-03 from the first bench boot's journal).
#
# The image's adbd.service builds the USB gadget `g1` (ffs.adb + acm.GS0) with `adbd-usb-gadget setup`
# (ExecStartPre), binds it with `activate` (ExecStartPost, Type=notify so adbd's descriptors are written) and tears
# it down with `reset` (ExecStopPost); Restart=always. The keyboard is a second FunctionFS function, `ffs.hid0`,
# served by the arduino user's aac/app/hidkbd.py (chord-braille-hid.service) at /dev/usb-ffs/hid0.
#
# Measured on clear_case 2026-12-03 (RESULTS): **adbd EXITS on FUNCTIONFS_UNBIND**, so the keyboard can never be
# added by unbinding a gadget adbd has bound; and `reset` dies at `rmdir configs/c.1` while ffs.hid0 is linked,
# after which every `setup` fails ("ln: configs/c.1/ffs.adb: Invalid argument") until systemd gives up. So the
# keyboard rides adbd's own lifecycle, through the drop-in adbd.service.d/chord-braille-hid.conf:
#
#   hid-gadget.sh prepare    ExecStartPre, after adbd's setup: link ffs.hid0 into c.1, mount it for uid 1000
#   hid-gadget.sh activate   replaces adbd's activate: wait for adb's and the keyboard's descriptors, bind both;
#                            keyboard daemon not ready in HID_WAIT_S -> unlink it and bind adb alone
#   hid-gadget.sh reset      replaces adbd's reset: unbind, unlink ffs.hid0, then run adbd's own reset
#   hid-gadget.sh [watch]    chord-braille-hid-gadget.service: if, with a UDC present, the gadget stays wrong
#                            (no g1, not bound, adbd down, or keyboard ready but not linked), restart adbd
#
# A keyboard-daemon restart closes its ep0, the kernel unbinds the whole gadget, adbd exits and systemd restarts
# it through prepare/activate: one USB reconnect for the computer, adb and keyboard both back.
# No controller (host role: hub, dongle, nothing on USB-C) -> every mode does nothing. Never fails adbd's start
# on the keyboard's account.
G=${CHORD_BRAILLE_HID_GADGET:-/sys/kernel/config/usb_gadget/g1}
UDC_DIR=${CHORD_BRAILLE_HID_UDC_DIR:-/sys/class/udc}
MNT=${CHORD_BRAILLE_HID_MOUNT:-/dev/usb-ffs/hid0}
ADB_MNT=${CHORD_BRAILLE_ADB_MOUNT:-/dev/usb-ffs/adb}
ADBD_GADGET=${CHORD_BRAILLE_ADBD_GADGET:-/usr/lib/android-sdk/platform-tools/adbd-usb-gadget}
SYSTEMCTL=${CHORD_BRAILLE_SYSTEMCTL:-systemctl}
OWNER=${CHORD_BRAILLE_HID_UID:-1000}
ADB_WAIT_S=${CHORD_BRAILLE_ADB_WAIT_S:-10}
HID_WAIT_S=${CHORD_BRAILLE_HID_WAIT_S:-25}
NO_G1_S=${CHORD_BRAILLE_HID_NO_G1_S:-10}      # UDC but no gadget at all (adbd started in host role)
WRONG_S=${CHORD_BRAILLE_HID_WRONG_S:-45}      # > ADB_WAIT_S + HID_WAIT_S: never cut into a running activate
RESTART_GAP_S=${CHORD_BRAILLE_HID_RESTART_GAP_S:-60}
log() { echo "hid-gadget: $*"; }

udc_now() { ls "$UDC_DIR" 2>/dev/null | head -1; }
bound_now() { cat "$G/UDC" 2>/dev/null; }
mounted() { [ -n "$CHORD_BRAILLE_HID_NOMOUNT" ] || grep -q " $MNT functionfs " /proc/mounts; }
linked() { [ -e "$G/configs/c.1/ffs.hid0" ] || [ -L "$G/configs/c.1/ffs.hid0" ]; }
wait_for() { n=0; while [ ! -e "$1" ] && [ "$n" -lt "$2" ]; do sleep 1; n=$((n + 1)); done; [ -e "$1" ]; }

prepare() {
  [ -n "$(udc_now)" ] && [ -d "$G/configs/c.1" ] || exit 0
  mkdir -p "$G/functions/ffs.hid0" || { log "cannot create ffs.hid0 (usb_f_fs missing?)"; exit 0; }
  mkdir -p "$MNT"
  mounted || mount -t functionfs hid0 "$MNT" -o uid="$OWNER",gid="$OWNER" || { log "mount failed"; exit 0; }
  linked || ln -s "$G/functions/ffs.hid0" "$G/configs/c.1/ffs.hid0" || log "cannot link ffs.hid0"
  log "prepare: ffs.hid0 in g1 beside adb, FunctionFS at $MNT"
  exit 0
}

activate() {
  udc=$(udc_now); [ -n "$udc" ] && [ -d "$G/configs/c.1" ] || exit 0
  [ -n "$(bound_now)" ] && exit 0
  wait_for "$ADB_MNT/ep1" "$ADB_WAIT_S" || log "adb's descriptors not seen in ${ADB_WAIT_S}s; binding anyway"
  if linked; then
    if wait_for "$MNT/ep1" "$HID_WAIT_S"; then
      if echo "$udc" > "$G/UDC" 2>/dev/null; then log "activate: bound $udc with adb + keyboard"; exit 0; fi
      log "activate: bind with the keyboard refused; retrying with adb alone"
    else
      log "activate: keyboard daemon not ready in ${HID_WAIT_S}s; binding adb alone (the watcher re-adds it)"
    fi
    rm -f "$G/configs/c.1/ffs.hid0"
  fi
  if echo "$udc" > "$G/UDC"; then log "activate: bound $udc with adb alone"; exit 0; fi
  exit 1                                       # as adbd's own activate: systemd restarts adbd
}

reset() {
  [ -n "$(bound_now)" ] && echo "" > "$G/UDC" 2>/dev/null
  rm -f "$G/configs/c.1/ffs.hid0"
  "$ADBD_GADGET" reset; rc=$?
  log "reset: keyboard unlinked, adbd-usb-gadget reset exit $rc"
  exit 0
}

watch() {
  wrong_since=""; why=""; last_restart=0
  while :; do
    now=$(date +%s); udc=$(udc_now); bad=""
    if [ -z "$udc" ]; then bad=""
    elif [ ! -d "$G/configs/c.1" ]; then bad="no gadget g1"; limit=$NO_G1_S
    elif [ "$($SYSTEMCTL is-active adbd.service 2>/dev/null)" != active ]; then bad="adbd not active"; limit=$WRONG_S
    elif [ -z "$(bound_now)" ]; then bad="g1 not bound"; limit=$WRONG_S
    elif [ -e "$MNT/ep1" ] && ! linked; then bad="keyboard ready but not in g1"; limit=$WRONG_S
    fi
    if [ -z "$bad" ]; then wrong_since=""; why=""
    else
      [ "$bad" = "$why" ] || { wrong_since=$now; why=$bad; }
      if [ $((now - wrong_since)) -ge "$limit" ] && [ $((now - last_restart)) -ge "$RESTART_GAP_S" ]; then
        log "UDC $udc: $bad for $((now - wrong_since))s; restarting adbd (prepare/activate rebuild the gadget)"
        $SYSTEMCTL reset-failed adbd.service 2>/dev/null; $SYSTEMCTL restart adbd.service
        last_restart=$(date +%s); wrong_since=""; why=""
      fi
    fi
    [ -n "$CHORD_BRAILLE_HID_ONCE" ] && return 0
    sleep 2
  done
}

case "${1:-watch}" in
  prepare) prepare ;;
  activate) activate ;;
  reset) reset ;;
  watch) watch ;;
  *) echo "usage: $0 [prepare|activate|reset|watch]"; exit 2 ;;
esac
