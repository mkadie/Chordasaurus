"""Compose buffer: selections from any source build one utterance.

Sources: braille words, library phrases, and the thumb lists (phrases, words,
letters, numbers, autocomplete, equations, ...). One part -> Enter says it.
Two or more parts -> Enter offers Say / Save / Both (keys 1 / 4 / 2).
Letters and digits that follow each other join without spaces ("c a t" -> "cat").
"""
from dataclasses import dataclass, field

JOINS_TIGHT = {"letter", "number"}
NO_AUTO_SPACE = {"math"}   # math parts carry their own spacing in `text`
CHOICES = {1: "say", 4: "save", 2: "both"}

@dataclass
class Part:
    text: str
    kind: str = "word"      # word | phrase | letter | number | math | braille | suffix
    spoken: str = ""        # how it is said, if different from text (math: "×" -> "times")

@dataclass
class Compose:
    parts: list = field(default_factory=list)
    pending: bool = False   # waiting for Say / Save / Both

    def add(self, text, kind="word", spoken=""):
        self.parts.append(Part(text, kind, spoken)); self.pending = False

    def backspace(self):
        if self.parts: self.parts.pop()
        self.pending = False

    def text(self):
        out = ""
        for i, p in enumerate(self.parts):
            prev = self.parts[i - 1] if i else None
            tight = prev is not None and (
                (p.kind in JOINS_TIGHT and prev.kind == p.kind)
                or (p.kind in NO_AUTO_SPACE and prev.kind in NO_AUTO_SPACE | JOINS_TIGHT)
                or (prev.kind in NO_AUTO_SPACE and p.kind in JOINS_TIGHT)
                or p.kind == "suffix" or prev.kind == "prefix")
            out += p.text if (i == 0 or tight) else " " + p.text
        return out.strip()

    def spoken(self):
        """What the voice says: spoken forms joined by spaces."""
        return " ".join((p.spoken or p.text).strip() for p in self.parts if (p.spoken or p.text).strip())

    def enter(self):
        """Returns ('say', text) for one part, or ('choose', text) for two or more."""
        if not self.parts: return ("none", "")
        if len(self.parts) == 1: return self._finish("say")
        self.pending = True
        return ("choose", self.text())

    def choose(self, key):
        if not self.pending or key not in CHOICES: return ("none", "")
        return self._finish(CHOICES[key])

    def _finish(self, action):
        text = self.text(); self.parts = []; self.pending = False
        return (action, text)

    # enter()/choose() return the written text; speak compose.spoken() BEFORE
    # calling them when the parts have spoken forms (math).
