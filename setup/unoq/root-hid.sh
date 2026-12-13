#!/usr/bin/env bash
# The ROOT step for the USB keyboard alone (2026-12-02), for a board that already has the rest of root.sh:
#     ssh -t arduino@<board> 'sudo ~/chord_braille/setup/unoq/root-hid.sh'
# Installs the adbd.service drop-in (adbd-chord-braille-hid.conf: the keyboard joins adb's gadget in adbd's own
# setup/activate/reset) and chord-braille-hid-gadget.service (the watcher), both running setup/unoq/hid-gadget.sh.
# Idempotent: re-run it after pulling a new hid-gadget.sh. adbd itself is not restarted here (host role: nothing to
# do; on a computer the watcher restarts it if the gadget is wrong). root.sh does the same as part of a full setup.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/chord-braille-hid-gadget.service" > /etc/systemd/system/chord-braille-hid-gadget.service
mkdir -p /etc/systemd/system/adbd.service.d                        # the keyboard rides adbd's lifecycle (2026-12-03)
sed -e "s#@REPO@#$REPO#g" "$REPO/setup/unoq/adbd-chord-braille-hid.conf" > /etc/systemd/system/adbd.service.d/chord-braille-hid.conf
chmod 755 "$REPO/setup/unoq/hid-gadget.sh"
systemctl daemon-reload
systemctl enable chord-braille-hid-gadget.service
systemctl restart chord-braille-hid-gadget.service                 # picks up a new hid-gadget.sh on a re-run
sleep 1
echo "chord-braille-hid-gadget.service: $(systemctl is-active chord-braille-hid-gadget.service) (idles until a computer is on the USB-C cable)"
journalctl -u chord-braille-hid-gadget.service --no-pager -n 2 -o cat || true
