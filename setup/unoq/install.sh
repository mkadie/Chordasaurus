#!/usr/bin/env bash
# chord_braille bring-up on the UNO Q (Debian side), as user `arduino`, from the repo root:
#     setup/unoq/install.sh            # packages, Piper + voices, libraries, service, launcher
#     setup/unoq/install.sh --stress   # also build the synthetic 10k load-test tree
# Safe to re-run. Touches only: apt packages, ~/.local/share/chord_braille, ~/.cache/chord_braille,
# ~/.config/systemd/user, ~/.local/share/applications. Nothing in the App Lab / arduino-router setup.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DATA="$HOME/.local/share/chord_braille"
VENV="$DATA/venv"
VOICES="$DATA/voices"
PORT="${CHORD_BRAILLE_PORT:-5057}"
VOICE="${CHORD_BRAILLE_VOICE:-en_US-lessac-medium}"
STRESS=0; [[ "${1:-}" == "--stress" ]] && STRESS=1
# SUDO=: skips the root steps (apt, linger) when they were already done as root, e.g. over adb
# from the dev machine, so the rest can run non-interactively over ssh.
SUDO="${SUDO:-sudo}"

say() { printf '\n== %s\n' "$*"; }

say "system"
uname -m; free -h | head -2; df -h "$HOME" | tail -1
[[ "$(uname -m)" == "aarch64" ]] || echo "warning: not aarch64 — fine for a PC test run"

say "apt packages"
$SUDO apt-get update -q
$SUDO apt-get install -y -q python3-venv python3-pip python3-pygame python3-louis liblouis-data liblouis-bin \
    espeak-ng alsa-utils fonts-dejavu-core evtest python3-pytest curl

say "Python venv (system site packages for pygame + louis) and Piper"
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q "piper-tts[http]==1.8.0"
"$VENV/bin/python" -c "import piper, onnxruntime, pygame, louis; print('piper', 'ok', 'onnxruntime', onnxruntime.__version__)"

say "voices -> $VOICES"
mkdir -p "$VOICES"
"$VENV/bin/python" -m piper.download_voices "$VOICE" en_US-lessac-low --data-dir "$VOICES"
ls -la "$VOICES"

say "libraries"
cd "$REPO/aac/library"
python3 build_library.py general-adult.lib event-au2027.lib hs-words.lib math.lib
if [[ $STRESS == 1 ]]; then python3 make_stress.py && python3 build_library.py stress-10k.lib || true; fi
cd "$REPO"

say "Piper service (systemd --user, starts at boot via linger)"
mkdir -p "$HOME/.config/systemd/user"
sed -e "s#@VENV@#$VENV#g" -e "s#@VOICES@#$VOICES#g" -e "s#@VOICE@#$VOICE#g" -e "s#@PORT@#$PORT#g" \
    "$REPO/setup/unoq/chord-braille-piper.service" > "$HOME/.config/systemd/user/chord-braille-piper.service"
systemctl --user daemon-reload
systemctl --user enable --now chord-braille-piper.service
$SUDO loginctl enable-linger "$USER"
for i in $(seq 1 60); do curl -fs "http://127.0.0.1:$PORT/info" >/dev/null && break; sleep 1; done
curl -fs "http://127.0.0.1:$PORT/info" | head -c 300; echo

if [ -f /usr/lib/systemd/user/pipewire.service ]; then
  say "PipeWire is installed on this image (device 2's, 2026-11-21): NOT installing the stub units, they would shadow the real ones"
