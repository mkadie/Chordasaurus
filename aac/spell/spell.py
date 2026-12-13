"""Spell it: phone-style predictive spelling on the eight finger keys (user, 2026-12-03; docs/SPELL.md).

    letters   Each finger key holds a group of letters in alphabetical order (GROUPS); key 8 holds numbers
              and punctuation. TAP keys to spell: one tap per letter, the key not the letter, as on the old
              phones with predictive text. The words that key sequence can spell are ranked by how common
              they are and how often this user has used them (predict.WordPredictor) and shown live by the
              keys that will pick them. Vowels after the first letter are optional: "h l p" and "h e l p"
              both find "help" (skip_vowels).
    choose    The SELECT thumb (right by default) shows the 8 best words on the 8 keys, ordered by a score
              of frequency and this user's use whose weights adapt to the user's choices (WEIGHTS), whole
              words and longer ones that start the same way (autocompletion). Press a key = that word.
              SELECT again = the next 8. BACK (left) = back to the letters, the taps kept.
    hold      To spell an exact letter (a name, a word the dictionary lacks): HOLD a key and its letters come
              up on the OTHER keys -- the other hand's keys first, in reading order -- and pressing one of
              them adds exactly that letter. Key 8 (numbers and punctuation) works only this way; the thumbs
              page through its lists while it is held. Sentence punctuation picked with nothing typed is
              entered at once. A sequence typed only from held letters is offered as written, first;
              choosing a spelled-out word adds it to the word list at once (user, 2026-12-03).
    back      BACK with taps = delete the last tap; with nothing typed = finished, back to the main menu.
              Spell it stays open after each word until then.
    cancel    Both thumbs = cancel: the words entered in this Spell it session are taken back out.

Timing (latency is accessibility, CONVENTIONS.md): a tap counts on RELEASE and never waits for a timer. A second
key pressed while the first is down is a pick, unless it came within OVERLAP_MS of the first press (fast
typing rolls over: the first key was a tap). HOLD_MS only decides when the held key's list is shown and
spoken, and that a long press released without a pick did nothing. Both are config values.

No pygame, no I/O beyond predict.WordPredictor's user file: runs under the tests and on the board.
"""
import json, math, os

THUMBS = ("SL", "SR")
LEFT, RIGHT = (1, 2, 3, 7), (4, 5, 6, 8)          # each hand index -> pinky (7 / 8 = the pinkies)

# The alphabet runs down the left hand, then down the right; key 8 (right pinky) is numbers and punctuation.
LETTER_KEYS = (1, 2, 3, 7, 4, 5, 6)
SYMBOL_KEY = 8
# Picked by measurement (aac/spell/layout.py, RESULTS 2026-12-03 "Spell it"): of the 21 ways to cut the
# alphabet into 7 runs of 3-4 letters, the fewest presses per word on wordfreq's English (4.30; the phone's
# grouping 4.30, the worst 4.37 -- the choice matters little). At most 4 letters per key, so a held key's
# letters all land on the other hand's 4 keys.
GROUPS = ("abcd", "efgh", "ijkl", "mno", "pqrs", "tuv", "wxyz")
SYMBOL_PAGES = (".,?!'-:", "0123456", "789@&/;", "_+=()#%")     # page 4: the rest of an email address
SENTENCE_PUNCT = ".,?!:;"                          # picked with nothing typed: entered at once, joined to the word
SYMBOL_NAMES = {".": "period", ",": "comma", "?": "question mark", "!": "exclamation mark", "'": "apostrophe",
                "-": "dash", ":": "colon", ";": "semicolon", "@": "at", "&": "and", "/": "slash",
                "_": "underscore", "+": "plus", "=": "equals", "(": "open bracket", ")": "close bracket",
                "#": "hash", "%": "percent"}
# Rank order of words on the keys: index fingers first, as the library trees order their shelves.
WORD_KEYS = (1, 4, 2, 5, 3, 6, 7, 8)
PAGE = len(WORD_KEYS)
HOLD_MS = 350          # a key held this long with no second key shows (and speaks) its list
OVERLAP_MS = 120       # a second key sooner than this after the first press is fast typing, not a pick


