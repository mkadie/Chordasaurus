#!/usr/bin/env python3
"""Read what the chord_braille keyboard types, on the computer it is plugged into (any Linux host, stdlib only).

The bench stand-in for "the computer it is operating" (2026-12-02): the device's USB-C goes into this
machine's USB-A, the host enumerates a keyboard named after the gadget ("Arduino UNO Q - <hostname>"), and
this reads its key events straight from evdev and prints the text -- GRABBED (EVIOCGRAB), so the keystrokes
do not also land in whatever window has focus on this desktop. Each key press is timestamped by the kernel.

    tools/hostkeys.py --list                   # input devices and their event nodes
    tools/hostkeys.py                          # follow the first device whose name matches "UNO Q"
    tools/hostkeys.py --name "UNO Q" --seconds 30 --json out.json

Needs read access to /dev/input/event* (group `input` on Debian/Ubuntu).
"""
import argparse, fcntl, json, os, select, struct, sys, time

EVIOCGRAB = 0x40044590
EV_KEY = 0x01
EVENT_FMT = "llHHi"                 # struct input_event on 64-bit: tv_sec, tv_usec, type, code, value
EVENT_SIZE = struct.calcsize(EVENT_FMT)

# Linux keycodes (input-event-codes.h) -> (plain, shifted), US layout
_KEYS = {2: "1!", 3: "2@", 4: "3#", 5: "4$", 6: "5%", 7: "6^", 8: "7&", 9: "8*", 10: "9(", 11: "0)", 12: "-_",
         13: "=+", 15: "\t\t", 16: "qQ", 17: "wW", 18: "eE", 19: "rR", 20: "tT", 21: "yY", 22: "uU", 23: "iI",
         24: "oO", 25: "pP", 26: "[{", 27: "]}", 28: "\n\n", 30: "aA", 31: "sS", 32: "dD", 33: "fF", 34: "gG",
         35: "hH", 36: "jJ", 37: "kK", 38: "lL", 39: ";:", 40: "'\"", 41: "`~", 43: "\\|", 44: "zZ", 45: "xX",
         46: "cC", 47: "vV", 48: "bB", 49: "nN", 50: "mM", 51: ",<", 52: ".>", 53: "/?", 57: "  "}
KEY_BACKSPACE, KEY_LEFTSHIFT, KEY_RIGHTSHIFT, KEY_ESC = 14, 42, 54, 1
NAMES = {KEY_BACKSPACE: "⌫", KEY_ESC: "⎋", 28: "⏎", 15: "⇥"}


def devices():
    """[(name, /dev/input/eventN)] from /proc/bus/input/devices."""
    out, name = [], None
    try:
        text = open("/proc/bus/input/devices").read()
    except OSError:
        return out
    for ln in text.splitlines():
        if ln.startswith("N: Name="):
            name = ln.split("=", 1)[1].strip().strip('"')
        elif ln.startswith("H: Handlers=") and name is not None:
            for tok in ln.split("=", 1)[1].split():
                if tok.startswith("event"):
                    out.append((name, "/dev/input/" + tok))
            name = None
    return out


def decode(code, shift):
    pair = _KEYS.get(code)
    if pair is None:
        return None
    return pair[1 if shift else 0]


def main(argv=None):
    ap = argparse.ArgumentParser(description="print what a USB keyboard types, grabbed from evdev")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--name", default="UNO Q", help="substring of the input device name (default: UNO Q)")
    ap.add_argument("--device", help="an /dev/input/eventN to read instead of matching by name")
    ap.add_argument("--seconds", type=float, default=0, help="stop after this long (0 = until Ctrl-C)")
    ap.add_argument("--wait", type=float, default=60, help="seconds to wait for the device to appear")
    ap.add_argument("--no-grab", action="store_true", help="let the keystrokes reach the desktop too")
    ap.add_argument("--json", help="write every key press (host time, code, char) to this file at the end")
    a = ap.parse_args(argv)
    if a.list:
        for n, p in devices():
            print(f"{p}\t{n}")
        return 0
    path = a.device
    t_wait = time.time()
    while path is None:
        hits = [p for n, p in devices() if a.name.lower() in n.lower()]
        if hits:
            path = hits[0]
            break
        if time.time() - t_wait > a.wait:
            print(f"no input device named like {a.name!r} after {a.wait:.0f} s", file=sys.stderr)
            return 1
        time.sleep(0.5)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    if not a.no_grab:
        fcntl.ioctl(fd, EVIOCGRAB, 1)
    print(f"reading {path} ({'grabbed' if not a.no_grab else 'shared'}); typed text follows, '|' marks Enter",
          flush=True)
    shift, text, presses, t0 = False, "", [], time.time()
    try:
        while not a.seconds or time.time() - t0 < a.seconds:
            r, _, _ = select.select([fd], [], [], 0.25)
            if not r:
                continue
            buf = os.read(fd, EVENT_SIZE * 64)
            for i in range(0, len(buf) - EVENT_SIZE + 1, EVENT_SIZE):
                sec, usec, typ, code, val = struct.unpack_from(EVENT_FMT, buf, i)
                if typ != EV_KEY:
                    continue
                if code in (KEY_LEFTSHIFT, KEY_RIGHTSHIFT):
                    shift = val != 0
                    continue
                if val != 1:                                   # 1 = press (0 release, 2 autorepeat)
                    continue
                t = sec + usec / 1e6
                ch = decode(code, shift)
                if code == KEY_BACKSPACE:
                    text = text[:-1]; shown = NAMES[code]
                elif ch == "\n":
                    text += "\n"; shown = "|"
                elif ch is not None:
                    text += ch; shown = ch
                else:
                    shown = NAMES.get(code, f"<{code}>")
                presses.append({"t": t, "code": code, "char": ch})
                print(shown, end="", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        if not a.no_grab:
            try:
                fcntl.ioctl(fd, EVIOCGRAB, 0)
            except OSError:
                pass
        os.close(fd)
    print(f"\n--- {len(presses)} key presses; text as the host sees it:\n{text}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"device": path, "presses": presses, "text": text}, f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
