"""The speaker shaping in speech.shape(): what it does to the sound, and what it costs. The
device speaker (28 mm, 0.5 W) made Piper's highs harsh and the first word pop; the user chose
a 4.5 kHz roll-off plus 150 ms of lead-in by ear (2026-11-18). A well-meant change must not
quietly undo either, or make a 5 s sentence wait for a Python loop."""
import math, pathlib, sys, time
import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
from speech import shape, shaped_wav   # noqa: E402

RATE = 22050


def tone(hz, secs=1.0, amp=10000):
    t = np.arange(int(RATE * secs)) / RATE
    return (amp * np.sin(2 * math.pi * hz * t)).astype(np.int16)


def level_db(x, hz):
    spec = np.abs(np.fft.rfft(x.astype(float)))
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return 20 * math.log10(spec[np.argmin(np.abs(f - hz))] + 1e-9)


def test_lowpass_leaves_speech_band_and_cuts_the_harsh_highs():
    ref = tone(500); out = shape(ref, RATE, lead_ms=0)
    assert abs(level_db(out, 500) - level_db(ref, 500)) < 0.5          # 500 Hz untouched
    ref = tone(8000); out = shape(ref, RATE, lead_ms=0)
    assert -12 < level_db(out, 8000) - level_db(ref, 8000) < -9         # 2nd-order Butterworth at 4.5 kHz: ~-10.4 dB at 8 kHz
    assert out.dtype == np.int16 and len(out) == len(ref)


def test_lead_in_is_silence_of_the_configured_length():
    out = shape(tone(500, 0.2), RATE, lowpass_hz=0, lead_ms=150)
    n = int(RATE * 0.150)
    assert len(out) == n + int(RATE * 0.2) and not out[:n].any() and out[n:].any()


def test_shaping_is_off_when_both_knobs_are_zero():
    ref = tone(3000, 0.1)
    assert np.array_equal(shape(ref, RATE, lowpass_hz=0, lead_ms=0), ref)


def test_shaped_wav_matches_the_mixer_or_declines(tmp_path):
    import wave
    p = tmp_path / "a.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(tone(500, 0.1).tobytes())
    buf, why = shaped_wav(p, RATE, 1)
    assert why == "shaped" and len(buf) == 2 * (int(RATE * 0.1) + int(RATE * 0.150))
    st, _ = shaped_wav(p, RATE, 2)                                        # a stereo mixer gets L=R
    assert len(st) == 2 * len(buf) and st[:4] == buf[:2] + buf[:2]
    other, _ = shaped_wav(p, 44100, 1)                                    # another mixer rate: resampled, not declined
    assert abs(len(other) - 2 * (int(44100 * 0.1) + int(44100 * 0.150))) <= 4
    assert shaped_wav(tmp_path / "missing.wav", RATE, 1)[0] is None
    with wave.open(str(tmp_path / "s24.wav"), "wb") as w:                   # only 16-bit mono sources are shaped
        w.setnchannels(1); w.setsampwidth(3); w.setframerate(RATE); w.writeframes(b"\0" * 300)
    assert shaped_wav(tmp_path / "s24.wav", RATE, 1)[0] is None


def test_a_five_second_sentence_is_shaped_in_well_under_the_lead_in():
    """Latency is accessibility (CONVENTIONS.md): the shaping must not add a wait the user can feel.
    Budget 50 ms on the laptop, far below the 150 ms lead-in it adds; the board is ~4x slower."""
    x = tone(300, 5.0)
    shape(x, RATE)                                                       # warm numpy
    t0 = time.perf_counter(); shape(x, RATE); dt = time.perf_counter() - t0
    assert dt < 0.05, f"shape() took {dt*1000:.0f} ms for 5 s of audio"


