"""Bring-up app: speech cache against a fake Piper server, and device gestures (no pygame)."""
import io, json, pathlib, sys, threading, time, wave
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
from speech import Speech                     # noqa: E402
from device import Device                     # noqa: E402

CFG = json.loads((pathlib.Path(__file__).parent.parent / "aac" / "app" / "configs" / "hs10k.json").read_text())


class FakePiper(BaseHTTPRequestHandler):
    calls = 0

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"voice": {"name": "fake"}}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        FakePiper.calls += 1
        n = int(self.headers["Content-Length"]); json.loads(self.rfile.read(n))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b"\0\0" * 2205)
        self.send_response(200); self.send_header("Content-Type", "audio/wav"); self.end_headers()
        self.wfile.write(buf.getvalue())


def test_speech_caches_and_queues(tmp_path):
    srv = HTTPServer(("127.0.0.1", 0), FakePiper)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    sp = Speech(voice="fake", server=f"http://127.0.0.1:{srv.server_port}", cache_root=tmp_path)
    assert sp.server_ok() == "fake"
    sp.say("Hello there."); sp.say("Hello there.")
    got = [sp.ready.get(timeout=5), sp.ready.get(timeout=5)]
    assert got[0][0] == got[1][0] and got[0][0].exists()
    assert FakePiper.calls == 1                   # second one came from the cache
    srv.shutdown()


class Rec:
    def __init__(self):
        self.said = []

    def say(self, t):
        self.said.append(t)

    def stop(self):
        pass


def dev(tmp_path):
    return Device(CFG, speech=Rec(), data_dir=tmp_path, log=False)


def seq(d, keys, t0=0, gap=120):
    t = t0
    for k in keys:
        d.key(k, True, t); t += gap
    for k in reversed(keys):
        d.key(k, False, t); t += 10
    return t + 500


def tap(d, *keys, t=0):
    for k in keys:
        d.key(k, True, t)
    for k in reversed(keys):
        d.key(k, False, t + 80)
    return t + 400


def test_words_compose_and_say(tmp_path):
    d = dev(tmp_path)
    t = seq(d, [1, 4, 2])            # I
    t = seq(d, [4, 2, 1], t)         # want
    t = seq(d, [6, 1, 5, 4], t)      # pizza
    assert d.compose.text() == "I want pizza"
    t = tap(d, "SR", t=t)            # say -> Say/Save/Both
    assert d.compose.pending
    tap(d, 1, t=t)
    assert d.speech.said[-1] == "I want pizza" and not d.compose.parts


def test_thumb_cancels_and_backspace(tmp_path):
    d = dev(tmp_path)
    t = seq(d, [1, 4, 2])
    d.key(1, True, t); d.key(5, True, t + 100); d.key("SL", True, t + 200)   # cancel
    for k in ("SL", 5, 1):
        d.key(k, False, t + 300)
    assert d.compose.text() == "I"
    t = tap(d, "SL", t=t + 1000)     # backspace
    assert d.compose.text() == ""


def test_left_thumb_opens_math_and_closes(tmp_path):
    d = dev(tmp_path)
    t = tap(d, "SL", 6)
    assert d.spec["tree"] == "math"
    t = tap(d, "SL", 7, t=t)
    assert d.spec["tree"] == "hs-words"


def test_core_phrases_speak_immediately(tmp_path):
    d = dev(tmp_path)
    t = tap(d, "SL", 2)              # Core phrases list
    seq(d, [1], t)                   # Yes.
    assert d.speech.said[-1] == "Yes." and not d.compose.parts
