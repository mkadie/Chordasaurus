"""Alphabetical jump blocks for lists that change over time.

A list is shown sorted. Dot keys 1-6 jump to up to six contiguous blocks of
near-equal size; pick a block and it splits again, until six or fewer items
remain and each sits on its own key. The encoder scrolls item by item at any
level; encoder press selects. Pinkies: 7 = back up a level, 8 = say/enter.

Cut points move to a first-letter boundary when one is close, so blocks read
like a dictionary's thumb index ("A–C", "D–Gr"); labels are the shortest
prefixes that tell neighbouring blocks apart.
"""
BLOCK_KEYS = (1, 4, 2, 5, 3, 6)   # strongest fingers first, hands alternating
MAX_BLOCKS = len(BLOCK_KEYS)

def _key(s):
    return s.casefold()

def _prefix_apart(a, b):
    """Shortest prefix of a that differs from b's prefix of the same length."""
    a_, b_ = _key(a), _key(b)
    for i in range(1, len(a_) + 1):
        if a_[:i] != b_[:i]:
            return a[:i]
    return a

def cut_points(n, k, items, tolerance=0.25):
    size = n / k
    cuts = []
    for j in range(1, k):
        ideal = round(j * size)
        best = ideal
        slack = max(1, int(size * tolerance))
        for d in range(0, slack + 1):
            for c in (ideal - d, ideal + d):
                if 0 < c < n and _key(items[c])[:1] != _key(items[c - 1])[:1]:
                    best = c; break
            else:
                continue
            break
        cuts.append(best)
    cuts = sorted(set(c for c in cuts if 0 < c < n))
    return cuts

def blocks(items):
    """Return [(key, label, sublist)] for one level of a sorted list."""
    items = sorted(items, key=_key)
    n = len(items)
    if n <= MAX_BLOCKS:
        return [(BLOCK_KEYS[i], it, [it]) for i, it in enumerate(items)]
    cuts = [0] + cut_points(n, MAX_BLOCKS, items) + [n]
    out = []
    for i in range(len(cuts) - 1):
        sub = items[cuts[i]:cuts[i + 1]]
        first, last = sub[0], sub[-1]
        lo = _prefix_apart(first, items[cuts[i] - 1]) if cuts[i] > 0 else first[:1]
        hi = _prefix_apart(last, items[cuts[i + 1]]) if cuts[i + 1] < n else last[:1]
        label = lo if _key(lo) == _key(hi) else f"{lo}–{hi}"
        out.append((BLOCK_KEYS[i], label, sub))
    return out

def presses_to_reach(n):
    """Block presses before a list of n items is down to single items."""
    p = 0
    while n > MAX_BLOCKS:
        n = -(-n // MAX_BLOCKS); p += 1
    return p + 1