def pick_keys(held):
    """The keys that pick from a held key's list, in order: the other hand's keys, then this hand's others."""
    own, other = (LEFT, RIGHT) if held in LEFT else (RIGHT, LEFT)
    return other + tuple(k for k in own if k != held)


def say_char(c):
    return SYMBOL_NAMES.get(c, c)


def written(w):
    """The word as it is entered: "i" and its contractions get their capital."""
    return "I" + w[1:] if w == "i" or w.startswith("i'") else w


VOWELS = "aeiou"                                   # "y" counts as a consonant
# Word order (user, 2026-12-03: "word order based on use, with user input adjusting weights as it goes"). Every
# word that fits the keys is scored and the list is sorted by that score -- no fixed "exact length first":
#     score = zipf (English frequency) + use * log2(1 + times this user chose it) + exact * (word complete)
#             + skip * (vowels left out) + extra * (letters still to type)
# Starting weights from simulation (aac/spell/simulate.py; RESULTS 2026-12-03 "Spell it: word order"): scored
# order 4.19 presses/word vs 4.30 exact-first; a penalty on letters still to type only hurt.
# Learning (Speller._choose -> chose()): when a word is chosen, every earlier tap at which it was NOT yet in
# the 8 shown is a ranking miss: the weights move toward the chosen word's features and away from the 8th
# word's. A first version learned "chosen beats everything listed above it" and made the order WORSE
# (3.64 -> 4.03 presses/word, RESULTS): people stop as soon as the word appears, so that taught it the
# stopping habit, not the preference. The second (this one) is neutral at best (3.58 -> 3.63 with the use
# weight frozen), so adapt is OFF by default: the per-word use counts are what learns the user (4.04 -> 3.58).
# Optional vowels (skip_vowels) are OFF by default too: they never saved presses, not even for a user who
# leaves a vowel out only when it helps (RESULTS 2026-12-03 "vowels"). skip 0.0 is the best weight for
# someone who switches them on and types consonants (4.37 presses/word; -1.5 buries the skeletons: h l p ->
# help 11th). LIMITS keep one odd session from wrecking the order.
WEIGHTS = {"use": 1.0, "exact": 0.5, "skip": 0.0, "extra": 0.0, "tree": 0.0}
LIMITS = {"use": (0.0, 3.0), "exact": (-2.0, 4.0), "skip": (-4.0, 1.0), "extra": (-1.5, 0.5), "tree": (-8.0, 0.0)}
# Words the trees already reach (T-Rex 2026-12-03: "when you go to spelling you are often going to be typing new
# words / words that can't be reached by the regular trees ... maybe this should be a configuration option").
# TREE_MODES, set with set_tree_words(): "keep" = ranked like any word; "lower" = the "tree" weight below is
# applied to them, so out-of-tree words come first; "hide" = never offered (held letters still spell them).
TREE_MODES = {"keep": 0.0, "lower": -2.0, "hide": None}
LEARN_RATE = 0.03
LEARNED = ("exact", "skip", "extra")   # "use" is not learned: missed words are mostly first-time words (no uses),
                                       # so learning it taught "use does not matter" (RESULTS 2026-12-03)
WEIGHTS_FILE = "spell_weights.json"
POOL = 40              # longer words considered per lookup, in English-frequency order (+ every word the user used)
MAX_OPTIONAL = 5       # words with more optional vowels offer only "all typed" and "all left out"


def skeleton(letters):
    """First letter, then the consonants: "help" -> "hlp", "about" -> "abt"."""
    return letters[:1] + "".join(c for c in letters[1:] if c not in VOWELS)


def variants(letters):
    """The ways a word can be typed when vowels are optional (never the first letter): [(letters typed,
    vowels left out)], the full word first. "help" -> [("help", 0), ("hlp", 1)]."""
    opt = [i for i in range(1, len(letters)) if letters[i] in VOWELS]
    if len(opt) > MAX_OPTIONAL:
        return [(letters, 0), (skeleton(letters), len(opt))]
    out = []
    for mask in range(1 << len(opt)):
        skip = {opt[j] for j in range(len(opt)) if mask >> j & 1}
        out.append(("".join(c for i, c in enumerate(letters) if i not in skip), len(skip)))
    return out


