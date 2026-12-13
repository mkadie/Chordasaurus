"""DSP kernels: the CPU reference is right, so the GPU can be checked against it."""
import pathlib, subprocess, sys
import numpy as np
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "dsp"))
import kernels as K

def test_cascade_matches_scipy():
    sp = pytest.importorskip("scipy.signal")
    rng = np.random.default_rng(0)
    x = rng.standard_normal(2048).astype(np.float32)
    sos = np.stack([K.highpass(200), K.peaking(1500, 6, 1.2), K.peaking(4000, -3, 2)])
    y, _ = K.biquad_cascade(x, sos)
    ref = sp.sosfilt([[c[0], c[1], c[2], 1, c[3], c[4]] for c in sos], x.astype(np.float64))
    assert np.max(np.abs(y[0] - ref)) < 1e-4

def test_block_processing_equals_one_pass():
    """Run-time processes 256-sample blocks with carried state; must equal one pass."""
    x = np.random.default_rng(1).standard_normal(1024).astype(np.float32)
    sos = np.stack([K.peaking(2000, 9, 1), K.highpass(300)])
    whole, _ = K.biquad_cascade(x, sos)
    st, parts = None, []
    for i in range(0, 1024, 256):
        y, st = K.biquad_cascade(x[i:i + 256], sos, st); parts.append(y)
    assert np.allclose(np.concatenate(parts, axis=1), whole, atol=1e-5)

def test_candidates_are_independent():
    x = np.random.default_rng(2).standard_normal((2, 512)).astype(np.float32)
    sos = np.stack([[K.peaking(1000, 6, 1)], [K.peaking(3000, -6, 1)]])
    both, _ = K.biquad_cascade(x, sos)
    one, _ = K.biquad_cascade(x[1], sos[1])
    assert np.allclose(both[1], one[0], atol=1e-6)

def test_score_is_zero_for_target_shape_and_level_blind():
    sig = np.random.default_rng(3).standard_normal(4096)
    tgt = 20 * np.log10(np.abs(np.fft.rfft(sig)) + 1e-12)
    s = K.score(np.stack([sig, sig * 3]), tgt, (50, 1500))
    assert np.all(s < 1e-6)

def test_bench_runs_cpu_only_without_hardware():
    pytest.importorskip("scipy.signal")   # the bench filters with scipy; the UNO Q venv has none
    out = subprocess.run([sys.executable, str(pathlib.Path(__file__).parent.parent / "bin" / "dspbench"),
                          "--cpu-only", "--candidates", "4", "--reps", "3"],
                         capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr
    assert "A_runtime_block" in out.stdout and "B_tuning_population" in out.stdout