def test_a_16_khz_piper_voice_is_resampled_and_shaped_not_skipped(tmp_path):
    """2026-11-18: an old 16 kHz "low" voice cache on the board showed that shaped_wav()
    returned None on a rate mismatch, i.e. such a word would play RAW: no lead-in, no low-pass,
    no EQ, with nothing in the log. Any 16-bit mono source rate must be shaped and resampled."""
    import wave
    src_rate = 16000
    t = np.arange(int(src_rate * 0.5)) / src_rate
    x = (10000 * np.sin(2 * math.pi * 500 * t)).astype(np.int16)
    p = tmp_path / "low.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(src_rate); w.writeframes(x.tobytes())
    buf, why = shaped_wav(p, RATE, 1)
    assert why == "shaped"
    out = np.frombuffer(buf, dtype=np.int16)
    lead = int(RATE * 0.150)
    assert abs(len(out) - (lead + int(0.5 * RATE))) <= 2            # 0.5 s at the mixer rate, plus the lead-in
    assert not out[:lead].any()
    body = out[lead:].astype(float)
    spec = np.abs(np.fft.rfft(body)); f = np.fft.rfftfreq(len(body), 1 / RATE)
    assert abs(f[np.argmax(spec)] - 500) < 5                       # the tone is still 500 Hz at 22 050
    assert 8000 < np.abs(body).max() < 10500                        # and still about the same amplitude


def test_player_retries_the_mixer_when_the_card_appears_late(monkeypatch, tmp_path):
    """RESULTS 2026-11-19: one boot in eight had no sound card until the ADSP was restarted; a
    Player that gave up at __init__ stayed mute for the whole boot. It must retry, rate-limited."""
    import types
    from speech import Player
    state = {"ok": False, "inits": 0, "init": None}

    class FakeSound:
        def __init__(self, buffer=None): pass
        def set_volume(self, v): pass
        def play(self): return types.SimpleNamespace(get_busy=lambda: False, stop=lambda: None)

    def init(frequency, size, channels, **kw):
        state["inits"] += 1
        if not state["ok"]:
            raise RuntimeError("No such file or directory")
        state["init"] = (frequency, size, channels)

    fake_mixer = types.SimpleNamespace(init=init, get_init=lambda: state["init"], Sound=FakeSound)
    monkeypatch.setitem(sys.modules, "pygame", types.SimpleNamespace(mixer=fake_mixer))
    t = {"now": 100.0}
    p = Player(clock=lambda: t["now"])
    assert p.mixer is None and state["inits"] == 1
    import wave
    wav = tmp_path / "w.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b"\0\0" * 2205)
    monkeypatch.setattr("shutil.which", lambda name: None)      # no aplay fallback in the test
    p.play(wav); assert state["inits"] == 1                      # too soon to retry
    t["now"] += 3.1; p.play(wav); assert state["inits"] == 2 and p.mixer is None   # still no card
    state["ok"] = True
    t["now"] += 3.1; p.play(wav)
    assert state["inits"] == 3 and p.mixer is fake_mixer and p.channel is not None


def test_audio_wait_script_exits_zero_fast_when_the_card_is_there(tmp_path):
    import subprocess
    cards = tmp_path / "cards"; cards.write_text(" 0 [ArduinoImolaHPH]: qcm2290 - Arduino-Imola-HPH-LOUT\n")
    script = pathlib.Path(__file__).resolve().parents[1] / "setup" / "unoq" / "audio-wait.sh"
    t0 = time.monotonic()
    r = subprocess.run([str(script)], env={"PATH": "/usr/bin:/bin", "CHORD_BRAILLE_ASOUND_CARDS": str(cards)}, capture_output=True, text=True)
    assert r.returncode == 0 and "present" in r.stdout and time.monotonic() - t0 < 2
    cards.write_text("--- no soundcards ---\n")
    r = subprocess.run([str(script)], env={"PATH": "/usr/bin:/bin", "CHORD_BRAILLE_ASOUND_CARDS": str(cards), "CHORD_BRAILLE_AUDIO_WAIT_S": "1"}, capture_output=True, text=True)
    assert r.returncode == 0 and "NOT present" in r.stdout
