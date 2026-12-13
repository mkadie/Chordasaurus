#!/usr/bin/env bash
# The ROOT half of the UNO Q setup in one sudo session (written 2026-11-21 for device 2, whose
# image no longer opens adb over TCP, so there is no root shell without a password). Idempotent.
# Afterwards the user half runs non-interactively: `SUDO=: setup/unoq/install.sh`.
#
#   from the dev machine:  ssh -t arduino@<board> 'sudo ~/chord_braille/setup/unoq/root.sh [new-hostname]'
#
# Does exactly what install.sh would do with sudo: apt packages, linger, the two root units
# (audio watchdog, performance governor), the boot-time services the device does not need
# (RESULTS 2026-11-19, all reversible), plus an optional hostname (two boards on one LAN).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
USER_NAME="${SUDO_USER:-arduino}"
NEW_HOST="${1:-}"
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
say() { printf '\n== %s\n' "$*"; }

if [ -n "$NEW_HOST" ] && [ "$(hostname)" != "$NEW_HOST" ]; then
  say "hostname $(hostname) -> $NEW_HOST"
  hostnamectl set-hostname "$NEW_HOST"
  grep -q '^127\.0\.1\.1' /etc/hosts && sed -i "s/^127\.0\.1\.1.*/127.0.1.1\t$NEW_HOST/" /etc/hosts || echo -e "127.0.1.1\t$NEW_HOST" >> /etc/hosts
  systemctl restart avahi-daemon 2>/dev/null || true
fi

say "apt packages"
apt-get update -q
apt-get install -y -q python3-venv python3-pip python3-pygame python3-louis liblouis-data liblouis-bin \
    espeak-ng alsa-utils fonts-dejavu-core evtest python3-pytest curl rsync

say "linger for $USER_NAME (user services run from boot)"
loginctl enable-linger "$USER_NAME"

say "root units: audio watchdog (long-running: missing card at boot, frozen stream at runtime), performance governor, USB keyboard gadget"
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/chord-braille-audio-watchdog.service" > /etc/systemd/system/chord-braille-audio-watchdog.service
install -m 644 "$REPO/setup/unoq/chord-braille-performance.service" /etc/systemd/system/chord-braille-performance.service
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/chord-braille-hid-gadget.service" > /etc/systemd/system/chord-braille-hid-gadget.service
mkdir -p /etc/systemd/system/adbd.service.d
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/adbd-chord-braille-hid.conf" > /etc/systemd/system/adbd.service.d/chord-braille-hid.conf
chmod 755 "$REPO/setup/unoq/hid-gadget.sh"
systemctl daemon-reload
systemctl enable --now chord-braille-audio-watchdog.service
systemctl enable --now chord-braille-performance.service
systemctl enable --now chord-braille-hid-gadget.service      # idles unless a computer is on the USB-C cable (2026-12-02)

say "boot-time services the device does not need (reversible: systemctl enable them again)"
systemctl disable --now fwupd-refresh.timer fwupd.service ModemManager.service blueman-mechanism.service udisks2.service 2>/dev/null || true

say "done: hostname=$(hostname) governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) linger=$(loginctl show-user "$USER_NAME" -p Linger --value 2>/dev/null)"