else
  say "PipeWire stub units (arduino-app-cli retries 'systemctl --user start pipewire...' for 15 s per app start without them; see pipewire-stub/README.md)"
  cp "$REPO"/setup/unoq/pipewire-stub/*.socket "$REPO"/setup/unoq/pipewire-stub/*.service "$HOME/.config/systemd/user/"
  systemctl --user daemon-reload
  systemctl --user enable --now pipewire.socket pipewire-pulse.socket wireplumber.service
fi

say "ALSA default device = the codec BY NAME (card 0 on device 1, card 2 on device 2's image, 2026-11-21)"
if [ ! -f "$HOME/.asoundrc" ]; then
  cat > "$HOME/.asoundrc" <<'ASOUND'
# chord_braille: ALSA "default" = the UNO Q codec by NAME (its index differs between images);
# plug adds rate/format conversion. PipeWire, where installed, is unaffected (it opens hw: itself).
pcm.!default { type plug; slave.pcm "hw:ArduinoImolaHPH,0" }
ctl.!default { type hw; card ArduinoImolaHPH }
ASOUND
  echo "wrote ~/.asoundrc"
else
  echo "~/.asoundrc exists, left alone"
fi

say "AAC device service (headless: keys -> speech out of the speaker, from boot)"
sed -e "s#@VENV@#$VENV#g" -e "s#@REPO@#$REPO#g" -e "s#@PORT@#$PORT#g" \
    "$REPO/setup/unoq/chord-braille-aac.service" > "$HOME/.config/systemd/user/chord-braille-aac.service"
systemctl --user daemon-reload
systemctl --user enable --now chord-braille-aac.service

say "USB keyboard daemon (FunctionFS HID; idles unless the board is plugged into a computer and the Keyboard setting is on)"
sed -e "s#@VENV@#$VENV#g" -e "s#@REPO@#$REPO#g" \
    "$REPO/setup/unoq/chord-braille-hid.service" > "$HOME/.config/systemd/user/chord-braille-hid.service"
systemctl --user daemon-reload
systemctl --user enable --now chord-braille-hid.service

say "audio watchdog (root unit, long-running: ADSP restart when the card is missing at boot or the stream freezes; RESULTS 2026-11-19, 2026-11-21)"
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/chord-braille-audio-watchdog.service" > /tmp/chord-braille-audio-watchdog.service
$SUDO install -m 644 /tmp/chord-braille-audio-watchdog.service /etc/systemd/system/chord-braille-audio-watchdog.service
$SUDO systemctl daemon-reload
$SUDO systemctl enable --now chord-braille-audio-watchdog.service

say "CPU governor performance from boot (root unit; the image reverts to schedutil every boot)"
$SUDO install -m 644 "$REPO/setup/unoq/chord-braille-performance.service" /etc/systemd/system/chord-braille-performance.service
$SUDO systemctl daemon-reload
$SUDO systemctl enable --now chord-braille-performance.service

say "root unit: USB keyboard gadget (adds ffs.hid0 to the adb gadget and binds it when a computer is on the cable)"
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/chord-braille-hid-gadget.service" > /tmp/chord-braille-hid-gadget.service
$SUDO install -m 644 /tmp/chord-braille-hid-gadget.service /etc/systemd/system/chord-braille-hid-gadget.service
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/adbd-chord-braille-hid.conf" > /tmp/adbd-chord-braille-hid.conf
$SUDO install -D -m 644 /tmp/adbd-chord-braille-hid.conf /etc/systemd/system/adbd.service.d/chord-braille-hid.conf
$SUDO systemctl daemon-reload
$SUDO systemctl enable --now chord-braille-hid-gadget.service

say "boot-time services the device does not need (reversible: systemctl enable them again; RESULTS 2026-11-19)"
$SUDO systemctl disable --now fwupd-refresh.timer fwupd.service ModemManager.service blueman-mechanism.service udisks2.service 2>/dev/null || true

say "launcher"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/chord_braille.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=chord_braille
Exec=env CHORD_BRAILLE_PIPER=http://127.0.0.1:$PORT $VENV/bin/python $REPO/aac/app/main.py
Terminal=false
Categories=Accessibility;
EOF

say "tests"
"$VENV/bin/python" -m pytest -q "$REPO/tests" || echo "tests failed — see above"

say "done"
cat <<EOF
Run:        $VENV/bin/python $REPO/aac/app/main.py        (F11 fullscreen, Ctrl+Q quit)
Benchmark:  $VENV/bin/python $REPO/bin/precache --limit 50
Fill cache: $VENV/bin/python $REPO/bin/precache -j 2
Audio out:  aplay -l   (pick the USB/HDMI device; see docs/BRINGUP-UNOQ.md)
EOF
