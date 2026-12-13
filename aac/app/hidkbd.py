"""USB keyboard without a kernel HID function: the device types into the computer it is plugged into.

T-Rex 2026-12-02: "get HID keyboard input as a menu option to work with the other input methods ... in this
mode it would be plugged directly into the computer it is operating."

This kernel has no `f_hid` (RESULTS 2026-10-06), but FunctionFS (`usb_f_fs`, present) lets a process define a
USB function from userspace: write the descriptors to `ep0`, answer the control requests the host sends to the
interface, and write 8-byte boot-keyboard reports to `ep1`. That is all a USB keyboard is. The composite gadget
is the image's own adb gadget `g1` (adbd-usb-gadget: ffs.adb + acm); setup/unoq/hid-gadget.sh (root) adds
`ffs.hid0` to it, mounts the FunctionFS instance at MOUNT for user 1000 and (re)binds the controller once both
functions are ready, so App Lab's adb keeps working on the same cable the keystrokes travel.

Two roles in one file, both stdlib only:

  * the daemon (`python hidkbd.py`, chord-braille-hid.service as the arduino user): waits for MOUNT/ep0 to
    appear, serves the function, and takes text to type over UDP 127.0.0.1:PORT as JSON lines
    {"text": "hello\\b\\n"}: \\b = Backspace, \\n = Enter, \\t = Tab. {"ping": 1} answers with its state.
  * KeyboardClient, used by device.py: `type(text)` sends that datagram. Nothing to open, nothing to fail
    when no daemon runs -- on a power bank with no computer the datagrams simply go nowhere.

Only US-layout ASCII (plus a few typographic look-alikes) is typed; anything else is skipped and counted.
A boot-protocol keyboard has no way to type a character the host's layout does not have.

Measured on the clear unit (uno-q2) plugged into the Ventuno Q: see RESULTS.md 2026-12-02.
"""
import collections, json, os, select, socket, struct, sys, threading, time

MOUNT = "/dev/usb-ffs/hid0"
PORT = 5059

# ---- FunctionFS ABI (include/uapi/linux/usb/functionfs.h) ---------------------------------------------
DESCRIPTORS_MAGIC_V2 = 3
STRINGS_MAGIC = 2
HAS_FS_DESC, HAS_HS_DESC, ALL_CTRL_RECIP = 1, 2, 64
EV_BIND, EV_UNBIND, EV_ENABLE, EV_DISABLE, EV_SETUP, EV_SUSPEND, EV_RESUME = range(7)
EV_NAMES = ("bind", "unbind", "enable", "disable", "setup", "suspend", "resume")
EVENT_SIZE = 12                     # struct usb_functionfs_event: 8-byte setup packet, u8 type, 3 pad

# ---- USB / HID constants -------------------------------------------------------------------------------
DT_INTERFACE, DT_ENDPOINT, DT_HID, DT_REPORT = 0x04, 0x05, 0x21, 0x22
REQ_GET_DESCRIPTOR = 0x06
HID_GET_REPORT, HID_GET_IDLE, HID_GET_PROTOCOL, HID_SET_REPORT, HID_SET_IDLE, HID_SET_PROTOCOL = 1, 2, 3, 9, 10, 11
DIR_IN, TYPE_MASK, TYPE_STANDARD, TYPE_CLASS = 0x80, 0x60, 0x00, 0x20
REPORT_LEN = 8                      # modifiers, reserved, 6 keys

