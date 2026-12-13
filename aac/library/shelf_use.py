"""How much each top-level shelf of a tree is used by the 327 findability study sentences (AAC-Findability-
Vocabulary-Research, found through AAC_RESEARCH), and by
English frequency (en_words.tsv) over the tree's words. Words not in the tree are what Spell it is for.

    python -X utf8 aac/library/shelf_use.py [tree]     # default hs-words
"""
import json, os, sys, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parent.parent.parent

def findability_dir():
    """The findability study, which moved to mkadie/AAC-Findability-Vocabulary-Research on 2026-12-06: AAC_RESEARCH,
    else a checkout of it next to this repository. Only these offline analyses need it."""
    d = pathlib.Path(os.environ.get("AAC_RESEARCH", ROOT.parent / "AAC-Findability-Vocabulary-Research")) / "findability"
    if not d.is_dir():
        raise SystemExit(f"findability study not found at {d}: clone mkadie/AAC-Findability-Vocabulary-Research next "
                         "to chord_braille, or set AAC_RESEARCH")
    return d


sys.path.insert(0, str(findability_dir())); import make_v1
Z = {}
for ln in open(ROOT/'aac/predict/en_words.tsv', encoding='utf-8'):
    a = ln.split()
    try: Z[a[0].lower()] = float(a[1])
    except Exception: pass
word_frequency = lambda w, l: 10 ** (Z.get(w, 0) - 9) if w in Z else 0
TREE = sys.argv[1] if len(sys.argv) > 1 else "hs-words"
d = json.load(open(ROOT/"aac/library/out"/f"{TREE}.json", encoding="utf-8"))
top = {n["path"]: n["label"] for n in d["nodes"] if n["depth"] == 1}
sub = {n["path"]: n["label"] for n in d["nodes"] if n["depth"] == 2}
where = {}
for n in d["nodes"]:
    t = (n.get("text") or "").strip().lower()
    if t: where.setdefault(t, n["path"])
sents = make_v1.sentences()
tok = collections.Counter(); subc = collections.Counter(); total = 0
kind_tok = {"conference": collections.Counter(), "everyday": collections.Counter()}
for kind, s in sents:
    for w in make_v1.words(s):
        w = w.lower(); total += 1
        p = where.get(w); k = top[p.split("-")[0]] if p else "(not in tree)"
        tok[k] += 1; kind_tok[kind][k] += 1
        if p and "-" in p: subc[sub["-".join(p.split("-")[:2])] + " / " + k] += 1
fm = collections.Counter()
for w, p in where.items():
    fm[top[p.split("-")[0]]] += word_frequency(w, "en")
fs = sum(fm.values())
print(f"{total} tokens, {len(sents)} sentences")
print(f"{'shelf':20} {'study%':>7} {'conf%':>6} {'every%':>7} {'Eng-freq% (tree words)':>8}")
ct = sum(kind_tok['conference'].values()); et = sum(kind_tok['everyday'].values())
for k, v in tok.most_common():
    print(f"{k:20} {100*v/total:7.1f} {100*kind_tok['conference'][k]/ct:6.1f} {100*kind_tok['everyday'][k]/et:7.1f} {100*fm.get(k,0)/fs:8.1f}")
print("\ntop sub-categories by study use:")
for k, v in subc.most_common(25): print(f"  {100*v/total:5.1f}  {k}")
