"""User lists under the left thumb — configurable, editable on the fly.

Thumb first, then a dot key, opens a list. Default assignment (T-Rex,
2026-10-08); slots 7 and 8 are open, with proposals marked.
"""
import json, pathlib, time

DEFAULT_LISTS = {
    1: "Phrases",        # saved compositions land here
    4: "Words",
    2: "Autocomplete",   # ranked, not alphabetical: top 6 on keys
    5: "Letters",
    3: "Numbers",
    6: "Equations",
    7: "(open — proposal: People)",
    8: "(open — proposal: History, last things said)",
}

class UserLists:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {}

    def items(self, name):
        return [e["text"] for e in self.data.get(name, [])]

    def add(self, name, text):
        lst = self.data.setdefault(name, [])
        for e in lst:
            if e["text"].casefold() == text.casefold():
                return False
        lst.append({"text": text, "added": int(time.time()), "uses": 0})
        self.save(); return True

    def used(self, name, text):
        for e in self.data.get(name, []):
            if e["text"] == text: e["uses"] += 1
        self.save()

    def remove(self, name, text):
        self.data[name] = [e for e in self.data.get(name, []) if e["text"] != text]
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.data, indent=1, ensure_ascii=False))

def autocomplete(prefix, base_freq, user_counts=None, n=6, integrated=True):
    """Rank completions of prefix. Standard: base word frequency only.
    Integrated: the user's own usage counts weigh in, so their words rise."""
    p = prefix.casefold()
    user_counts = user_counts or {}
    words = set(w for w in base_freq if w.casefold().startswith(p))
    if integrated:
        words |= set(w for w in user_counts if w.casefold().startswith(p))
    def score(w):
        s = base_freq.get(w, 0)
        if integrated: s += 1000 * user_counts.get(w, 0)
        return s
    return sorted(words, key=lambda w: (-score(w), w))[:n]
