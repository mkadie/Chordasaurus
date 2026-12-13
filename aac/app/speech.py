"""Speech: Piper over HTTP, a per-voice WAV cache, and a non-blocking queue.

Piper (piper-tts, GPL-3.0-or-later) runs as its OWN process — the stock
`python3 -m piper.http_server` — and this module only talks HTTP to it:
  * nothing in this repo links GPL code;
  * the voice stays loaded across app restarts (model load is the slow part);
  * an App Lab container can reach the same service later (host 172.17.0.1).

Every library node has fixed text, so its audio is synthesized once and cached
(bin/precache fills the cache ahead of time). A commit then plays from disk with
no synthesis latency; only composed sentences and braille go live to Piper.
If the server is down and `espeak-ng` is installed, that is used as a fallback
so the device still talks during bring-up.
"""
import hashlib, json, os, pathlib, queue, re, shutil, subprocess, tempfile, threading, time, wave
import urllib.request, urllib.error

LOWPASS_HZ = float(os.environ.get("CHORD_BRAILLE_LOWPASS_HZ", "4500"))   # 0 = off
LEAD_MS = float(os.environ.get("CHORD_BRAILLE_LEAD_MS", "150"))           # 0 = off

# Mixer period in frames. MEASURED 2026-11-21 (RESULTS 13:20-13:50 PST): with pygame's default 512 (ALSA period 512,
# buffer 1024 = two periods) about one service start in five played with a sample discontinuity at EVERY period
# boundary -- a 1 kHz tone showed a phase jump every 11.6 ms (= 512/44100) and 12 dB of 1 ms amplitude swing, speech
# came out as 2 ms clicks 15-20 dB over the word ("scratchy"). Which side of the DMA pointer the writer lands on is
# settled at stream start, so it was per session and looked like a codec state. aplay (large buffers) never showed it.
# 2048 = 46 ms period / 93 ms buffer: word onset is later by that much; the stream has slack. Override to experiment.
AUDIO_BUFFER = int(os.environ.get("CHORD_BRAILLE_AUDIO_BUFFER", "2048"))

def preinit_mixer():
    """Call BEFORE pygame.init() (which opens the mixer with pygame's defaults otherwise)."""
    import pygame
    pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=AUDIO_BUFFER)

SPEAKER_EQ = float(os.environ.get("CHORD_BRAILLE_SPEAKER_EQ", "0") or 0)   # measured correction (speaker_eq.py): 0 off, 1 full, 0.5 half the dB

# Peak limiter (loudness without clipping). The analog chain hard-clips at about -13 dB re full scale
# out-referred (RESULTS 2026-11-20/21): at the -10 dB mixer default that is -3 dBFS digital, and Piper's
# words are peak-normalised to 0 dBFS, so gain cannot make them louder, only clip them (2026-11-21:
# 77 = a steady +10 dB clipping ratio). LIMITER_DB lifts the whole word by that many dB and holds the
# peaks under LIMITER_CEIL_DB (digital, before pygame's 0.8 volume -> about 1.9 dB under the knee at 74).
# 0 = off (default until measured on the board; RESULTS). Numpy only: the board's venv has no scipy.
LIMITER_DB = float(os.environ.get("CHORD_BRAILLE_LIMITER_DB", "0") or 0)
LIMITER_CEIL_DB = float(os.environ.get("CHORD_BRAILLE_LIMITER_CEIL_DB", "-3"))

# The menu's volume 0..100 (settings.py, config_chord.txt) -> what the pipeline does per word. MEASURED 2026-11-21
# 14:20-15:05 (RESULTS): mixer gain clips at the -13 dB knee and a limiter alone does not raise the word level; the
# lever is the speaker-EQ strength, which trades flatness for loudness: at the same protected peak (limiter +4 dB,
# ceiling -3 dBFS) EQ 0.5 / 0.25 / 0 gave +6 / +11 / +16 dB word level over EQ 1.0. So 70 = today's sound (EQ 1.0),
# 80 = EQ 0.5, 90 = EQ 0.25, 100 = EQ off, linear in strength between the anchors; below 70 the EQ stays at 1.0 and
# pygame attenuates 0.5 dB per step (today's 0.8 at 70 and above). It is a tonal trade, confirmed by ear, not just gain.
VOLUME_ANCHORS = ((70, 1.0), (80, 0.5), (90, 0.25), (100, 0.0))
VOLUME_LIMITER_DB = 4.0
VOLUME_DB_PER_STEP = 0.5
PLAYER_VOLUME = 0.8
DEFAULT_VOLUME = 90


