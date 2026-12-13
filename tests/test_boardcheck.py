"""bin/boardcheck without a board: the fake relay from test_bridge_keys plays the firmware,
a thread plays the user's fingers, and the walk has to judge right keys, wrong keys, bounce,
encoder turns and the command round trip exactly as it will on the bench."""
import importlib.machinery, importlib.util, json, pathlib, socket, threading, time
import pytest

ROOT = pathlib.Path(__file__).parent.parent
from tests.test_bridge_keys import FakeRelay, make, drain   # noqa: E402,F401

_loader = importlib.machinery.SourceFileLoader("boardcheck", str(ROOT / "bin" / "boardcheck"))
_spec = importlib.util.spec_from_loader("boardcheck", _loader)
bc = importlib.util.module_from_spec(_spec)
_loader.exec_module(bc)


def test_percentiles_are_nearest_rank_not_means():
    p = bc.percentiles([1, 1, 1, 1, 1, 1, 1, 1, 1, 100])
    assert p == {"n": 10, "p50": 1, "p95": 100, "max": 100}       # one stall shows up at p95; a mean would hide it
    assert bc.percentiles([]) is None


class Fingers:
    """Answers each 'press and release' prompt by sending what the script says, a little later."""
    def __init__(self, relay, script):
        self.relay, self.script, self.i = relay, list(script), 0

    def say(self, line):
        if ">>> press and release" in line and self.i < len(self.script):
            action, self.i = self.script[self.i], self.i + 1
            threading.Timer(0.03, action, args=(self.relay,)).start()


def press(kset, dot, hold_ms=40, bounce=False, wrong=None):
    """A finger: the release really happens hold_ms later on both clocks. (Sending both edges
    back to back would look to the running-minimum offset like a release that arrived 40 ms
    early, which no real key can do.)"""
    def go(relay):
        s, d = (kset, dot) if wrong is None else wrong
        t = relay.mcu_ms()
        relay.key(s, d, True, t)
        if bounce:
            time.sleep(0.002); relay.key(s, d, False, t + 2)
            time.sleep(0.002); relay.key(s, d, True, t + 4)
        time.sleep(hold_ms / 1000)
        relay.key(s, d, False, t + hold_ms)
    return go


def test_walk_judges_right_wrong_and_bouncing_keys():
    bk, relay = make()
    try:
        keys = [(0, 1, "DOT1"), (0, 2, "DOT2"), (1, 3, "DOT3"), (0, 9, "SPACE_L")]
        fingers = Fingers(relay, [press(0, 1), press(0, 2, wrong=(0, 5)), press(1, 3, bounce=True), press(0, 9, hold_ms=70)])
        recs = bc.walk_keys(bk, keys, say=fingers.say, timeout_s=2.0)
        assert [r["ok"] for r in recs] == [True, False, False, True]
        assert "expected set 0 key 2, got set 0 key 5" in recs[1]["why"]
        assert recs[2]["edges"] == 4 and "edges" in recs[2]["why"]
        assert recs[0]["press_ms"] == 40 and recs[3]["press_ms"] == 70   # MCU-stamped, not host-timed
        s = bc.summarise(recs, bk)
        assert s["keys_ok"] == 2 and s["keys_total"] == 4
        assert s["press_ms"]["n"] == 3 and s["relay_delay_above_min_ms"]["n"] == 10   # 2+2+4+2 edges
        assert s["relay_delay_above_min_ms"]["p50"] >= 0
    finally:
        bk.close()


def test_walk_times_out_on_a_dead_key_without_hanging():
    bk, relay = make()
    try:
        t0 = time.monotonic()
        (rec,) = bc.walk_keys(bk, [(1, 8, "DOT8")], say=lambda s: None, timeout_s=0.3)
        assert not rec["ok"] and rec["why"] == "nothing arrived" and time.monotonic() - t0 < 1.5
    finally:
        bk.close()


