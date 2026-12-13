"""Speaker correction: the measured response of the device's own chain (PM4125 line-out ->
PAM8302A -> 28 mm GSPK2307P speaker), inverted, as a gain-vs-frequency table.

Measured 2026-11-18 with two microphones on the Ventuno (RESULTS.md, tools/speakerfr/):
log sine sweeps at -12 dBFS with the RX digital volume at -10 dB, median of the runs. The
table is ALL CUT (max 0 dB) so a corrected signal is never louder than the uncorrected chain;
it includes a 2nd-order high-pass at 180 Hz because the driver has nothing below ~300 Hz and
bass only heats it. Flat target, boost limited to +8 dB over the 1 kHz point, held below
300 Hz and above 16 kHz.

Runtime-portable on purpose: numpy only (the board's venv has no scipy), stdlib json. Used by
speech.shape() when CHORD_BRAILLE_SPEAKER_EQ=1 (frequency-domain, zero-phase: the same pass as
the low-pass, so it costs nothing extra). The minimum-phase FIR versions for other players
(48 kHz / 22.05 kHz) are built by tools/speakerfr/eq.py, which needs scipy.
"""
import json, os, pathlib

TABLE = pathlib.Path(os.environ.get("CHORD_BRAILLE_SPEAKER_EQ_TABLE",
                                    pathlib.Path(__file__).with_name("speaker_eq.json")))
_cache = {}


def table(path=TABLE):
    """(fc_hz, gain_db) as float arrays; the file is read once."""
    import numpy as np
    key = str(path)
    if key not in _cache:
        d = json.loads(pathlib.Path(path).read_text())
        _cache[key] = (np.asarray(d["fc_hz"], dtype=float), np.asarray(d["gain_db"], dtype=float))
    return _cache[key]


def gain_db(f, path=TABLE):
    """Correction gain in dB at frequency array f (Hz): log-frequency interpolation, held flat
    outside the table; DC gets the lowest table value (the high-pass continues down)."""
    import numpy as np
    fc, g = table(path)
    f = np.asarray(f, dtype=float)
    fl = np.log(np.maximum(f, fc[0] / 8.0))               # below fc[0]/8 (2.5 Hz) treat as fc[0]/8
    out = np.interp(fl, np.log(fc), g, left=g[0], right=g[-1])
    low = f < fc[0]
    if low.any():                                          # extend the 2nd-order slope below the table
        out[low] = g[0] - 40.0 * np.log10(fc[0] / np.maximum(f[low], 1.0))
    return out


def apply_spectrum(spec, f, path=TABLE, strength=1.0):
    """Multiply an rfft spectrum (bins at f Hz) by the correction, scaled by strength (1 = the
    full measured inverse, 0.5 = half of it in dB: half the flattening, about half the loudness
    cost — a flat chain through this speaker is ~21 dB quieter than the raw one, RESULTS
    2026-11-18 14:30). In-place and returned."""
    import numpy as np
    spec *= 10.0 ** (strength * gain_db(f, path) / 20.0)
    return spec


def apply(samples, rate, path=TABLE):
    """Correct int16/float samples at rate (zero-phase, FFT). Returns float64 of the same length."""
    import numpy as np
    x = np.asarray(samples, dtype=np.float64)
    if len(x) < 2:
        return x
    n = 1 << (len(x) - 1).bit_length()
    spec = np.fft.rfft(x, n=n)
    apply_spectrum(spec, np.fft.rfftfreq(n, 1.0 / rate), path)
    return np.fft.irfft(spec, n=n)[:len(x)]
