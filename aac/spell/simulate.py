"""Spell it word order and vowel skipping, by simulation with the device's own code (spell.SpellDict).

    python -X utf8 aac/spell/simulate.py corpus     # presses per word over English, weighted by use
    python -X utf8 aac/spell/simulate.py adapt      # the study sentences typed twice: does the order learn?
    python -X utf8 aac/spell/simulate.py expert     # a practised user who leaves vowels out only when it helps

A simulated user who sees the live list (sighted model) enters keys and stops as soon as the word is among the
8 shown: presses so far + select + the word's key. Typists:
    full     taps every letter's key
    skip     taps the first letter and the consonants only ("hlp" for help); if the word never shows, the
             taps were wasted and it is typed in full after all
    optimal  for each letter chooses: tap its key (1 press), hold for exactly that letter (2 presses), or --
             for a vowel after the first letter -- leave it out (0); the cheapest way to get the word on
             screen (Dijkstra over those choices, the device's own ranking at every step). A bound: what a
             user who knows exactly when a vowel or a held letter helps can reach.
A word the dictionary lacks is spelled with held picks (2 presses a letter) and then joins the word list.

corpus  each of the 10 217 words weighted by its English frequency, no learning, one config per process.
adapt   the 327 findability study sentences typed twice in a row: learning off / use counts / counts + weights.
expert  "a user who has used it for a while": the study sentences are split in half by sentence (seeded); the
        user types one half 3 times (use counts + weights learn), then the other half is measured with
        learning frozen. Words of the measured half the user had used before rise; words never used do not.
        Reports the distribution of presses per word and presses by how often the user had used the word.
"""
import heapq, math, multiprocessing as mp, os, pathlib, random, statistics, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(ROOT / "aac" / "predict")]
import spell                                       # noqa: E402
from predict import WordPredictor                  # noqa: E402

KEY = {c: k for k, g in zip(spell.LETTER_KEYS, spell.GROUPS) for c in g}
PAGE = spell.PAGE


def explicit(letters):
    return 2 * len(letters) + 2


def cost(d, w, typing):
    """(presses, slots typed when it showed or None, ok) for one word."""
    letters = w.replace("'", "")
    if w not in d.info:
        return explicit(letters), None, False
    if typing == "optimal":
        return optimal(d, w)
    seq = letters if typing == "full" else spell.skeleton(letters)
    slots = [(KEY[c], None) for c in seq]
    for k in range(1, len(slots) + 1):
        if w in d.candidates(slots[:k], PAGE):
            return k + 2, slots[:k], True
    c = d.candidates(slots, 8 * PAGE)
    if w in c:
        return len(slots) + 2 + c.index(w) // PAGE, slots, True
    if typing == "skip":
        p, sl, _ = cost(d, w, "full")
        return len(slots) + p, sl, False
    return explicit(letters), None, False


def optimal(d, w, max_lookups=400):
    letters = w.replace("'", "")
    best, best_slots = cost(d, w, "full")[:2]
    memo = {}
    heap = [(0, 0, 0, 0, ())]                    # presses, tie-break, letter index, held picks, slots
    tick = 0
    seen = set()
    while heap:
        c, _, i, held, slots = heapq.heappop(heap)
        if c + 2 >= best:
            break
        if (i, slots) in seen:
            continue
        seen.add((i, slots))
        if slots and slots not in memo:
            if len(memo) >= max_lookups:
                break
            cand = d.candidates(list(slots), 2 * PAGE)
            memo[slots] = cand.index(w) if w in cand else None
            r = memo[slots]
            if r is not None:
                total = c + 2 + r // PAGE
                if total < best:
                    best, best_slots = total, list(slots)
                continue                          # adding letters can only cost more
        if i == len(letters):
            continue
        ch = letters[i]
        nxt = [(c + 1, i + 1, held, slots + ((KEY[ch], None),))]
        if held < 2:
            nxt.append((c + 2, i + 1, held + 1, slots + ((KEY[ch], ch),)))
        if i > 0 and ch in spell.VOWELS and d.skip_vowels:
            nxt.append((c, i + 1, held, slots))
        for cc, ii, hh, ss in nxt:
            tick += 1
            heapq.heappush(heap, (cc, tick, ii, hh, ss))
    return best, best_slots, True


def learn(d, p, w, slots):
    if w in d.info:
        if slots:
            d.chose(w, slots)
        p.learn(w)
    elif p.add_word(w):
        d.learned(w)


# ---- corpus -----------------------------------------------------------------------------------------
def run_corpus(cfg):
    name, typing, skip_match, weights = cfg
    p = WordPredictor(None)
    d = spell.SpellDict(p, skip_vowels=skip_match, weights=weights, adapt=False)
    tot = pres = fail = 0.0
    for w in list(d.info):
        z = p.base.get(w)
        if z is None:
            continue
        wt = 10 ** z
        c, _, ok = cost(d, w, typing)
        tot += wt; pres += wt * c; fail += wt * (not ok)
    return name, pres / tot, fail / tot


