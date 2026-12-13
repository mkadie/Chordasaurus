"""speech.limit(): loudness without clipping. The device chain hard-clips at ~-13 dB re full scale
out-referred, Piper's words are peak-normalised to 0 dBFS, and on 2026-11-21 raising the mixer gain
only bought a steady +10 dB clipping ratio. So loudness has to come from lifting the body of the word
while the peaks are held under a ceiling -- exactly, since one peak over the knee is the scratch."""
import math, pathlib, sys, time
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
from speech import limit, limiter_gain, shape   # noqa: E402

RATE = 44100
CEIL = 32767 * 10 ** (-3 / 20)


def speechlike(secs=1.5, loud_amp=32000, quiet_amp=3000):
    """A 0 dBFS burst (loud) between two quiet stretches: the shape of a stressed syllable."""
    t = np.arange(int(RATE * secs)) / RATE
    x = quiet_amp * np.sin(2 * math.pi * 400 * t)
    burst = (t > 0.6) & (t < 0.8)
    x[burst] = loud_amp * np.sin(2 * math.pi * 400 * t[burst])
    return x


def test_off_at_zero_and_identity_through_shape():
    x = speechlike()
    assert np.array_equal(limit(x, RATE, 0), x)
    ref = shape(x.astype(np.int16), RATE, lowpass_hz=0, lead_ms=0, limiter_db=0)
    assert np.array_equal(ref, x.astype(np.int16))


def test_peaks_are_held_at_the_ceiling_exactly():
    for lift in (3, 6, 10, 20):
        y = limit(speechlike(), RATE, lift)
        assert np.abs(y).max() <= CEIL + 1e-6, f"lift {lift}: peak {np.abs(y).max():.0f} over {CEIL:.0f}"
    y = shape(speechlike().astype(np.int16), RATE, lowpass_hz=0, lead_ms=0, limiter_db=10)
    assert np.abs(y.astype(int)).max() <= int(round(CEIL)) + 1


def test_the_quiet_body_is_lifted_by_the_asked_db_and_nothing_is_delayed():
    x = speechlike(); y = limit(x, RATE, 8)
    assert len(y) == len(x)
    head = slice(0, int(RATE * 0.5))                      # well before the burst and its lookahead
    assert abs(20 * math.log10(np.abs(y[head]).max() / np.abs(x[head]).max()) - 8) < 0.01
    tail = slice(int(RATE * 1.3), None)                   # 500 ms after the burst: fully released
    assert abs(20 * math.log10(np.abs(y[tail]).max() / np.abs(x[tail]).max()) - 8) < 0.05
    assert np.allclose(y[head], x[head] * 10 ** (8 / 20))     # sample for sample: no delay, no shift


def test_gain_moves_smoothly_not_in_steps():
    """A gain step at a block boundary is itself a click. Per-sample gain change stays small."""
    x = speechlike() * 10 ** (10 / 20)
    g = limiter_gain(x, RATE, CEIL)
    assert g.min() < 0.35 and g.max() <= 1.0                  # it did work hard on the burst
    assert np.abs(np.diff(g)).max() < 0.004                   # ~0.7 of gain over a >= 5 ms ramp, never a step


def test_the_gain_is_down_before_the_peak_and_recovers_in_about_the_release_time():
    x = speechlike(); y = limit(x, RATE, 10, release_ms=80)
    on = int(RATE * 0.6); off = int(RATE * 0.8)
    before = np.abs(y[on - 2 * int(RATE * 0.001):on]).max()   # the 2 ms just before the burst
    assert before < 3000 * 10 ** (10 / 20) * 0.6               # already pulled down (lookahead)
    g = np.abs(y[off:off + int(RATE * 0.4)]).max() / (3000 * 10 ** (10 / 20))
    assert g > 0.95                                           # recovered within 400 ms
    g80 = np.abs(y[off + int(RATE * 0.070):off + int(RATE * 0.080)]).max() / (3000 * 10 ** (10 / 20))
    assert 0.3 < g80 < 0.95                                   # but not yet at 80 ms


def test_five_seconds_limited_within_the_latency_budget():
    x = (20000 * np.sin(2 * math.pi * 300 * np.arange(RATE * 5) / RATE))
    limit(x, RATE, 6)
    t0 = time.perf_counter(); limit(x, RATE, 6); dt = time.perf_counter() - t0
    assert dt < 0.03, f"limit() took {dt*1000:.0f} ms for 5 s at 44.1 kHz"
