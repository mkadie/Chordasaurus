"""The STM32 key path, with a FAKE relay: datagrams exactly as app/chord-braille/python/main.py
sends them, into aac/app/bridge_keys.BridgeKeys, out to Device.key(). No hardware, no pygame.

The latency expectations are tests (CONVENTIONS.md: "write the latency expectation as a test").
"""
import json, pathlib, socket, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
from bridge_keys import BridgeKeys, now_ms     # noqa: E402
from device import Device                      # noqa: E402

CFG = json.loads((pathlib.Path(__file__).parent.parent / "aac" / "app" / "configs" / "hs10k.json").read_text())


class FakeRelay:
    """Speaks app/chord-braille/python/main.py's datagrams, with a fake MCU clock."""
    def __init__(self, port, mcu_offset_ms=-123456):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addr = ("127.0.0.1", port)
        self.mcu0 = mcu_offset_ms

    def mcu_ms(self):
        return now_ms() + self.mcu0

    def key(self, kset, dot, pressed, t_ms=None):
        self.s.sendto(json.dumps({"ev": "key", "set": kset, "dot": dot, "pressed": pressed,
                                  "t_ms": self.mcu_ms() if t_ms is None else t_ms, "t_host": 0.0}).encode(), self.addr)

    def raw(self, obj):
        self.s.sendto(json.dumps(obj).encode(), self.addr)


def drain(bk, n, timeout=2.0):
    got, t0 = [], time.monotonic()
    while len(got) < n and time.monotonic() - t0 < timeout:
        got += bk.poll()
        time.sleep(0.001)
    return got


def make():
    bk = BridgeKeys(events_addr=("127.0.0.1", 0), cmds_addr=("127.0.0.1", 0))
    return bk, FakeRelay(bk.port)


def test_key_events_reach_device_with_mcu_timestamps(tmp_path):
    bk, relay = make()
    dev = Device(CFG, speech=None, data_dir=tmp_path, log=False)
    try:
        t_mcu = 5000
        relay.key(0, 1, True, t_mcu)
        (kind, payload, t), = drain(bk, 1)
        assert kind == "key" and {"k": 1, "pressed": True, "set": 0}.items() <= payload.items()
        assert payload["t_rx"] >= t                       # host receive time rides along for bin/boardcheck
        dev.key(payload["k"], payload["pressed"], t)
        assert 1 in dev.down
        # thumbs map to the Device's names
        relay.key(0, 9, True, t_mcu + 10); relay.key(0, 10, True, t_mcu + 11)
        evs = drain(bk, 2)
        assert [e[1]["k"] for e in evs] == ["SL", "SR"]
    finally:
        bk.close()


def test_chord_spread_is_the_mcu_spread_not_the_relay_jitter():
    """Two presses 3 ms apart on the MCU must arrive 3 ms apart on the host clock even if the
    relay delivers them late or bunched: that is the whole reason the MCU stamps them."""
    bk, relay = make()
    try:
        base = 777_000
        relay.key(0, 1, True, base)
        time.sleep(0.030)                        # relay stalls 30 ms between the two
        relay.key(0, 4, True, base + 3)
        a, b = drain(bk, 2)
        assert b[2] - a[2] == 3
    finally:
        bk.close()


def test_offset_is_a_running_minimum_and_resyncs_on_reboot():
    bk, relay = make()
    try:
        relay.key(0, 1, True, 1000); drain(bk, 1)
        off1 = bk.offset
        relay.key(0, 1, False, 1001); drain(bk, 1)
        assert bk.offset <= off1                 # never grows with queueing delay
        relay.raw({"ev": "boot", "t_ms": 5, "haptics": True})
        (kind, payload, _), = drain(bk, 1)
        assert kind == "boot" and payload["haptics"] is True
        relay.key(0, 1, True, 10); drain(bk, 1)
        assert bk.offset is not None and abs(bk.offset - off1) > 500   # new MCU epoch
    finally:
        bk.close()


def test_encoder_and_switch_map_to_device_verbs():
    bk, relay = make()
    try:
        relay.raw({"ev": "encoder", "steps": 2, "t_ms": 1}); relay.raw({"ev": "encoder", "steps": -1, "t_ms": 2})
        relay.raw({"ev": "encoder_sw", "pressed": True, "t_ms": 3}); relay.raw({"ev": "encoder_sw", "pressed": False, "t_ms": 4})
        evs = drain(bk, 4)
        assert [e[1]["what"] for e in evs] == ["ENC_DOWN", "ENC_DOWN", "ENC_UP", "ENC_PRESS"]
    finally:
        bk.close()


def test_bad_datagrams_are_counted_not_fatal():
    bk, relay = make()
    try:
        relay.s.sendto(b"not json", relay.addr)
        relay.raw({"ev": "key", "set": 0, "dot": 42, "pressed": True, "t_ms": 1})
        relay.key(0, 2, True, 2)
        evs = drain(bk, 1)
        assert evs[0][1]["k"] == 2 and bk.stats["bad"] == 2
    finally:
        bk.close()


