#!/usr/bin/env bash
# Build the STM32 firmware on the DEV MACHINE for "Immediate" startup mode and copy the artifacts to the
# board, where bin/flash-immediate writes them. Measured 2026-11-19 (RESULTS 14:03): arduino-app-cli
# always compiles with wait_linux_boot=app (MCU released only when the app starts, ~50 s after power)
# and reflashes at every app start; a sketch-less App Lab app leaves the MCU alone, so the firmware
# is built and flashed outside the daemon.
#
#   tools/fw/build.sh                 # build + scp to <board>:/tmp/fw   (device 1: ST7789 FPC panel)
#   TFT=st7735 tools/fw/build.sh      # device 2: 1.8" ST7735 128x160 module on the ALI header (-DTFT_DEFAULT_ST7735, .build/fw-st7735)
#   tools/fw/build.sh --no-copy       # build only
#   BOARD=192.168.4.92 tools/fw/build.sh
#   then:  ./hil raw '~/chord_braille/bin/flash-immediate /tmp/fw'
#
# Needs arduino-cli + the arduino:zephyr core here, and the Router Bridge library set that the
# daemon keeps in ~/.arduino15/internal (copied/linked into ~/Arduino/libraries; tests/test_firmware.py
# uses the same six).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SKETCH="${SKETCH:-$ROOT/firmware/chord-braille}"
MODE="${MODE:-no}"                                  # wait_linux_boot: no = Immediate, app = daemon's default, yes = wait for Linux
TFT="${TFT:-st7789}"                                # st7789 (device 1, FPC panel) | st7735 (device 2, 1.8" module): the panel the firmware inits when none answers
case "$TFT" in st7789) FLAGS="";; st7735) FLAGS="-DTFT_DEFAULT_ST7735";; *) echo "TFT must be st7789 or st7735"; exit 1;; esac
OUT="${OUT:-$ROOT/.build/fw${FLAGS:+-$TFT}}"
LIBS="${LIBS:-$HOME/Arduino/libraries}"
BOARD="${BOARD:-$(getent hosts uno-q.local 2>/dev/null | awk '{print $1}' || true)}"   # || true: with pipefail an unresolved name killed even --no-copy builds (2026-11-21)
mkdir -p "$OUT"
cmd=(arduino-cli compile --fqbn "arduino:zephyr:unoq:wait_linux_boot=$MODE" --build-path "$OUT")
[ -n "$FLAGS" ] && cmd+=(--build-property "build.extra_flags=$FLAGS")
for l in Arduino_RouterBridge Arduino_RPClite MsgPack ArxContainer ArxTypeTraits DebugLog; do cmd+=(--library "$LIBS/$l"); done
echo "== build $SKETCH (startup mode: $MODE, default panel: $TFT) -> $OUT"
"${cmd[@]}" "$SKETCH" | grep -E "Sketch uses|Global variables|error" || true
ls -la "$OUT"/chord-braille.ino.elf-zsk.bin
grep -o '#define FW_VERSION "[^"]*"' "$SKETCH/chord-braille.ino" || true
if [ "${1:-}" != "--no-copy" ]; then
  [ -n "$BOARD" ] || { echo "no board address (uno-q.local not resolving); set BOARD="; exit 1; }
  ssh -o BatchMode=yes "arduino@$BOARD" 'mkdir -p /tmp/fw'
  scp -q "$OUT"/chord-braille.ino.elf-zsk.bin "$OUT"/chord-braille.ino.elf "$OUT"/chord-braille.ino.bin "arduino@$BOARD:/tmp/fw/"
  echo "== copied to arduino@$BOARD:/tmp/fw  — now: ./hil raw '~/chord_braille/bin/flash-immediate /tmp/fw'"
fi
