"""Which letters go on which key? Measure every way to cut the alphabet into 7 runs (docs/SPELL.md).

    python -X utf8 aac/spell/layout.py [--sizes 3-4] [--top 10]

Cost model (presses to enter one word with Spell it, the user watching the live word list):
    tap the word's keys one by one; after k taps, if the word is among the 8 words the list shows
    (exact-length words first, then longer words that start that way, each best first) the user stops:
    k taps + SELECT + the word's key. A word still not in the first 8 after all its letters: SELECT pages
    through 8 at a time. A word the dictionary lacks: every letter held and picked (2 presses each, plus
    page turns for symbols), then SELECT + key.
Words are weighted by how often they are used (wordfreq Zipf, en_words.tsv): the result is presses per
word of running English text, not per dictionary entry. A second figure runs the findability study's 327
sentences (the findability study, AAC-Findability-Vocabulary-Research), against the depth of each word in the v1 autofill word tree.

Stdlib only. Writes nothing; prints a table for RESULTS.md.
"""
import argparse, itertools, os, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "aac" / "predict"))
sys.path.insert(0, str(HERE))
from predict import WordPredictor                  # noqa: E402
import spell                                       # noqa: E402

ABC = "abcdefghijklmnopqrstuvwxyz"
PAGE = spell.PAGE


def partitions(n_groups, lo, hi):
    for sizes in itertools.product(range(lo, hi + 1), repeat=n_groups):
        if sum(sizes) == len(ABC):
            out, i = [], 0
            for s in sizes:
                out.append(ABC[i:i + s]); i += s
            yield tuple(out)


class Model:
    def __init__(self, groups, words):
        """words: [(word, score)] best first."""
        gi = {c: str(i) for i, g in enumerate(groups) for c in g}
        self.groups = groups
        self.sig = {}
        exact, comp = {}, {}
        for w, _ in words:
            s = "".join(gi[c] for c in w if c != "'")
            self.sig[w] = s
            e = exact.setdefault(s, [])
            if len(e) < PAGE:
                e.append(w)
            for k in range(1, len(s)):
                c = comp.setdefault(s[:k], [])
                if len(c) < PAGE:
                    c.append(w)
        self.exact, self.comp = exact, comp
        self.rank = {}                                         # rank among words of the same full signature
        seen = {}
        for w, _ in words:
            s = self.sig[w]
            self.rank[w] = seen.get(s, 0); seen[s] = self.rank[w] + 1

    def top(self, prefix):
        e = self.exact.get(prefix, [])
        return e + self.comp.get(prefix, [])[:PAGE - len(e)]

    def cost(self, w):
        """(presses, taps typed) for a dictionary word."""
        s = self.sig[w]
        for k in range(1, len(s) + 1):
            if w in self.top(s[:k]):
                return k + 2, k
        return len(s) + 2 + self.rank[w] // PAGE, len(s)