def test_commands_go_out_as_the_relay_expects():
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); rx.bind(("127.0.0.1", 0)); rx.settimeout(2)
    bk = BridgeKeys(events_addr=("127.0.0.1", 0), cmds_addr=rx.getsockname())
    try:
        bk.send("set_status", "Speech ready"); bk.send("haptic", 1)
        assert json.loads(rx.recv(4096)) == {"cmd": "set_status", "args": ["Speech ready"]}
        assert json.loads(rx.recv(4096)) == {"cmd": "haptic", "args": [1]}
    finally:
        bk.close(); rx.close()


def test_commands_reply_to_the_relay_that_sent_the_events():
    """The relay lives in a container with an unknown address: commands go back to wherever the
    last datagram came from, and there is nowhere to send them before the first one."""
    bk, relay = make()
    bk.cmds_addr = None
    try:
        assert bk.send("haptic", 1) is False and not bk.linked()
        relay.raw({"ev": "hello", "mcu_seen": False, "mcu_age_ms": None})
        (kind, m, _), = drain(bk, 1)
        assert kind == "hello" and bk.linked() and bk.peer[1] == relay.s.getsockname()[1]
        assert bk.send("set_status", "hi") is True
        relay.s.settimeout(2)
        assert json.loads(relay.s.recv(4096)) == {"cmd": "set_status", "args": ["hi"]}
    finally:
        bk.close()


def test_hello_heartbeat_never_touches_the_mcu_clock_offset():
    bk, relay = make()
    try:
        relay.key(0, 1, True, 1000); drain(bk, 1)
        off = bk.offset
        relay.raw({"ev": "hello", "mcu_seen": True, "mcu_age_ms": 5})
        (kind, _, _), = drain(bk, 1)
        assert kind == "hello" and bk.offset == off and bk.stats["hellos"] == 1
        relay.key(0, 1, False, 1002); (_, _, t), = drain(bk, 1)
        assert t == 1002 + off
    finally:
        bk.close()


def test_latency_budget_relay_to_device_p95_under_5ms(tmp_path):
    """Host-side overhead per key edge: datagram -> poll() -> Device.key(). p95, not mean
    (CONVENTIONS.md). 5 ms is the budget; the MCU debounce is tested in test_firmware.py."""
    bk, relay = make()
    dev = Device(CFG, speech=None, data_dir=tmp_path, log=False)
    try:
        lat = []
        for i in range(300):
            t_send = now_ms()
            relay.key(0, 1 + (i % 6), i % 2 == 0, t_send)
            (kind, payload, t), = drain(bk, 1)
            dev.key(payload["k"], payload["pressed"], t)
            lat.append(now_ms() - t_send)
        lat.sort()
        p95 = lat[int(len(lat) * 0.95)]
        assert p95 <= 5, f"p95 {p95} ms, max {lat[-1]} ms"
    finally:
        bk.close()


def test_relinked_fires_once_per_relay_return_so_the_app_repushes_mcu_state():
    """2026-11-18: an hour of silence. The amp was enabled at the first greeting and the MCU was
    reflashed (muted again) with the relay restarting underneath; nothing noticed. The app must
    re-greet whenever the relay (re)appears, and only then."""
    bk, relay = make()
    try:
        assert not bk.relinked()                                   # nothing heard yet: nothing to re-push
        relay.raw({"ev": "hello", "mcu_seen": True, "mcu_age_ms": 5, "t_host": 0.0}); drain(bk, 1)
        assert bk.relinked() and not bk.relinked()                 # once
        relay.key(0, 1, True); drain(bk, 1)
        assert not bk.relinked()                                   # still linked: no re-push on ordinary traffic
        bk.peer_t -= 10_000                                        # 10 s of silence: the relay went away (a reflash)
        assert not bk.linked()
        relay.raw({"ev": "boot", "t_ms": 7, "haptics": True, "src": "relay", "t_host": 0.0}); drain(bk, 1)
        assert bk.relinked() and bk.linked()
    finally:
        bk.close()


def test_an_injected_key_does_not_become_the_command_target():
    """bin/say-inject (src = "inject") drives the keys from loopback; the relay must stay the peer so
    set_status / tft_cmd (e.g. the panel wake, 2026-11-24) still reach the MCU."""
    import socket as _s
    bk, relay = make()
    bk.cmds_addr = None
    inj = _s.socket(_s.AF_INET, _s.SOCK_DGRAM); inj.bind(("127.0.0.1", 0))
    try:
        relay.raw({"ev": "hello", "mcu_seen": True, "mcu_age_ms": 1})
        drain(bk, 1)
        peer = bk.peer
        inj.sendto(json.dumps({"ev": "key", "set": 0, "dot": 1, "pressed": True, "t_ms": 100000, "src": "inject"}).encode(),
                   ("127.0.0.1", bk.port))
        (kind, payload, _), = drain(bk, 1)
        assert kind == "key" and payload["k"] == 1 and payload["pressed"]        # the key is delivered ...
        assert bk.peer == peer                                                   # ... the relay stays the peer
        assert bk.send("set_status", "awake") is True
        relay.s.settimeout(2)
        assert json.loads(relay.s.recv(4096)) == {"cmd": "set_status", "args": ["awake"]}
    finally:
        bk.close(); inj.close()