class SpellDict:
    """Key-sequence index over a WordPredictor's words. A word's signature is the group of each of its
    letters (apostrophes skipped, so "dont" finds "don't"); words with other characters are not offered.
    skip_vowels: any vowel but the first letter may be left out ("h l p" and "h e l p" both find "help")."""

    def __init__(self, predictor, groups=GROUPS, keys=LETTER_KEYS, skip_vowels=False, weights=None, adapt=False):
        self.p = predictor
        self.groups = tuple(groups)
        self.gi = {c: str(i) for i, g in enumerate(self.groups) for c in g}
        self.key_group = dict(zip(keys, range(len(self.groups))))
        self.skip_vowels, self.adapt = skip_vowels, adapt
        self.wpath = predictor.path.parent / WEIGHTS_FILE if getattr(predictor, "path", None) else None
        self.w = dict(WEIGHTS)
        if weights:
            self.w.update(weights)
        elif self.wpath is not None and self.wpath.exists():
            try:
                self.w.update({k: float(v) for k, v in json.loads(self.wpath.read_text()).items() if k in WEIGHTS})
            except (OSError, ValueError):
                pass
        self.info, self.exact, self.by_first = {}, {}, {}
        for w in sorted(predictor.sorted, key=lambda w: (-predictor.base.get(w, 0.0), w)):
            self._add(w)
        self.last = {}                                    # features of the last lookup's words (for chose())
        self.tree, self.tree_mode = set(), "keep"         # set_tree_words()

    def sig(self, word):
        out = []
        for c in word:
            if c == "'":
                continue
            g = self.gi.get(c)
            if g is None:
                return None
            out.append(g)
        return "".join(out)

    def _add(self, w):
        fs = self.sig(w)
        if not fs or w in self.info:
            return
        letters = w.replace("'", "")
        vs = variants(letters) if self.skip_vowels else [(letters, 0)]
        self.info[w] = [("".join(self.gi[c] for c in v), v, n) for v, n in vs]     # (signature, letters, skipped)
        for s, _, _ in self.info[w]:
            self.exact.setdefault(s, []).append(w)
        self.by_first.setdefault(fs[0], []).append(w)    # English-frequency order; new words (zipf 0) at the end

    def learned(self, word):
        """The predictor counted a use of `word` (or added it): index it if it is new. Use counts are read
        live from the predictor, so nothing else needs moving."""
        self._add((word or "").lower())

    def set_tree_words(self, words, mode="keep", weight=None):
        """The words the trees reach, and how Spell it treats them (TREE_MODES). weight overrides the mode's."""
        assert mode in TREE_MODES, mode
        self.tree, self.tree_mode = {w.lower() for w in words}, mode
        self.w["tree"] = (TREE_MODES[mode] or 0.0) if weight is None else float(weight)

    def features(self, w, exact, skipped, extra):
        n = self.p.uses.get(w, (0, 0))[0]
        return {"use": math.log2(1 + n), "exact": float(exact), "skip": float(skipped), "extra": float(extra),
                "tree": float(w in self.tree)}

    def score(self, w, f):
        return self.p.base.get(w, 0.0) + sum(self.w[k] * f[k] for k in WEIGHTS)

    def candidates(self, slots, n=PAGE):
        """slots: [(key, char or None)] -- None = a tap (any letter of the key's group), char = held pick.
        Returns up to n words, best score first; the slots as written come first when every slot is a held
        pick (a word spelled out letter by letter is meant as written)."""
        lits = [c for _, c in slots]
        literal = "".join(lits) if slots and None not in lits else None
        sig, fixed = [], {}
        for key, c in slots:
            if c is None:
                g = self.key_group.get(key)
                if g is None:
                    return []
                sig.append(str(g))
            elif c == "'":
                continue
            elif c in self.gi:
                fixed[len(sig)] = c
                sig.append(self.gi[c])
            else:
                self.last = {}
                return [literal] if literal else []       # a digit or symbol: no dictionary word has it
        sig = "".join(sig)
        L = len(sig)
        pool = {}

        def consider(w):
            if w in pool or (self.tree_mode == "hide" and w in self.tree):
                return False
            best = None
            for s, letters, skipped in self.info[w]:          # the way of typing it that scores best
                if s.startswith(sig) and all(letters[i] == c for i, c in fixed.items()):
                    f = self.features(w, len(s) == L, skipped, len(s) - L)
                    sc = self.score(w, f)
                    if best is None or sc > best[0]:
                        best = (sc, f)
            if best is None:
                return False
            pool[w] = best[1]
            return True

        if sig:
            for w in self.exact.get(sig, ()):
                consider(w)
            got = 0
            for w in self.by_first.get(sig[0], ()):
                if got >= POOL:
                    break
                got += consider(w)
            for w, v in self.p.uses.items():               # a word this user chose can outrank any frequency
                if v[0] > 0 and w in self.info:
                    consider(w)
        self.last = pool
        best = sorted(pool, key=lambda w: (-self.score(w, pool[w]), w))
        out = [literal] if literal else []
        out += [w for w in best if w != literal]
        return out[:n]

    def chose(self, word, slots):
        """The user chose `word` after typing `slots`. For each earlier tap at which `word` was not yet among
        the 8 shown (but did fit the keys), nudge the weights toward its features and away from the 8th
        word's, so next time it shows a tap sooner. Saved per user."""
        if not self.adapt or len(slots) < 2:
            return
        moved = False
        for j in range(1, len(slots)):
            top = self.candidates(slots[:j], PAGE)
            f = self.last.get(word)
            if word in top or f is None or len(top) < PAGE or top[-1] not in self.last:
                continue
            g = self.last[top[-1]]
            for k in LEARNED:
                lo, hi = LIMITS[k]
                self.w[k] = min(hi, max(lo, self.w[k] + LEARN_RATE * (f[k] - g[k])))
            moved = True
        if moved and self.wpath is not None:
            tmp = self.wpath.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.w))
            os.replace(tmp, self.wpath)