# The standard boot-protocol keyboard report descriptor (HID 1.11 appendix E.6), 63 bytes.
REPORT_DESC = bytes([
    0x05, 0x01,        # Usage Page (Generic Desktop)
    0x09, 0x06,        # Usage (Keyboard)
    0xA1, 0x01,        # Collection (Application)
    0x05, 0x07,        #   Usage Page (Key Codes)
    0x19, 0xE0,        #   Usage Minimum (224: Left Control)
    0x29, 0xE7,        #   Usage Maximum (231: Right GUI)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x01,        #   Logical Maximum (1)
    0x75, 0x01,        #   Report Size (1)
    0x95, 0x08,        #   Report Count (8)
    0x81, 0x02,        #   Input (Data, Variable, Absolute): modifier byte
    0x95, 0x01,        #   Report Count (1)
    0x75, 0x08,        #   Report Size (8)
    0x81, 0x03,        #   Input (Constant): reserved byte
    0x95, 0x05,        #   Report Count (5)
    0x75, 0x01,        #   Report Size (1)
    0x05, 0x08,        #   Usage Page (LEDs)
    0x19, 0x01,        #   Usage Minimum (Num Lock)
    0x29, 0x05,        #   Usage Maximum (Kana)
    0x91, 0x02,        #   Output (Data, Variable, Absolute): LED report
    0x95, 0x01,        #   Report Count (1)
    0x75, 0x03,        #   Report Size (3)
    0x91, 0x03,        #   Output (Constant): LED padding
    0x95, 0x06,        #   Report Count (6)
    0x75, 0x08,        #   Report Size (8)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x65,        #   Logical Maximum (101)
    0x05, 0x07,        #   Usage Page (Key Codes)
    0x19, 0x00,        #   Usage Minimum (0)
    0x29, 0x65,        #   Usage Maximum (101)
    0x81, 0x00,        #   Input (Data, Array): 6 key codes
    0xC0,              # End Collection
])


def hid_descriptor():
    """The 9-byte class descriptor the host reads with GET_DESCRIPTOR(HID) and expects after the interface."""
    return struct.pack("<BBHBBBH", 9, DT_HID, 0x0111, 0, 1, DT_REPORT, len(REPORT_DESC))


def _interface_descs(hs):
    iface = struct.pack("<BBBBBBBBB", 9, DT_INTERFACE, 0, 0, 1, 0x03, 0x01, 0x01, 1)   # HID, boot, keyboard, string 1
    # interrupt IN, 8 bytes; bInterval: full speed = ms, high speed = 2^(n-1) x 125 us -> 7 = 8 ms
    ep = struct.pack("<BBBBHB", 7, DT_ENDPOINT, 0x81, 0x03, REPORT_LEN, 7 if hs else 8)
    return iface + hid_descriptor() + ep


def descriptors():
    """What the daemon writes first to ep0: v2 header, full- and high-speed descriptor sets, and the flag that
    asks the kernel to forward every control request aimed at this interface (the HID report descriptor read
    and the class requests are the function's business, not libcomposite's)."""
    fs, hs = _interface_descs(False), _interface_descs(True)
    body = struct.pack("<II", 3, 3) + fs + hs              # fs_count, hs_count: interface, hid, endpoint
    head = struct.pack("<III", DESCRIPTORS_MAGIC_V2, 12 + len(body), HAS_FS_DESC | HAS_HS_DESC | ALL_CTRL_RECIP)
    return head + body


def strings(name="chord_braille keyboard"):
    """The second write to ep0: one language (US English), one string (the interface name)."""
    s = name.encode("utf-8") + b"\0"
    body = struct.pack("<H", 0x0409) + s
    return struct.pack("<IIII", STRINGS_MAGIC, 16 + len(body), 1, 1) + body


def parse_events(buf):
    """ep0 reads return whole events: [(type, (bRequestType, bRequest, wValue, wIndex, wLength) or None)]."""
    out = []
    for i in range(0, len(buf) - EVENT_SIZE + 1, EVENT_SIZE):
        bmRequestType, bRequest, wValue, wIndex, wLength = struct.unpack_from("<BBHHH", buf, i)
        kind = buf[i + 8]
        out.append((kind, (bmRequestType, bRequest, wValue, wIndex, wLength) if kind == EV_SETUP else None))
    return out