def corpus():
    W = dict(spell.WEIGHTS)
    cfgs = [("exact-first (as built this morning)", "full", False, dict(W, exact=100.0, extra=0.0))]
    for ex in (0.0, 0.5, 1.0):
        for xt in (0.0, -0.3):
            cfgs.append((f"full typing, scored, exact {ex:+.1f} extra {xt:+.1f}", "full", False, dict(W, exact=ex, extra=xt)))
    for sk in (-1.5, -0.5, 0.0):
        cfgs.append((f"full typing, vowels optional, skip {sk:+.1f}", "full", True, dict(W, skip=sk)))
        cfgs.append((f"consonants typing, vowels optional, skip {sk:+.1f}", "skip", True, dict(W, skip=sk)))
    with mp.Pool(min(len(cfgs), mp.cpu_count())) as pool:
        rows = pool.map(run_corpus, cfgs)
    print(f"{'config':58} {'presses/word':>12} {'fallback':>9}")
    for name, pw, fail in rows:
        print(f"{name:58} {pw:12.3f} {fail:9.1%}")


# ---- adapt ------------------------------------------------------------------------------------------
def findability_dir():
    """The findability study, which moved to mkadie/AAC-Findability-Vocabulary-Research on 2026-12-06: AAC_RESEARCH,
    else a checkout of it next to this repository. Only these offline analyses need it."""
    d = pathlib.Path(os.environ.get("AAC_RESEARCH", ROOT.parent / "AAC-Findability-Vocabulary-Research")) / "findability"
    if not d.is_dir():
        raise SystemExit(f"findability study not found at {d}: clone mkadie/AAC-Findability-Vocabulary-Research next "
                         "to chord_braille, or set AAC_RESEARCH")
    return d


def study():
    sys.path.insert(0, str(findability_dir()))
    import make_v1
    return [[w.lower() for w in make_v1.words(s)] for _, s in make_v1.sentences()]


def run_adapt(cfg):
    name, typing, skip_match, do_learn, adapt = cfg
    stream = [w for s in study() for w in s]
    with tempfile.TemporaryDirectory() as td:
        p = WordPredictor(td if do_learn else None)
        d = spell.SpellDict(p, skip_vowels=skip_match, adapt=adapt)
        passes = []
        for _ in range(2):
            total = 0
            for w in stream:
                c, slots, _ = cost(d, w, typing)
                total += c
                if do_learn:
                    learn(d, p, w, slots)
            passes.append(total / len(stream))
        return name, passes, dict(d.w)


def adapt():
    cfgs = []
    for typing, sm in (("full", False), ("full", True), ("skip", True)):
        for name, lrn, ad in (("no learning", False, False), ("use counts", True, False),
                              ("use counts + adapting weights", True, True)):
            cfgs.append((f"{typing:4} typing, {'vowels optional' if sm else 'all letters  '}, {name}", typing, sm, lrn, ad))
    with mp.Pool(len(cfgs)) as pool:
        rows = pool.map(run_adapt, cfgs)
    print(f"{sum(len(s) for s in study())} words (327 study sentences), typed twice in a row\n")
    print(f"{'config':66} {'pass 1':>7} {'pass 2':>7}   weights after")
    for name, (a, b), w in rows:
        print(f"{name:66} {a:7.2f} {b:7.2f}   " + " ".join(f"{k} {v:+.2f}" for k, v in w.items()))


# ---- expert -----------------------------------------------------------------------------------------
def split():
    sents = study()
    rnd = random.Random(20261203)
    idx = list(range(len(sents))); rnd.shuffle(idx)
    half = len(idx) // 2
    return [sents[i] for i in idx[:half]], [sents[i] for i in idx[half:]]


def warmed(skip_match, td):
    warm, _ = split()
    p = WordPredictor(td)
    d = spell.SpellDict(p, skip_vowels=skip_match, adapt=True)
    for _ in range(3):
        for s in warm:
            for w in s:
                _, slots, _ = cost(d, w, "optimal" if skip_match else "full")
                learn(d, p, w, slots)
    return p, d


def run_expert(cfg):
    name, typing, skip_match, chunk, n_chunks = cfg
    with tempfile.TemporaryDirectory() as td:
        p, d = warmed(skip_match, td)
        d.adapt = False
        _, test = split()
        words = [w for s in test for w in s]
        out = []
        for w in words[chunk::n_chunks]:
            uses = p.uses.get(w, (0, 0))[0]
            c, slots, ok = cost(d, w, typing)
            held = sum(1 for _, ch in slots if ch is not None) if slots else 0
            out.append((w, uses, c, held))
        return name, out, dict(d.w)


