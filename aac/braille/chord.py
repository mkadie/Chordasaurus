"""Perkins chord resolution — reference implementation.

Runtime-portable logic (CONVENTIONS.md rule): this is the algorithm the STM32 sketch
implements; Python here is the reference and the test oracle.

A chord is every key that was down at any moment between the first press and
the moment ALL keys are up again. It is emitted on that final release, never on
a timer. Rollover is therefore free: press 1, 2, release 1, press 4, release
all -> {1, 2, 4}.

Key ids (Perkins dot numbers; top and bottom key sets map to the same ids):
    1 2 3  left index, middle, ring      4 5 6  right index, middle, ring
    7      left pinky  (backspace)       8      right pinky (enter)
    "S"    either thumb (space)
"""
from dataclasses import dataclass

VALID = {1, 2, 3, 4, 5, 6, 7, 8, "S"}

@dataclass(frozen=True)
class Chord:
    keys: frozenset
    t_first: int      # ms of first press
    t_last: int       # ms of final release

    @property
    def dots(self):
        return frozenset(k for k in self.keys if isinstance(k, int) and k <= 6)

    @property
    def mask(self):
        m = 0
        for d in self.dots:
            m |= 1 << (d - 1)
        return m

    @property
    def cell(self):
        return chr(0x2800 + self.mask)

class ChordResolver:
    def __init__(self):
        self.down, self.seen, self.t0 = set(), set(), None

    def event(self, key, pressed, t_ms):
        """Feed one key edge. Returns a Chord when the last key is released."""
        if key not in VALID:
            raise ValueError(f"unknown key {key!r}")
        if pressed:
            if not self.down and not self.seen:
                self.t0 = t_ms
            self.down.add(key); self.seen.add(key)
            return None
        self.down.discard(key)
        if self.down or not self.seen:
            return None
        chord = Chord(frozenset(self.seen), self.t0, t_ms)
        self.seen, self.t0 = set(), None
        return chord