def volume_params(level):
    """Pipeline settings for a menu volume 0..100: {"eq", "limiter_db", "atten_db", "player_volume"}."""
    level = max(0, min(100, int(level)))
    if level < VOLUME_ANCHORS[0][0]:
        atten = VOLUME_DB_PER_STEP * (VOLUME_ANCHORS[0][0] - level)
        eq = VOLUME_ANCHORS[0][1]
    else:
        atten = 0.0
        eq = VOLUME_ANCHORS[-1][1]
        for (l0, e0), (l1, e1) in zip(VOLUME_ANCHORS, VOLUME_ANCHORS[1:]):
            if l0 <= level <= l1:
                eq = e0 + (e1 - e0) * (level - l0) / float(l1 - l0)
                break
    return {"eq": round(eq, 4), "limiter_db": VOLUME_LIMITER_DB, "atten_db": atten,
            "player_volume": round(PLAYER_VOLUME * 10 ** (-atten / 20.0), 4)}


def limit(x, rate, lift_db, ceil_db=LIMITER_CEIL_DB, lookahead_ms=5.0, release_ms=80.0):
    """Lift x (float samples, int16 scale) by lift_db and hold every peak at or under ceil_db dBFS.
    1 ms block peaks -> required gain per block -> running minimum over [-1, +lookahead+1] blocks (the
    gain is down before the peak arrives) -> exponential release (falls at once, recovers with
    release_ms) -> causal mean over lookahead blocks (a ramp, not a step) -> linear interpolation to
    samples. Every term that reaches a sample's gain is bounded by its own block's requirement, so the
    ceiling is exact, not approximate. No delay is added. ~2 ms for 5 s of 44.1 kHz on the laptop."""
    import numpy as np
    y = np.asarray(x, dtype=np.float64) * 10 ** (lift_db / 20.0)
    if lift_db <= 0 or len(y) == 0:
        return y
    return y * limiter_gain(y, rate, 32767.0 * 10 ** (ceil_db / 20.0), lookahead_ms, release_ms)


