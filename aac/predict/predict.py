"""Adaptive word and phrase prediction for the Perkins apps (DECISIONS 2026-11-28, "Apps and the encoder").

Word prediction is the standard adaptive kind: candidates for the typed prefix are ranked by corpus frequency
(en_words.tsv, Zipf scale) raised by how often THIS user has used the word (log of the count), so the list
learns the user. A word typed in full that is not in the base list is learned after its LEARN_AFTER-th use;
before that it is never offered (one typo must not become a prompt).

Phrase prediction: given the words of the line so far, the phrases whose words start with them, longest
match of the user's own saved phrases first, then the library's, then shortest.

No pygame, no numpy, stdlib only: runs under the tests and on the board as is.
"""
import bisect, json, math, os, pathlib, re, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
WORDS_TSV = HERE / "en_words.tsv"
BLOCKLIST = HERE / "blocklist.txt"
USER_FILE = "predict_user.json"
LEARN_AFTER = 2          # uses before an unknown word is offered
USE_WEIGHT = 1.0         # score = zipf + USE_WEIGHT * log2(1 + uses)
WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")


def _blocked(path=BLOCKLIST):
    try:
        return {ln.strip() for ln in pathlib.Path(path).read_text().splitlines() if ln.strip() and not ln.startswith("#")}
    except OSError:
        return set()


class WordPredictor:
    def __init__(self, data_dir=None, words_tsv=WORDS_TSV, blocklist=BLOCKLIST):
        self.base = {}
        for ln in pathlib.Path(words_tsv).read_text(encoding="utf-8").splitlines():
            if ln and not ln.startswith("#"):
                w, z = ln.split("\t")
                self.base[w] = float(z)
        self.blocked = _blocked(blocklist)
        self.path = pathlib.Path(data_dir) / USER_FILE if data_dir else None
        self.uses = {}                                   # word -> [count, last_used_epoch_s]
        if self.path and self.path.exists():
            try:
                self.uses = {w: list(v) for w, v in json.loads(self.path.read_text()).items()}
            except (OSError, ValueError):
                self.uses = {}
        self._rebuild()

    def _rebuild(self):
        # uses entries are [count, last_used] or [count, last_used, 1] = added on purpose (add_word)
        known = set(self.base) | {w for w, v in self.uses.items() if v[0] >= LEARN_AFTER or v[2:3] == [1]}
        self.sorted = sorted(w for w in known if w not in self.blocked)

    def score(self, w):
        n = self.uses.get(w, (0, 0))[0]
        return self.base.get(w, 0.0) + USE_WEIGHT * math.log2(1 + n)

    def candidates(self, prefix, n=3):
        """Up to n words that start with prefix and are longer than it, best first."""
        p = (prefix or "").lower()
        if not p or not WORD.fullmatch(p.rstrip("'")):
            return []
        i = bisect.bisect_left(self.sorted, p)
        out = []
        while i < len(self.sorted) and self.sorted[i].startswith(p):
            w = self.sorted[i]
            if len(w) > len(p):
                out.append(w)
            i += 1
        out.sort(key=lambda w: (-self.score(w), w))
        return out[:n]

    def learn(self, word):
        """The user committed this word (typed it and pressed space, or accepted it)."""
        w = (word or "").lower().strip(".,;:!?\"()")
        if not WORD.fullmatch(w) or w in self.blocked:
            return
        e = self.uses.setdefault(w, [0, 0])
        e[0] += 1; e[1] = int(time.time())
        if w not in self.base and e[0] == LEARN_AFTER:
            self._rebuild()
        self.save()

    def add_word(self, word):
        """The user spelled this word out and chose it (Spell it, user 2026-12-03): offered from now on,
        no LEARN_AFTER wait. Counts as one use. Returns True if the word was new to the list."""
        w = (word or "").lower().strip(".,;:!?\"()")
        if not WORD.fullmatch(w):
            return False
        new = w not in self.base and w not in self.sorted
        e = self.uses.setdefault(w, [0, 0])
        e[0] += 1; e[1] = int(time.time())
        if len(e) < 3:
            e.append(1)
        if new:
            self._rebuild()
        self.save()
        return new

    def save(self):
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".predict_user.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.uses, f)
        os.replace(tmp, self.path)


def _words(s):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", (s or "").lower())


class PhrasePredictor:
    """phrases: iterable of (text, source) with source "user" or "library"."""
    def __init__(self, phrases=()):
        self.items = []
        seen = set()
        for text, src in phrases:
            t = (text or "").strip()
            k = t.casefold()
            if t and k not in seen:
                seen.add(k); self.items.append((t, src, _words(t)))

    def add(self, text, source="user"):
        t = (text or "").strip()
        if t and all(t.casefold() != x[0].casefold() for x in self.items):
            self.items.append((t, source, _words(t)))

    def candidates(self, line, n=3):
        """Phrases that continue `line` (its words are a prefix of the phrase's words, phrase is longer)."""
        typed = _words(line)
        if not typed:
            return []
        hits = [(t, src, w) for t, src, w in self.items if len(w) > len(typed) and w[:len(typed)] == typed]
        hits.sort(key=lambda h: (h[1] != "user", len(h[2]), h[0]))
        return [h[0] for h in hits[:n]]