def test_encoder_walk_counts_detents_per_turn_and_the_press():
    bk, relay = make()
    try:
        def turn(sign):
            def go(relay):
                for _ in range(bc.DETENTS_PER_TURN):
                    relay.raw({"ev": "encoder", "steps": sign, "t_ms": relay.mcu_ms(), "t_host": 0.0})
                relay.raw({"ev": "encoder_sw", "pressed": True, "t_ms": relay.mcu_ms(), "t_host": 0.0})
            return go
        prompts = iter([turn(+1), turn(-1)])
        def say(line):
            if ">>> turn the encoder" in line:
                threading.Timer(0.03, next(prompts), args=(relay,)).start()
        res = bc.walk_encoder(bk, ask=None, say=say, timeout_s=2.0)
        assert res["clockwise"] == {"down": 30, "up": 0, "press_seen": True, "ok": True}
        assert res["counter-clockwise"] == {"down": 0, "up": 30, "press_seen": True, "ok": True}
    finally:
        bk.close()


def test_command_walk_sends_every_command_to_the_relay_and_records_the_answers():
    bk, relay = make()
    try:
        relay.raw({"ev": "hello", "mcu_seen": True, "mcu_age_ms": 5, "t_host": 0.0})   # so bk.peer is known
        drain(bk, 1)
        relay.s.settimeout(5.0)
        got = []
        def pump():
            while True:
                try:
                    got.append(json.loads(relay.s.recv(4096))["cmd"])
                except (socket.timeout, OSError):
                    return
        th = threading.Thread(target=pump, daemon=True); th.start()
        answers = []
        def ask(q):
            answers.append(q); return True
        res = bc.walk_commands(bk, ask, say=lambda s: None, haptics=True)
        th.join(8.0)
        assert got[:6] == ["haptic"] * 6 and "haptic_autocal" in got
        for c in ("backlight", "flip", "amp_enable", "bottom_enable"):
            assert got.count(c) == 2, (c, got)
        assert res["bottom_disabled_silent"] and res["haptic_1"] == {"name": "strong click", "felt": True}
        assert len(answers) == 6 + 1 + 2 + 2 + 2
    finally:
        bk.close()


def test_command_walk_skips_haptics_when_the_firmware_reported_none():
    bk, relay = make()
    try:
        relay.raw({"ev": "boot", "t_ms": 1, "haptics": False, "t_host": 0.0}); drain(bk, 1)
        res = bc.walk_commands(bk, lambda q: True, say=lambda s: None, haptics=False)
        assert res["haptics"].startswith("skipped") and "haptic_1" not in res
    finally:
        bk.close()


def test_probe_info_asks_the_relay_and_parses_the_answer():
    bk, relay = make()
    try:
        relay.raw({"ev": "hello", "mcu_seen": True, "mcu_age_ms": 5, "t_host": 0.0}); drain(bk, 1)
        relay.s.settimeout(2.0)
        def answer():
            m = json.loads(relay.s.recv(4096))
            assert m["cmd"] == "get_info"
            relay.raw({"ev": "info", "text": "fw=0.1.2 display=ILI9341 id=009341 haptics=0 clear_ms=812", "t_host": 0.0})
        th = threading.Thread(target=answer, daemon=True); th.start()
        info = bc.probe_info(bk, timeout_s=2.0, say=lambda s: None)
        th.join(2.0)
        assert info == {"fw": "0.1.2", "display": "ILI9341", "id": "009341", "haptics": "0", "clear_ms": "812"}
        assert bc.probe_info(bk, timeout_s=0.2, say=lambda s: None) == {}      # nobody answers: no hang, no crash
    finally:
        bk.close()


def test_command_walk_records_a_hard_wired_backlight_instead_of_asking():
    bk, relay = make()
    try:
        relay.raw({"ev": "hello", "mcu_seen": True, "mcu_age_ms": 5, "t_host": 0.0}); drain(bk, 1)
        asked = []
        res = bc.walk_commands(bk, lambda q: asked.append(q) or True, say=lambda s: None, haptics=False, backlight_wired=True)
        assert res["backlight"].startswith("n/a") and not any("backlight" in q for q in asked)
    finally:
        bk.close()
