"""speaker_eq: the measured correction table and its application. The table is data from the
2026-11-18 two-microphone measurement (RESULTS.md); these tests pin what any re-measurement
must still satisfy, and that shape(eq=True) applies it in the same frequency-domain pass."""
import math, pathlib, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
import speaker_eq                                   # noqa: E402
from speech import shape                            # noqa: E402

RATE = 22050


def tone(hz, secs=1.0, amp=10000):
    t = np.arange(int(RATE * secs)) / RATE
    return (amp * np.sin(2 * math.pi * hz * t)).astype(np.int16)


def level_db(x, hz):
    spec = np.abs(np.fft.rfft(np.asarray(x, dtype=float)))
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return 20 * math.log10(spec[np.argmin(np.abs(f - hz))] + 1e-9)


def test_table_is_all_cut_and_covers_the_audio_band():
    fc, g = speaker_eq.table()
    assert fc[0] <= 20 and fc[-1] >= 19000 and len(fc) > 60
    assert g.max() <= 0.0 + 1e-6                      # never louder than the uncorrected chain
    assert g.min() > -60                              # a cut deeper than this is a measurement artefact, not a correction
    assert np.all(np.diff(fc) > 0)


def test_the_speaker_s_2_khz_peak_is_cut_and_the_high_pass_kills_bass():
    g = speaker_eq.gain_db(np.array([60.0, 2000.0, 700.0]))
    assert g[0] < -15                                 # 60 Hz: the driver has nothing there, and the HP says so
    assert g[1] < g[2] - 8                            # 2 kHz (measured peak) is cut well below the 700 Hz region


def test_apply_changes_a_tone_by_the_table_gain():
    for hz in (500, 2000, 8000):
        ref = tone(hz)
        out = speaker_eq.apply(ref, RATE)
        assert abs((level_db(out, hz) - level_db(ref, hz)) - speaker_eq.gain_db(np.array([float(hz)]))[0]) < 0.5


def test_shape_applies_the_eq_only_when_asked():
    ref = tone(2000)
    plain = shape(ref, RATE, lowpass_hz=0, lead_ms=0, eq=False)
    eqd = shape(ref, RATE, lowpass_hz=0, lead_ms=0, eq=True)
    assert abs(level_db(plain, 2000) - level_db(ref, 2000)) < 0.5
    assert abs((level_db(eqd, 2000) - level_db(ref, 2000)) - speaker_eq.gain_db(np.array([2000.0]))[0]) < 0.5
    assert eqd.dtype == np.int16 and len(eqd) == len(ref)


def test_gain_lookup_is_cheap_enough_for_the_player_pass():
    import time
    f = np.fft.rfftfreq(1 << 18, 1 / RATE)            # a 12 s clip's spectrum
    t0 = time.perf_counter(); speaker_eq.gain_db(f); dt = time.perf_counter() - t0
    assert dt < 0.05


def test_half_strength_is_half_the_db_so_the_loudness_cost_can_be_dialled():
    ref = tone(2000)
    full = level_db(shape(ref, RATE, lowpass_hz=0, lead_ms=0, eq=1.0), 2000) - level_db(ref, 2000)
    half = level_db(shape(ref, RATE, lowpass_hz=0, lead_ms=0, eq=0.5), 2000) - level_db(ref, 2000)
    assert full < -15 and abs(half - full / 2) < 0.5