class Control:
    """The control-request state machine, pure: setup(...) -> ("write", data) | ("read", n) | ("stall",).
    FunctionFS semantics: an IN request is answered by writing its data to ep0; an OUT request by reading
    wLength bytes (0 = plain acknowledgement); the wrong direction stalls it, which is how "unsupported" is said."""

    def __init__(self):
        self.leds = 0          # last LED output report from the host (Caps/Num lock state), informational
        self.idle = 0
        self.protocol = 1      # report protocol (a boot keyboard's reports are identical either way)

    def setup(self, bmRequestType, bRequest, wValue, wIndex, wLength):
        is_in = bool(bmRequestType & DIR_IN)
        rtype = bmRequestType & TYPE_MASK
        if rtype == TYPE_STANDARD and is_in and bRequest == REQ_GET_DESCRIPTOR:
            dtype = wValue >> 8
            if dtype == DT_REPORT:
                return ("write", REPORT_DESC[:wLength])
            if dtype == DT_HID:
                return ("write", hid_descriptor()[:wLength])
            return ("stall",)
        if rtype == TYPE_CLASS:
            if is_in:
                if bRequest == HID_GET_REPORT:
                    return ("write", bytes(min(wLength, REPORT_LEN)))
                if bRequest == HID_GET_IDLE:
                    return ("write", bytes([self.idle])[:wLength])
                if bRequest == HID_GET_PROTOCOL:
                    return ("write", bytes([self.protocol])[:wLength])
                return ("stall",)
            if bRequest == HID_SET_REPORT:
                return ("read", wLength)
            if bRequest == HID_SET_IDLE:
                self.idle = wValue >> 8
                return ("read", 0)
            if bRequest == HID_SET_PROTOCOL:
                self.protocol = wValue & 0xFF
                return ("read", 0)
        return ("stall",)

    def received(self, bRequest, data):
        if bRequest == HID_SET_REPORT and data:
            self.leds = data[-1]


# ---- characters -> boot keyboard usages (US layout) -----------------------------------------------------
SHIFT = 0x02
_PLAIN = {"\n": 40, "\r": 40, "\x1b": 41, "\b": 42, "\x7f": 42, "\t": 43, " ": 44, "-": 45, "=": 46, "[": 47,
          "]": 48, "\\": 49, ";": 51, "'": 52, "`": 53, ",": 54, ".": 55, "/": 56}
_SHIFTED = {"!": 30, "@": 31, "#": 32, "$": 33, "%": 34, "^": 35, "&": 36, "*": 37, "(": 38, ")": 39, "_": 45,
            "+": 46, "{": 47, "}": 48, "|": 49, ":": 51, '"': 52, "~": 53, "<": 54, ">": 55, "?": 56}
_LOOKALIKES = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
               " ": " ", "⠀": " ", "…": "..."}


def keycode(ch):
    """(modifiers, usage) for one character, or None when a US boot keyboard cannot type it."""
    if "a" <= ch <= "z":
        return (0, ord(ch) - ord("a") + 4)
    if "A" <= ch <= "Z":
        return (SHIFT, ord(ch) - ord("A") + 4)
    if "1" <= ch <= "9":
        return (0, ord(ch) - ord("1") + 30)
    if ch == "0":
        return (0, 39)
    if ch in _PLAIN:
        return (0, _PLAIN[ch])
    if ch in _SHIFTED:
        return (SHIFT, _SHIFTED[ch])
    return None


def reports(text):
    """The report sequence that types `text`: press then release for every character (a release between two
    equal keys is what makes "ll" two letters). Returns (list of 8-byte reports, characters skipped)."""
    out, skipped = [], []
    for ch in text:
        for c in _LOOKALIKES.get(ch, ch):
            kc = keycode(c)
            if kc is None:
                skipped.append(c)
                continue
            mod, usage = kc
            out.append(bytes([mod, 0, usage, 0, 0, 0, 0, 0]))
            out.append(bytes(REPORT_LEN))
    return out, skipped


def percentiles(xs, ps=(50, 95)):
    xs = sorted(xs)
    if not xs:
        return {f"p{p}": None for p in ps}
    return {f"p{p}": xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))] for p in ps}