def explicit_cost(w):
    pres = 0
    for c in w:
        if c.isalpha():
            pres += 2
        else:
            page = next((i for i, p in enumerate(spell.SYMBOL_PAGES) if c in p), 0)
            pres += 2 + page
    return pres + 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="3-4", help="letters per key, lo-hi (3-4 keeps a held key's letters on the other hand)")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args()
    lo, hi = map(int, a.sizes.split("-"))
    p = WordPredictor(None)
    words = sorted(((w, p.score(w)) for w in p.sorted if all(c in ABC or c == "'" for c in w)),
                   key=lambda x: (-x[1], x[0]))
    weight = {w: 10 ** sc for w, sc in words}
    total = sum(weight.values())
    sents = study_sentences()
    tree_depth = autofill_depths()

    rows = []
    cands = list(partitions(7, lo, hi))
    extra = {"phone (abc def ghi jkl mno pqrs tuvwxyz)": ("abc", "def", "ghi", "jkl", "mno", "pqrs", "tuvwxyz"),
             "even 4s from a": ("abcd", "efgh", "ijkl", "mnop", "qrst", "uvw", "xyz")}
    for name, g in [(None, g) for g in cands] + list(extra.items()):
        m = Model(g, words)
        pw = sum(weight[w] * m.cost(w)[0] for w, _ in words) / total
        taps = sum(weight[w] * m.cost(w)[1] for w, _ in words) / total
        t9 = sum(weight[w] for w, _ in words if m.rank[w] == 0) / total
        rows.append({"groups": g, "name": name, "presses": pw, "taps": taps, "t9_top": t9, "model": m})
    rows.sort(key=lambda r: r["presses"])
    print(f"{len(cands)} partitions with {lo}-{hi} letters per key, {len(words)} words, weighted by use\n")
    print(f"{'rank':>4}  {'groups':40} {'presses/word':>12} {'taps':>6} {'T9 top-1':>8}")
    for i, r in enumerate(rows):
        if i < a.top or r["name"]:
            print(f"{i + 1:>4}  {' '.join(r['groups']):40} {r['presses']:12.3f} {r['taps']:6.2f} {r['t9_top']:8.1%}"
                  + (f"  <- {r['name']}" if r["name"] else ""))
    best = rows[0]
    print(f"\nletters per word (weighted): {sum(weight[w] * len(w.replace(chr(39), '')) for w, _ in words) / total:.2f}")
    print(f"\nstudy sentences ({len(sents)}), best layout {' '.join(best['groups'])}:")
    sentence_report(best["model"], sents, tree_depth)
    for r in rows:
        if r["name"]:
            print(f"\n  same, {r['name']}:")
            sentence_report(r["model"], sents, tree_depth, short=True)


def findability_dir():
    """The findability study, which moved to mkadie/AAC-Findability-Vocabulary-Research on 2026-12-06: AAC_RESEARCH,
    else a checkout of it next to this repository. Only these offline analyses need it."""
    d = pathlib.Path(os.environ.get("AAC_RESEARCH", ROOT.parent / "AAC-Findability-Vocabulary-Research")) / "findability"
    if not d.is_dir():
        raise SystemExit(f"findability study not found at {d}: clone mkadie/AAC-Findability-Vocabulary-Research next "
                         "to chord_braille, or set AAC_RESEARCH")
    return d


def study_sentences():
    d = findability_dir()
    sys.path.insert(0, str(d))
    import make_v1
    return [[w.lower() for w in make_v1.words(s)] for _, s in make_v1.sentences()]


def autofill_depths():
    d = findability_dir()
    sys.path.insert(0, str(d))
    from tree import load
    root = load(d / "words_v1_autofill.tree")
    out = {}
    for n in root.walk():
        depth, x = 0, n
        while x.parent is not None:
            depth, x = depth + 1, x.parent
        out[n.text.casefold()] = depth
    return out


def sentence_report(m, sents, depth, short=False):
    import make_v1
    conn = {c.casefold() for c in make_v1.CONNECTORS}
    all_p, cont_p, tree_p, miss, nw, nc = 0, 0, 0, 0, 0, 0
    per = []
    for ws in sents:
        sp = 0
        for w in ws:
            c = m.cost(w)[0] if w in m.sig else explicit_cost(w)
            miss += w not in m.sig
            all_p += c; nw += 1; sp += c
            if w not in conn:
                cont_p += c; nc += 1
                tree_p += depth.get(w, 0)
        per.append(sp)
    per.sort()
    print(f"    every word spelled: {all_p / nw:.2f} presses/word, {all_p / len(sents):.1f}/sentence "
          f"(p50 {per[len(per) // 2]}, p90 {per[int(len(per) * .9)]}); {miss} of {nw} words not in the dictionary")
    if not short:
        print(f"    content words only (connectors autofilled): {cont_p / len(sents):.1f}/sentence spelled vs "
              f"{tree_p / len(sents):.1f}/sentence through the v1 autofill tree (one press per level)")


if __name__ == "__main__":
    main()
