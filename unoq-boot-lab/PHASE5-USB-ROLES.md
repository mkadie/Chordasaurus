# Phase 5 — UNO Q USB roles (gates the braille device's no-bridge design)

Added 2026-10-07. Companion to README.md. Same rules: label every run, raw logs to results/.

The braille device keeps the RP2350 off-board. That only works if the UNO Q's own USB-C can:
**(a)** be a USB HID keyboard to a PC (device mode), and **(b)** host an external steno keyboard
(host mode). Neither is documented for the UNO Q. Both are publishable on their own:
"UNO Q as a USB keyboard" is a post people will search for.

## 5a. HID gadget alongside adb (device mode)

Inspect first — adb already uses the USB gadget, and breaking it breaks App Lab.

```
ls /sys/kernel/config/usb_gadget/           # existing gadget name, e.g. g1
G=/sys/kernel/config/usb_gadget/<name>
ls $G/functions $G/configs; cat $G/UDC       # record all of this to results/phase5/
```

If adb is configfs/functionfs, add a HID function (back up the tree first):

```
UDC=$(cat $G/UDC); echo "" > $G/UDC
mkdir $G/functions/hid.usb0
echo 1 > $G/functions/hid.usb0/protocol      # keyboard
echo 1 > $G/functions/hid.usb0/subclass      # boot interface
echo 8 > $G/functions/hid.usb0/report_length
echo -ne '\x05\x01\x09\x06\xa1\x01\x05\x07\x19\xe0\x29\xe7\x15\x00\x25\x01\x75\x01\x95\x08\x81\x02\x95\x01\x75\x08\x81\x03\x95\x05\x75\x01\x05\x08\x19\x01\x29\x05\x91\x02\x95\x01\x75\x03\x91\x03\x95\x06\x75\x08\x15\x00\x25\x65\x05\x07\x19\x00\x29\x65\x81\x00\xc0' > $G/functions/hid.usb0/report_desc
ln -s $G/functions/hid.usb0 $G/configs/<config>/   # use the existing config dir name
echo $UDC > $G/UDC
# type 'a': press, release
echo -ne '\0\0\x04\0\0\0\0\0' > /dev/hidg0; echo -ne '\0\0\0\0\0\0\0\0' > /dev/hidg0
```

Record: does the PC see a keyboard **and** adb still work? Time from VBUS to HID enumeration
(host: `udevadm monitor --udev --subsystem-match=hid` timestamps vs power-on). Persist as a
systemd unit only after it works by hand.

If adb is not configfs (vendor gadget driver), stop and log what it is — that changes the plan.

## 5b. Host mode (external steno keyboard)

- USB-C OTG adapter + a plain USB keyboard: `lsusb`, `dmesg -w`. Does it enumerate?
- Then a steno keyboard (Gemini PR / TX Bolt serial, or NKRO HID): which interface appears?
- Unplug and plug into the PC: does the port fall back to device mode on its own (DRP), or
  does it need a manual role switch (`/sys/class/usb_role/*/role`, `/sys/class/typec/*`)?

## 5c. VBUS in host mode

- On battery with no PC: does the UNO Q source VBUS to the steno keyboard? Measure the voltage
  and how much current it supplies before it droops.
- This decides whether the device needs its own 5 V boost for host mode.

## Outcome table (fill in)

| test | result | notes |
|---|---|---|
| 5a HID + adb coexist | | |
| 5a HID enumerate time from VBUS | | |
| 5b host enumerates keyboard | | |
| 5b DRP auto role switch | | |
| 5c VBUS sourced on battery | | |