class Speller:
    """The Spell it state machine. key()/tick() return events for the host:
        ("word", text, kind)   enter this (kind "word", or "suffix" for punctuation joined to the last word)
        ("prompt", text)       speak this as a prompt (the host decides: visually impaired mode)
        ("note", text)         status text, also spoken as a prompt
        ("new", text)          a spelled-out word just joined the word list (the host keeps it for filing)
        ("exit",)              finished: back to the main menu
        ("cancel", n)          cancelled: take the last n entered words back out, back to the main menu
    """

    def __init__(self, words, select="SR", back="SL", hold_ms=HOLD_MS, overlap_ms=OVERLAP_MS, learn=True):
        assert {select, back} == set(THUMBS), "select and back are the two thumbs"
        self.d = words
        self.select, self.back = select, back
        self.hold_ms, self.overlap_ms = hold_ms, overlap_ms
        self.learn = learn               # False: chosen words teach nothing (an email address is not vocabulary)
        self.slots = []                  # [(key, char or None)]
        self.mode = "letters"            # letters | choose
        self.hold = None                 # {"key", "t", "page", "picked", "shown"} while a finger key leads
        self.page = 0                    # choose: page of 8
        self.cands = []                  # letters: live list; choose: the list being chosen from
        self.down = set()                # finger keys physically down
        self.swallow = set()             # finger keys whose release must be ignored
        self.thumbs = set()              # thumbs in the current thumb gesture
        self.thumbs_down = set()
        self.thumb_paged = False         # a thumb turned a held key's page: its release is not a gesture
        self.entered = 0                 # words entered this session (cancel takes them out)

    # ---- input ----------------------------------------------------------------------------------
    def key(self, k, pressed, t):
        if k in THUMBS:
            return self._thumb(k, pressed, t)
        if pressed:
            self.down.add(k)
        else:
            self.down.discard(k)
        if k in self.swallow:
            if not pressed:
                self.swallow.discard(k)
            return []
        if self.mode == "choose":
            if pressed:
                self.swallow.add(k)
                return self._choose(k)
            return []
        h = self.hold
        if pressed:
            if h is None:
                self.hold = {"key": k, "t": t, "page": 0, "picked": False, "shown": False}
                return []
            if k == h["key"]:
                return []
            if not h["picked"] and not h["shown"] and t - h["t"] < self.overlap_ms:
                self.swallow.add(h["key"])                   # fast typing: the first key was a tap
                self.hold = {"key": k, "t": t, "page": 0, "picked": False, "shown": False}
                return self._tap(h["key"])
            self.swallow.add(k)
            return self._pick(h, k)
        if h is not None and k == h["key"]:
            self.hold = None
            if h["picked"]:
                return []
            # A long press with no pick is still a tap (T-Rex 2026-12-10, bench log: presses of 0.5-0.7 s
            # were dropped as "nothing chosen"). The held list was only shown; the left thumb deletes the tap.
            return self._tap(k)
        return []

    def tick(self, t):
        h = self.hold
        if h is not None and not h["shown"] and not h["picked"] and t - h["t"] >= self.hold_ms:
            h["shown"] = True
            return [("prompt", self._options_spoken(h))]
        return []

    def _thumb(self, k, pressed, t):
        if pressed:
            self.thumbs_down.add(k)
            if self.hold is not None and self.mode == "letters":   # a thumb while a key is held: page its list
                h = self.hold
                pages = self._pages(h["key"])
                h["page"] = (h["page"] + (1 if k == self.select else -1)) % len(pages)
                h["shown"] = True
                self.thumb_paged = True
                return [("prompt", self._options_spoken(h))]
            self.thumbs.add(k)
            return []
        self.thumbs_down.discard(k)
        if self.thumb_paged:
            if not self.thumbs_down:
                self.thumb_paged = False
                self.thumbs = set()
            return []
        if self.thumbs_down:
            return []                                              # wait for every thumb to come up
        g, self.thumbs = self.thumbs, set()
        if g == {self.select, self.back}:
            n, self.entered = self.entered, 0
            self._reset()
            return [("cancel", n)]
        if g == {self.select}:
            return self._select()
        if g == {self.back}:
            return self._back()
        return []

    # ---- actions --------------------------------------------------------------------------------
    def _refresh(self):
        self.cands = self.d.candidates(self.slots, PAGE) if self.slots else []

    def _tap(self, k):
        if k == SYMBOL_KEY:
            return [("note", "hold for numbers and punctuation")]
        self.slots.append((k, None))
        self._refresh()
        return [("prompt", self.cands[0] if self.cands else "no words")]

    def _pages(self, key):
        return SYMBOL_PAGES if key == SYMBOL_KEY else (self.d.groups[self.d.key_group[key]],)

    def options(self, h):
        """(key, char) pairs the held key offers on its current page."""
        opts = self._pages(h["key"])[h["page"]]
        return list(zip(pick_keys(h["key"]), opts))

    def _options_spoken(self, h):
        return ", ".join(say_char(c) for _, c in self.options(h))

    def _pick(self, h, k):
        ch = dict(self.options(h)).get(k)
        if ch is None:
            return [("note", "nothing on that key")]
        h["picked"] = True
        if ch in SENTENCE_PUNCT and not self.slots:
            self.entered += 1
            return [("word", ch, "suffix")]
        self.slots.append((h["key"], ch))
        self._refresh()
        return [("prompt", say_char(ch))]

    def _select(self):
        if self.mode == "choose":
            n = len(self.d.candidates(self.slots, (self.page + 2) * PAGE))
            self.page = self.page + 1 if n > (self.page + 1) * PAGE else 0
            self.cands = self.d.candidates(self.slots, (self.page + 1) * PAGE)[self.page * PAGE:]
            return [("prompt", ", ".join(self.cands))]
        if not self.slots:
            return [("note", "type letters first")]
        if not self.cands:
            return [("note", "no words: hold keys to spell letters")]
        self.mode, self.page = "choose", 0
        return [("prompt", ", ".join(self.cands))]

    def _back(self):
        if self.mode == "choose":
            self.mode, self.page = "letters", 0
            self._refresh()
            return [("prompt", "letters")]
        if self.slots:
            self.slots.pop()
            self._refresh()
            return [("prompt", self.cands[0] if self.cands else "empty")]
        self._reset()
        return [("exit",)]

    def _choose(self, k):
        i = WORD_KEYS.index(k) if k in WORD_KEYS else len(self.cands)
        if i >= len(self.cands):
            return [("note", "no word on that key")]
        w = self.cands[i]
        ev = [("word", written(w), "word")]
        if self.learn:
            self.d.chose(w, self.slots)                            # adjust the weights (before the count)
            if w in self.d.info:                                   # a dictionary word: count the use
                self.d.p.learn(w)
                self.d.learned(w)
            elif self.d.p.add_word(w):                             # spelled out: in the word list from now on
                self.d.learned(w)                                  # (user 2026-12-03), and the host files it
                ev.append(("new", written(w)))                     # under New words for the edit mode
        self.slots, self.mode, self.page, self.cands = [], "letters", 0, []
        self.entered += 1
        return ev

    def _reset(self):
        self.slots, self.mode, self.page, self.cands, self.hold = [], "letters", 0, [], None

    # ---- what the screen shows -----------------------------------------------------------------
    def pattern(self):
        """The typed sequence: a tap shows its key's letters, a held pick shows the letter itself."""
        out = []
        for key, c in self.slots:
            out.append(self.d.groups[self.d.key_group[key]] if c is None else c.upper())
        return " ".join(out)

    def labels(self):
        """{key: (top line, bottom line, which is live: 0 or 1)} for the 8 finger keys."""
        words = {k: (written(self.cands[i]) if i < len(self.cands) else "") for i, k in enumerate(WORD_KEYS)}
        h = self.hold
        if self.mode == "letters" and h is not None and (h["shown"] or h["picked"]):
            opts = dict(self.options(h))
            out = {k: (opts.get(k, ""), "", 0) for k in LEFT + RIGHT}
            out[h["key"]] = ("held", "", 0)
            return out
        out = {}
        for k in LEFT + RIGHT:
            letters = "1 .?" if k == SYMBOL_KEY else self.d.groups[self.d.key_group[k]]
            out[k] = (letters, words[k], 1 if self.mode == "choose" else 0)
        return out

    def view(self):
        h = self.hold
        return {"mode": self.mode, "pattern": self.pattern(), "cands": list(self.cands), "page": self.page,
                "labels": self.labels(), "held": h["key"] if h and (h["shown"] or h["picked"]) else None,
                "thumbs": self.thumb_labels()}

    def thumb_labels(self):
        if self.hold is not None and self.mode == "letters":
            if len(self._pages(self.hold["key"])) > 1:
                return {self.back: "prev page", self.select: "next page"}
            return {self.back: "", self.select: ""}
        if self.mode == "choose":
            return {self.back: "letters", self.select: "more words"}
        return {self.back: "delete" if self.slots else "done", self.select: "words"}

    def tft_text(self):
        """(mode, status) for today's firmware: two text fields, ~10 and ~21 characters."""
        h = self.hold
        if self.mode == "letters" and h is not None and (h["shown"] or h["picked"]):
            return ("Hold " + self._pages(h["key"])[h["page"]][:5],
                    " ".join(f"{k}{c}" for k, c in self.options(h))[:21])
        if self.mode == "choose":
            return ("Choose", " ".join(f"{k}{written(w)}" for k, w in zip(WORD_KEYS, self.cands))[:21])
        if not self.slots:
            return ("Spell it", "tap letters; R=words")
        top = written(self.cands[0]) if self.cands else "?"
        return (top[:10], " ".join(written(w) for w in self.cands[1:])[:21] or self.pattern()[:21])