def expert():
    n = max(2, mp.cpu_count() // 6)
    cfgs = []
    for name, typing, sm in (("all letters typed, matching as built", "full", False),
                             ("all letters typed, vowels optional on", "full", True),
                             ("consonants only, vowels optional on", "skip", True),
                             ("OPTIMAL: vowels / held letters only when they help", "optimal", True),
                             ("optimal without vowel skipping (taps + held letters)", "optimal", False)):
        cfgs += [(name, typing, sm, c, n) for c in range(n)]
    with mp.Pool(min(len(cfgs), mp.cpu_count())) as pool:
        rows = pool.map(run_expert, cfgs)
    res, wts = {}, {}
    for name, out, w in rows:
        res.setdefault(name, []).extend(out); wts[name] = w
    first = next(iter(res.values()))
    print(f"measured: {len(first)} words ({len(split()[1])} sentences the user had not typed before); "
          f"warm-up: the other {len(split()[0])} sentences, typed 3 times\n")
    bands = ((0, 0, "never used"), (1, 2, "used 1-2x"), (3, 5, "used 3-5x"), (6, 10**9, "used 6x+"))
    print(f"{'typist':56} {'mean':>5} {'p50':>4} {'p90':>4}  " + "  ".join(f"{b[2]:>11}" for b in bands))
    for name, out in res.items():
        cs = sorted(c for _, _, c, _ in out)
        line = f"{name:56} {statistics.mean(cs):5.2f} {cs[len(cs) // 2]:4} {cs[int(len(cs) * .9)]:4}  "
        for lo, hi, _ in bands:
            sub = [c for _, u, c, _ in out if lo <= u <= hi]
            line += f"  {statistics.mean(sub):6.2f} n{len(sub):<4}" if sub else f"  {'-':>11}"
        print(line)
    print("\nshare of words by presses (the distribution):")
    hi = 12
    print(f"{'typist':56} " + " ".join(f"{k:>4}" for k in range(3, hi)) + f" {str(hi) + '+':>4}")
    for name, out in res.items():
        cs = [c for _, _, c, _ in out]
        print(f"{name:56} " + " ".join(f"{sum(c == k for c in cs) / len(cs):4.0%}" for k in range(3, hi))
              + f" {sum(c >= hi for c in cs) / len(cs):4.0%}")
    opt = res["OPTIMAL: vowels / held letters only when they help"]
    print(f"\noptimal typist: held letters used in {sum(h > 0 for *_, h in opt) / len(opt):.0%} of words; "
          f"weights after warm-up: " + " ".join(f"{k} {v:+.2f}" for k, v in wts[
              "OPTIMAL: vowels / held letters only when they help"].items()))


# ---- tree -------------------------------------------------------------------------------------------
def tree_words(config="hs10k"):
    """Single words the device's trees reach (the config's base tree and its list trees)."""
    import json
    cfg = json.loads((ROOT / "aac" / "app" / "configs" / f"{config}.json").read_text())
    names = [cfg["base"]["tree"]] + [v["tree"] for v in cfg.get("lists", {}).values() if "tree" in v]
    out = set()
    for n in names:
        data = json.loads((ROOT / "aac" / "library" / "out" / f"{n}.json").read_text(encoding="utf-8"))
        for node in data["nodes"]:
            t = (node.get("text") or node.get("label") or "").strip().lower()
            if t and " " not in t and t.replace("'", "").isalpha():
                out.add(t)
    return out


def run_tree(cfg):
    name, mode, tw, exact = cfg
    p = WordPredictor(None)
    d = spell.SpellDict(p, weights={"exact": exact})
    tree = tree_words()
    d.set_tree_words(tree, mode, tw)
    res = {}
    for group in ("out", "in"):
        tot = pres = 0.0
        for w in list(d.info):
            z = p.base.get(w)
            if z is None or (w in tree) != (group == "in"):
                continue
            c, _, _ = cost(d, w, "full")
            tot += 10 ** z; pres += 10 ** z * c
        res[group] = pres / tot
    return name, res


def tree():
    tw = tree_words()
    cfgs = []
    for exact in (0.5, 2.0):
        cfgs.append((f"keep           exact {exact}", "keep", None, exact))
        for w in (-1.0, -2.0, -4.0):
            cfgs.append((f"lower {w:+.0f}       exact {exact}", "lower", w, exact))
        cfgs.append((f"hide           exact {exact}", "hide", None, exact))
    with mp.Pool(min(len(cfgs), mp.cpu_count())) as pool:
        rows = pool.map(run_tree, cfgs)
    p = WordPredictor(None)
    n_in = sum(1 for w in p.sorted if w in tw)
    print(f"{len(tw)} single words in the hs10k trees, {n_in} of them in the dictionary; "
          f"{len(p.sorted) - n_in} dictionary words are NOT in a tree")
    print()
    print(f"{'tree words':28} {'out-of-tree words':>18} {'tree words spelled anyway':>26}")
    for name, r in rows:
        print(f"{name:28} {r['out']:18.3f} {r['in']:26.3f}")


if __name__ == "__main__":
    {"corpus": corpus, "adapt": adapt, "expert": expert, "tree": tree}[sys.argv[1]]()