def limiter_gain(y, rate, ceil, lookahead_ms=5.0, release_ms=80.0):
    """Per-sample gain (<= 1) that holds |y| at or under ceil; see limit()."""
    import numpy as np
    from numpy.lib.stride_tricks import sliding_window_view
    B = max(1, int(round(rate * 0.001)))                        # 1 ms blocks
    nb = -(-len(y) // B)
    a = np.zeros(nb * B); a[:len(y)] = np.abs(y)
    need = np.minimum(1.0, ceil / np.maximum(a.reshape(nb, B).max(axis=1), 1e-9))
    L = max(1, int(round(lookahead_ms)))
    padded = np.concatenate([need[:1], need, np.ones(L + 1)])    # window [i-1, i+L+1]
    g = sliding_window_view(padded, L + 3).min(axis=1)[:nb]
    k = 1.0 - float(np.exp(-1.0 / max(release_ms, 1.0)))       # recovery per block
    out = g.tolist(); prev = 1.0
    for i in range(nb):                                          # 5 000 blocks for 5 s: ~1 ms
        prev += (1.0 - prev) * k
        if out[i] < prev:
            prev = out[i]
        out[i] = prev
    g = np.asarray(out)
    g = sliding_window_view(np.concatenate([np.full(L, g[0]), g]), L + 1).mean(axis=1)
    centres = (np.arange(nb) + 0.5) * B
    return np.interp(np.arange(len(y)), centres, g)



def shape(samples, rate, lowpass_hz=LOWPASS_HZ, lead_ms=LEAD_MS, eq=SPEAKER_EQ, out_rate=None,
          limiter_db=LIMITER_DB, limiter_ceil_db=LIMITER_CEIL_DB):
    """Make Piper's output sit right on the device speaker (chosen by ear 2026-11-18, RESULTS):
    a 2nd-order Butterworth low-pass at 4.5 kHz (the 28 mm speaker turns the fricative highs
    harsh) and 150 ms of silence in front (the user's call: pops on the first word went with
    it). Zero-phase, done in the frequency domain so a 5 s clip costs milliseconds, not a
    Python loop (tests/test_player.py holds the cost budget). int16 numpy in, int16 numpy out.
    eq=True also applies the measured speaker correction (speaker_eq.py) in the same pass.
    out_rate resamples in the same pass (band-limited, exact): Piper's "low" voices are 16 kHz
    and the mixer runs at 22.05 kHz — until 2026-11-18 that mismatch silently skipped ALL of
    this and the device played the raw file (RESULTS).
    limiter_db > 0 lifts the word by that much and holds the peaks under limiter_ceil_db (limit())."""
    import numpy as np
    x = np.asarray(samples, dtype=np.float64)
    out_rate = out_rate or rate
    if (lowpass_hz > 0 or eq or out_rate != rate) and len(x) > 1:
        n = 1 << (len(x) - 1).bit_length()                      # pad to a power of two: an awkward length costs 7x on the board
        spec = np.fft.rfft(x, n=n)
        f = np.fft.rfftfreq(n, 1.0 / rate)
        if lowpass_hz > 0:
            spec *= 1.0 / np.sqrt(1.0 + (f / lowpass_hz) ** 4)     # |H| of a 2nd-order Butterworth
        if eq:
            import speaker_eq
            speaker_eq.apply_spectrum(spec, f, strength=float(eq))
        if out_rate != rate:                                     # keep the bins that exist at both rates, zero the rest
            n2 = int(round(n * out_rate / rate))
            spec2 = np.zeros(n2 // 2 + 1, dtype=complex)
            m = min(len(spec), len(spec2))
            spec2[:m] = spec[:m] * (n2 / n)                      # irfft divides by its own length
            spec, n = spec2, n2
            out_len = int(round(len(x) * out_rate / rate))
        else:
            out_len = len(x)
        x = np.fft.irfft(spec, n=n)[:out_len]
    if limiter_db > 0:                                           # after EQ (which moves the peaks), before the lead-in
        x = limit(x, out_rate, limiter_db, limiter_ceil_db)
    if lead_ms > 0:
        x = np.concatenate([np.zeros(int(out_rate * lead_ms / 1000.0)), x])
    return np.clip(np.rint(x), -32768, 32767).astype(np.int16)


def shaped_wav(path, rate, channels, **shape_kw):
    """The WAV at path as int16 bytes in the mixer's format (rate, 1 or 2 channels) after
    shape(), from any 16-bit mono source rate; (None, why) when the file is not 16-bit mono
    (then the caller plays it unshaped) or on any error. Returns (bytes, "shaped").
    shape_kw (eq=, limiter_db=, ...) override the module defaults: the Player passes the
    menu volume's parameters here, per word, so a change is heard on the next word."""
    try:
        import numpy as np
        with wave.open(str(path)) as w:
            if w.getsampwidth() != 2 or w.getnchannels() != 1:
                return None, f"source is {w.getsampwidth()*8}-bit {w.getnchannels()}ch"
            if channels not in (1, 2):
                return None, f"mixer has {channels} channels"
            src_rate = w.getframerate()
            raw = w.readframes(w.getnframes())
        y = shape(np.frombuffer(raw, dtype=np.int16), src_rate, out_rate=rate, **shape_kw)
        if channels == 2:
            y = np.repeat(y, 2)                                  # interleaved L=R
        return y.tobytes(), "shaped"
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

# Speech-only respellings: the voice is given the right-hand side, the screen and the USB keyboard keep the word.
# Piper en_US-lessac-medium drops a word-initial /s/ before /k/ -- "school" came out "cool" (T-Rex 2026-12-03;
# RESULTS: the synthesized file has no hiss at all, deterministic, not a damaged cache file). Whole words, any case.
# Values may be Piper phonemes in [[ ]]; espeak-ng (the offline fallback) reads [[ ]] as ITS notation, so it gets
# the plain text.
SPEAK_AS = {"school": "[[ sˈkuːl ]]", "schools": "[[ sˈkuːlz ]]",   # Piper 1.8 phoneme input; T-Rex chose this
                                                                      # by ear over "s-cool" and [[ s k uː l ]] (2026-12-03)
            # initial s + p/t/k loses its /s/ when espeak puts the stress after the cluster (RESULTS 2026-12-03):
            # the stress mark moved after the s, as for school (T-Rex: "apply the s-cluster fix to sport and spring")
            "sport": "[[ sˈpoːɹt ]]", "sports": "[[ sˈpoːɹts ]]", "spring": "[[ sˈpɹɪŋ ]]"}


def respell(text):
    """`text` as the voice should be given it (SPEAK_AS, whole words, case-insensitive)."""
    return re.sub(r"[A-Za-z']+", lambda m: SPEAK_AS.get(m.group(0).lower(), m.group(0)), text)


DEFAULT_SERVER = os.environ.get("CHORD_BRAILLE_PIPER", "http://127.0.0.1:5057")
CACHE_ROOT = pathlib.Path(os.environ.get("CHORD_BRAILLE_CACHE",
                                          pathlib.Path.home() / ".cache" / "chord_braille" / "tts"))


class Speech:
    def __init__(self, voice="en_US-lessac-medium", server=DEFAULT_SERVER, length_scale=None,
                 cache_root=CACHE_ROOT, timeout=30.0):
        self.voice, self.server, self.length_scale, self.timeout = voice, server.rstrip("/"), length_scale, timeout
        self.cache = pathlib.Path(cache_root) / voice
        self.cache.mkdir(parents=True, exist_ok=True)
        self.jobs, self.ready = queue.Queue(), queue.Queue()
        self.state = "idle"            # idle | synth | offline
        self.backend = "piper"         # piper | espeak-ng | none
        self.last_synth_s = None       # wall time of the last live synthesis
        self._gen = 0                  # bumps on stop(); stale jobs are dropped
        threading.Thread(target=self._worker, daemon=True).start()

    # ---- cache -----------------------------------------------------------
    def key(self, text):
        """Cache key of what the voice is GIVEN (respelled), so a new respelling is synthesized fresh."""
        return hashlib.sha1(f"{self.voice}|{self.length_scale}|{respell(text)}".encode()).hexdigest()

    def cached(self, text):
        p = self.cache / (self.key(text) + ".wav")
        return p if p.exists() else None

    def synth(self, text):
        """Synthesize to the cache (blocking). Returns the WAV path."""
        p = self.cache / (self.key(text) + ".wav")
        if p.exists():
            return p
        req_d = {"text": respell(text), "voice": self.voice}
        if self.length_scale is not None:             # None = the voice's own default
            req_d["length_scale"] = self.length_scale
        body = json.dumps(req_d).encode()
        req = urllib.request.Request(self.server + "/synthesize", data=body,
                                     headers={"Content-Type": "application/json"})
        t0 = time.monotonic()
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            wav = r.read()
        self.last_synth_s = time.monotonic() - t0
        fd, tmp = tempfile.mkstemp(dir=self.cache, suffix=".part")
        with os.fdopen(fd, "wb") as f:
            f.write(wav)
        os.replace(tmp, p)
        return p

    def server_ok(self):
        try:
            with urllib.request.urlopen(self.server + "/info", timeout=2) as r:
                return json.load(r).get("voice", {}).get("name", "?")
        except Exception:
            return None

    # ---- queue -----------------------------------------------------------
    def say(self, text):
        text = (text or "").strip()
        if text:
            self.jobs.put((self._gen, text))

    def stop(self):
        self._gen += 1
        while not self.ready.empty():
            try: self.ready.get_nowait()
            except queue.Empty: break

    def _espeak(self, text):
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if not exe:
            return None
        fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd)
        subprocess.run([exe, "-w", tmp, text], check=False, capture_output=True)   # not respell: see SPEAK_AS
        return pathlib.Path(tmp)

    def _worker(self):
        while True:
            gen, text = self.jobs.get()
            if gen != self._gen:
                continue
            path = self.cached(text)
            if path is None:
                self.state = "synth"
                try:
                    path = self.synth(text); self.backend = "piper"
                except (urllib.error.URLError, OSError, TimeoutError):
                    path = self._espeak(text)
                    self.backend = "espeak-ng" if path else "none"
                self.state = "idle" if self.backend == "piper" else "offline"
            if path is not None and gen == self._gen:
                self.ready.put((path, text))


class Player:
    """Plays finished WAVs. pygame.mixer when available (main thread), else aplay."""

    MIXER_RETRY_S = 3.0     # a card that appears late (RESULTS 2026-11-19: ADSP restart) is picked up within this

    def __init__(self, use_pygame=True, clock=time.monotonic):
        self.mixer = None
        self.volume = PLAYER_VOLUME
        self.level = None                   # menu volume 0..100 (None: env knobs only, the pre-menu behaviour)
        self.params = {}                    # volume_params(level): passed to shape() per word
        self.proc = None
        self.use_pygame = use_pygame
        self.clock = clock
        self._mixer_tried = None
        self.channel = None
        self._open_mixer()

    def _open_mixer(self):
        """Open pygame.mixer if wanted and not open. Fails quietly (no card yet), retried by play()."""
        if not self.use_pygame or self.mixer:
            return
        self._mixer_tried = self.clock()
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=AUDIO_BUFFER)
            self.mixer = pygame.mixer
            print(f"player: mixer {self.mixer.get_init()} buffer={AUDIO_BUFFER} lowpass={LOWPASS_HZ} lead_ms={LEAD_MS} eq={SPEAKER_EQ}", flush=True)
        except Exception as e:
            print(f"player: mixer not available ({e}); will retry", flush=True)
            self.mixer = None

    def play(self, path):
        self.stop()
        if self.mixer is None and self.use_pygame and self.clock() - (self._mixer_tried or -1e9) >= self.MIXER_RETRY_S:
            self._open_mixer()
        if self.mixer:
            rate, _size, channels = self.mixer.get_init()
            buf, why = shaped_wav(path, rate, channels, **{k: self.params[k] for k in ("eq", "limiter_db") if k in self.params})
            if buf is None:                                      # audible difference, so say it where `journalctl` sees it
                print(f"player: RAW {path.name if hasattr(path, 'name') else path} ({why})", flush=True)
            snd = self.mixer.Sound(buffer=buf) if buf else self.mixer.Sound(str(path))
            snd.set_volume(self.volume)
            self.channel = snd.play()
        elif shutil.which("aplay"):
            self.proc = subprocess.Popen(["aplay", "-q", str(path)])

    def busy(self):
        if self.mixer:
            return bool(self.channel and self.channel.get_busy())
        return bool(self.proc and self.proc.poll() is None)

    def stop(self):
        if self.channel:
            self.channel.stop(); self.channel = None
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        self.proc = None

    def nudge(self, d):
        self.volume = min(1.0, max(0.1, self.volume + d))
        return self.volume

    def set_level(self, level):
        """Apply a menu volume 0..100 (volume_params) to every word from now on. No cache to
        invalidate: shape() runs per play, and speaker_eq._cache holds only the measured table,
        which does not depend on the strength. Returns the params, for the log."""
        self.level = max(0, min(100, int(level)))
        self.params = volume_params(self.level)
        self.volume = self.params["player_volume"]
        return self.params