# ---- the daemon -----------------------------------------------------------------------------------------
class Keyboard:
    """Serves the FunctionFS instance at `mount` and types what arrives on UDP `port`.

    Threads: ep0 (events and control requests), typist (reports -> ep1, one message at a time), udp (input).
    The gadget binds only while ep0 is open with descriptors written (setup/unoq/hid-gadget.sh waits for ep1
    to exist), and the kernel unbinds the whole gadget when ep0 closes -- so this process restarting costs the
    host one USB disconnect, adb included. Keep it boring."""

    def __init__(self, mount=MOUNT, port=PORT, log=None):
        self.mount, self.port = mount, port
        self.log = log or (lambda s: print(time.strftime("%H:%M:%S"), s, flush=True))
        self.ctrl = Control()
        self.ep0 = self.ep1 = None
        self.enabled = self.bound = False
        self.q = collections.deque()           # (t_received, [reports], n_chars)
        self.q_cv = threading.Condition()
        self.typed_chars = self.dropped_chars = 0
        self.skipped = collections.Counter()
        self.lat_ms = collections.deque(maxlen=500)   # UDP receive -> last report written, per message
        self.stop = threading.Event()

    # -- state for ping / kbdcheck
    def status(self):
        return {"mount": os.path.exists(os.path.join(self.mount, "ep0")), "bound": self.bound, "enabled": self.enabled,
                "typed": self.typed_chars, "dropped": self.dropped_chars, "queued": len(self.q),
                "skipped": dict(self.skipped), "lat_ms": percentiles(self.lat_ms), "n": len(self.lat_ms),
                "leds": self.ctrl.leds}

    # -- input
    def enqueue(self, text, t=None):
        reps, skipped = reports(text)
        self.skipped.update(skipped)
        if not reps:
            return 0
        with self.q_cv:
            self.q.append((time.monotonic() if t is None else t, reps, len(reps) // 2))
            self.q_cv.notify()
        return len(reps) // 2

    def _udp_loop(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", self.port))
        s.settimeout(0.5)
        while not self.stop.is_set():
            try:
                data, addr = s.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError as e:
                self.log(f"udp: {e}"); time.sleep(0.5); continue
            t = time.monotonic()
            try:
                msg = json.loads(data.decode("utf-8"))
            except ValueError:
                continue
            if "text" in msg:
                if self.enabled:
                    self.enqueue(str(msg["text"]), t)
                else:                            # no computer listening: typing it later, out of context, would be worse
                    reps, skipped = reports(str(msg["text"]))
                    self.skipped.update(skipped); self.dropped_chars += len(reps) // 2
            if "ping" in msg:
                try:
                    s.sendto(json.dumps(self.status()).encode("utf-8"), addr)
                except OSError:
                    pass
        s.close()

    # -- output
    def _typist_loop(self):
        while not self.stop.is_set():
            with self.q_cv:
                while not self.q and not self.stop.is_set():
                    self.q_cv.wait(0.5)
                if self.stop.is_set():
                    return
                t0, reps, n = self.q.popleft()
            ep1 = self.ep1
            if ep1 is None or not self.enabled:
                self.dropped_chars += n
                continue
            try:
                for r in reps:
                    os.write(ep1, r)
                self.typed_chars += n
                self.lat_ms.append(round((time.monotonic() - t0) * 1000, 1))
            except OSError as e:
                self.dropped_chars += n
                self.log(f"ep1 write failed ({e}): host gone?")
                self.enabled = False

    # -- the function
    def _open_ep1(self):
        if self.ep1 is None:
            self.ep1 = os.open(os.path.join(self.mount, "ep1"), os.O_RDWR)

    def _close_ep1(self):
        if self.ep1 is not None:
            try:
                os.close(self.ep1)
            except OSError:
                pass
            self.ep1 = None

    def handle_event(self, kind, setup):
        """One ep0 event. Returns what the kernel was told (for the log and the tests)."""
        if kind == EV_BIND:
            self.bound = True
        elif kind == EV_UNBIND:
            self.bound = self.enabled = False; self._close_ep1()
        elif kind == EV_ENABLE:
            self._open_ep1(); self.enabled = True
        elif kind in (EV_DISABLE, EV_SUSPEND):
            self.enabled = False
            if kind == EV_DISABLE:
                self._close_ep1()
        elif kind == EV_RESUME:
            self.enabled = self.ep1 is not None
        elif kind == EV_SETUP:
            return self._answer(setup)
        return EV_NAMES[kind] if kind < len(EV_NAMES) else str(kind)

    def _answer(self, setup):
        bmRequestType, bRequest, wValue, wIndex, wLength = setup
        action = self.ctrl.setup(*setup)
        try:
            if action[0] == "write":
                os.write(self.ep0, action[1])
            elif action[0] == "read":
                data = os.read(self.ep0, action[1]) if action[1] else os.read(self.ep0, 0)
                self.ctrl.received(bRequest, data)
            else:                                   # stall: answer in the wrong direction
                if bmRequestType & DIR_IN:
                    os.read(self.ep0, 0)
                else:
                    os.write(self.ep0, b"")
        except OSError as e:
            return f"setup {bmRequestType:02x} {bRequest:02x} -> {action[0]} failed: {e}"
        return f"setup {bmRequestType:02x} {bRequest:02x} {wValue:04x} len {wLength} -> {action[0]}"

    def _session(self):
        ep0 = os.path.join(self.mount, "ep0")
        self.ep0 = os.open(ep0, os.O_RDWR)
        try:
            os.write(self.ep0, descriptors())
            os.write(self.ep0, strings())
            self.log(f"descriptors written to {ep0}: ep1 should exist now -> hid-gadget.sh binds")
            while not self.stop.is_set():
                r, _, _ = select.select([self.ep0], [], [], 0.5)
                if not r:
                    continue
                buf = os.read(self.ep0, EVENT_SIZE * 8)
                if not buf:
                    continue
                for kind, setup in parse_events(buf):
                    note = self.handle_event(kind, setup)
                    if kind != EV_SETUP or "failed" in note:
                        self.log(f"ep0: {note}" + (f"  (enabled={self.enabled})" if kind != EV_SETUP else ""))
        finally:
            self.enabled = self.bound = False
            self._close_ep1()
            try:
                os.close(self.ep0)
            except OSError:
                pass
            self.ep0 = None

    def serve_forever(self):
        threading.Thread(target=self._udp_loop, name="udp", daemon=True).start()
        threading.Thread(target=self._typist_loop, name="typist", daemon=True).start()
        self.log(f"keyboard daemon: mount {self.mount}, udp 127.0.0.1:{self.port}")
        waiting = False
        while not self.stop.is_set():
            if not os.path.exists(os.path.join(self.mount, "ep0")):
                if not waiting:
                    self.log("no FunctionFS at the mount yet (host mode, or hid-gadget.sh not running): waiting")
                    waiting = True
                time.sleep(1.0)
                continue
            waiting = False
            try:
                self._session()
            except OSError as e:
                self.log(f"session ended: {e}")
                time.sleep(1.0)


# ---- the client (device.py) -----------------------------------------------------------------------------
class KeyboardClient:
    """Sends text to the daemon. Fire-and-forget: without a daemon the datagram is dropped by the kernel."""

    def __init__(self, port=PORT):
        self.addr = ("127.0.0.1", port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sent = 0

    def type(self, text):
        if not text:
            return
        try:
            self.sock.sendto(json.dumps({"text": text}).encode("utf-8"), self.addr)
            self.sent += 1
        except OSError:
            pass

    def status(self, timeout=0.3):
        """The daemon's state dict, or None when nothing answers (no daemon)."""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(timeout)
        try:
            s.sendto(b'{"ping": 1}', self.addr)
            data, _ = s.recvfrom(65535)
            return json.loads(data.decode("utf-8"))
        except (OSError, ValueError):
            return None
        finally:
            s.close()


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="chord_braille USB keyboard daemon / client")
    ap.add_argument("--mount", default=os.environ.get("CHORD_BRAILLE_HID_MOUNT", MOUNT))
    ap.add_argument("--port", type=int, default=int(os.environ.get("CHORD_BRAILLE_HID_PORT", PORT)))
    ap.add_argument("--type", metavar="TEXT", help="client: send TEXT to the running daemon (\\b, \\n escapes)")
    ap.add_argument("--status", action="store_true", help="client: print the daemon's state as JSON")
    a = ap.parse_args(argv)
    if a.type is not None or a.status:
        c = KeyboardClient(a.port)
        if a.type is not None:
            c.type(a.type.encode("utf-8").decode("unicode_escape"))
        if a.status:
            st = c.status()
            print(json.dumps(st) if st is not None else "no daemon answered")
            return 0 if st is not None else 1
        return 0
    Keyboard(a.mount, a.port).serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
