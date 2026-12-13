"""Speaker-DSP kernels: the CPU reference that every GPU path must match.

Two workloads, deliberately different in shape, because CPU and GPU win on
different shapes:

  A. RUN-TIME  — one mono stream, small blocks (256 samples ≈ 11.6 ms at
     22.05 kHz), a cascade of biquads + limiter. Recursive (IIR): each sample
     depends on the last, so one stream cannot be split across GPU threads.
  B. TUNING    — many candidate filters at once (the optimiser's population),
     each applied to the same sweep, then FFT'd and scored. Embarrassingly
     parallel across candidates; this is where a GPU can win.

Pure numpy (vectorised across candidates, not across time) — runs anywhere,
imports no hardware.
"""
import numpy as np

FS = 22050

def peaking(f0, gain_db, q, fs=FS):
    """RBJ cookbook peaking EQ -> (b0, b1, b2, a1, a2), a0 normalised."""
    a = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / fs
    alpha = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + alpha * a, -2 * c, 1 - alpha * a])
    den = np.array([1 + alpha / a, -2 * c, 1 - alpha / a])
    return np.concatenate([b / den[0], den[1:] / den[0]])

def highpass(f0, q=0.7071, fs=FS):
    w = 2 * np.pi * f0 / fs; alpha = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([(1 + c) / 2, -(1 + c), (1 + c) / 2])
    den = np.array([1 + alpha, -2 * c, 1 - alpha])
    return np.concatenate([b / den[0], den[1:] / den[0]])

def biquad_cascade(x, sos, state=None):
    """x: (n,) or (k, n). sos: (s, 5) or (k, s, 5). Direct form II transposed.
    Vectorised over k (candidates), sequential over time. Returns y, state."""
    x = np.atleast_2d(np.asarray(x, dtype=np.float32))
    k, n = x.shape
    sos = np.asarray(sos, dtype=np.float32)
    if sos.ndim == 2:
        sos = np.broadcast_to(sos, (k,) + sos.shape)
    s = sos.shape[1]
    z = np.zeros((k, s, 2), np.float32) if state is None else state
    y = x.copy()
    for j in range(s):
        b0, b1, b2, a1, a2 = (sos[:, j, i] for i in range(5))
        z1, z2 = z[:, j, 0].copy(), z[:, j, 1].copy()
        out = np.empty_like(y)
        for t in range(n):
            xi = y[:, t]
            yi = b0 * xi + z1
            z1 = b1 * xi - a1 * yi + z2
            z2 = b2 * xi - a2 * yi
            out[:, t] = yi
        z[:, j, 0], z[:, j, 1] = z1, z2
        y = out
    return y, z

def limiter(x, ceiling):
    """Hard ceiling (placeholder for a look-ahead limiter); same on every path."""
    return np.clip(x, -ceiling, ceiling)

def score(responses, target_db, band):
    """Band-limited RMS log-spectral distance per candidate (lower is better)."""
    spec = np.abs(np.fft.rfft(responses, axis=-1)) + 1e-12
    db = 20 * np.log10(spec)
    lo, hi = band
    d = db[..., lo:hi] - target_db[lo:hi]
    d -= d.mean(axis=-1, keepdims=True)          # level-matched, shape only
    return np.sqrt((d ** 2).mean(axis=-1))
