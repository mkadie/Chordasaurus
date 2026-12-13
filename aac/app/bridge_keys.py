"""Bridge key source: the STM32's key / encoder events, as relayed by app/chord-braille/python/main.py
over UDP, turned into Device.key() / Device.encoder() calls with the MCU's timestamps.

    bk = BridgeKeys()                 # listens on 0.0.0.0:5058; commands go back to whoever sends events
    for kind, payload, t in bk.poll():      # in the UI loop, non-blocking
        if kind == "key": dev.key(payload["k"], payload["pressed"], t)
        elif kind == "encoder": dev.encoder(payload["what"], t)
    bk.send("set_status", "Speech ready")   # False until the relay has been heard from

Addressing: the relay runs in an App Lab container on a Docker bridge network (see
app/chord-braille/python/relay_net.py), so its address is not known in advance. It sends events
and a 1 Hz "hello" heartbeat to this host; commands are sent back to the sender address of the
last datagram. linked() says whether a relay has been heard from recently.

Time: every event carries t_ms from the MCU's millis(). Chord spread (press-to-press, release
window) is therefore measured on the MCU, before any Linux scheduling, and this module only has
to place the events on the host clock: offset = host_ms - t_ms, tracked as a running MINIMUM so
queueing delay in the relay never inflates it (a late datagram cannot make the offset smaller).
A jump of more than RESYNC_MS (MCU reboot, or a much faster path) resets it.

No pygame, no arduino.app_utils, stdlib only: the fake-bridge test speaks the same datagrams.
"""
import json, queue, socket, threading, time

EVENTS_ADDR = ("0.0.0.0", 5058)
CMDS_ADDR = None                    # None: reply to the sender of the events
RESYNC_MS = 2000
LINK_TIMEOUT_MS = 3000              # 3 missed heartbeats = relay gone
DOT_KEYS = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: "SL", 10: "SR"}


def now_ms():
    return time.monotonic_ns() // 1_000_000


class BridgeKeys:
    def __init__(self, events_addr=EVENTS_ADDR, cmds_addr=CMDS_ADDR, clock=now_ms):
        self.cmds_addr = cmds_addr
        self.clock = clock
        self.q = queue.Queue()
        self.offset = None                  # host_ms - mcu_ms, running minimum
        self.peer = None                    # (host, port) of the relay, from its last datagram
        self.peer_t = None                  # host ms when it was last heard
        self.stats = {"events": 0, "resyncs": 0, "bad": 0, "hellos": 0}
        self._relinked = False
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(events_addr)
        self.port = self.sock.getsockname()[1]
        self.out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.alive = True
        self.thread = threading.Thread(target=self._rx, daemon=True)
        self.thread.start()

    def close(self):
        self.alive = False
        try:
            self.sock.close()
        except OSError:
            pass

    # ---- receive thread: only parse + timestamp, so nothing waits on the UI ----
    def _rx(self):
        while self.alive:
            try:
                data, addr = self.sock.recvfrom(4096)
            except OSError:
                return
            t_rx = self.clock()
            try:
                self.q.put((json.loads(data), t_rx, addr))
            except ValueError:
                self.stats["bad"] += 1

    # ---- UI thread ----
    def host_time(self, t_ms, t_rx):
        """Place an MCU millis() stamp on the host clock."""
        off = t_rx - t_ms
        if self.offset is None or abs(off - self.offset) > RESYNC_MS:
            if self.offset is not None:
                self.stats["resyncs"] += 1
            self.offset = off
        elif off < self.offset:
            self.offset = off
        return t_ms + self.offset

    def linked(self):
        """True while the relay has been heard from within LINK_TIMEOUT_MS."""
        return self.peer_t is not None and self.clock() - self.peer_t < LINK_TIMEOUT_MS

    def relinked(self):
        """True once after each time the relay goes from unheard (or never heard) to heard.
        The relay restarts on every reflash and the MCU reboots with the amp muted and the
        status line blank, so whoever owns those must push them again (2026-11-18: an hour of
        silence, the amp was enabled once at the first greeting and never after a reflash)."""
        r, self._relinked = self._relinked, False
        return r

    def poll(self):
        """Drain: list of (kind, payload, t_host_ms). kind: key | encoder | boot | hello | other."""
        out = []
        while True:
            try:
                m, t_rx, addr = self.q.get_nowait()
            except queue.Empty:
                return out
            if not self.linked():                        # relay (re)appeared: the app must re-push its state to the MCU
                self._relinked = True
            if m.get("src") != "inject":                # 2026-11-24: bin/say-inject tags its datagrams; a test injector must
                self.peer, self.peer_t = addr, t_rx      # not become the command target (set_status, tft_cmd go to the relay)
            ev = m.get("ev")
            if ev == "hello":                            # heartbeat: no MCU time on it, never touches the offset
                self.stats["hellos"] += 1
                out.append(("hello", m, t_rx))
                continue
            self.stats["events"] += 1
            t = self.host_time(int(m["t_ms"]), t_rx) if "t_ms" in m else t_rx
            if ev == "key":
                k = DOT_KEYS.get(int(m.get("dot", 0)))
                if k is None:
                    self.stats["bad"] += 1; continue
                out.append(("key", {"k": k, "pressed": bool(m["pressed"]), "set": int(m.get("set", 0)), "t_rx": t_rx}, t))
            elif ev == "encoder":
                steps = int(m.get("steps", 0))
                for _ in range(abs(steps)):
                    out.append(("encoder", {"what": "ENC_DOWN" if steps > 0 else "ENC_UP"}, t))
            elif ev == "encoder_sw":
                if m.get("pressed"):
                    out.append(("encoder", {"what": "ENC_PRESS"}, t))
            elif ev == "boot":
                self.offset = None                       # the MCU clock restarted
                out.append(("boot", {"haptics": bool(m.get("haptics"))}, t))
            else:
                out.append(("other", m, t))

    def send(self, cmd, *args):
        """Fire-and-forget command to the firmware (set_status, set_mode, haptic, backlight, flip, ...).
        Goes to the relay that last sent us something (or cmds_addr if fixed). False if there is no one."""
        target = self.peer or self.cmds_addr
        if target is None:
            return False
        try:
            self.out.sendto(json.dumps({"cmd": cmd, "args": list(args)}).encode(), target)
            return True
        except OSError:
            return False
