"""Spell it (aac/spell, docs/SPELL.md): phone-style spelling on the finger keys. No hardware.

Keys in these tests: 1 abcd  2 efgh  3 ijkl  7 mno  |  4 pqrs  5 tuv  6 wxyz  8 numbers + punctuation.
"""
import pathlib, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
for sub in ("spell", "predict"):
    sys.path.insert(0, str(ROOT / "aac" / sub))
import spell                                       # noqa: E402
from spell import Speller, SpellDict, pick_keys   # noqa: E402
from predict import WordPredictor, LEARN_AFTER     # noqa: E402

KEY_OF = {c: k for k, g in zip(spell.LETTER_KEYS, spell.GROUPS) for c in g}


def make(tmp_path, skip_vowels=False, adapt=False, **kw):
    return Speller(SpellDict(WordPredictor(tmp_path), skip_vowels=skip_vowels, adapt=adapt), **kw)


class Clock:
    def __init__(self):
        self.t = 0

    def __call__(self, dt=0):
        self.t += dt
        return self.t


def tap(sp, k, clk, hold=60, gap=80):
    ev = sp.key(k, True, clk(gap))
    return ev + sp.key(k, False, clk(hold))


def taps(sp, word, clk):
    ev = []
    for c in word:
        ev += tap(sp, KEY_OF[c], clk)
    return ev


def thumb(sp, k, clk):
    return sp.key(k, True, clk(80)) + sp.key(k, False, clk(60))


def hold_pick(sp, held, ch, clk, wait=400):
    """Hold `held`, wait (the list shows), press the key that carries ch, release both."""
    ev = sp.key(held, True, clk(80)) + sp.tick(clk(wait))
    opts = {c: k for k, c in sp.options(sp.hold)}
    k = opts[ch]
    ev += sp.key(k, True, clk(50)) + sp.key(k, False, clk(50)) + sp.key(held, False, clk(50))
    return ev


def words(ev):
    return [e[1] for e in ev if e[0] == "word"]


def test_groups_cover_the_alphabet_once_in_order_and_fit_the_other_hand():
    assert "".join(spell.GROUPS) == "abcdefghijklmnopqrstuvwxyz"
    assert len(spell.GROUPS) == len(spell.LETTER_KEYS) == 7
    assert all(len(g) <= 4 for g in spell.GROUPS)            # a held key's letters fit the other hand's 4 keys
    for k in spell.LETTER_KEYS:
        other = spell.RIGHT if k in spell.LEFT else spell.LEFT
        assert pick_keys(k)[:4] == other and k not in pick_keys(k) and len(pick_keys(k)) == 7


def test_taps_then_select_then_key_enters_the_word(tmp_path):
    sp, clk = make(tmp_path), Clock()
    ev = taps(sp, "the", clk)
    assert sp.cands[0] == "the" and ev[-1] == ("prompt", "the")      # the top word is spoken after each tap
    thumb(sp, "SR", clk)
    assert sp.mode == "choose"
    assert words(sp.key(spell.WORD_KEYS[0], True, clk(80))) == ["the"]
    sp.key(spell.WORD_KEYS[0], False, clk(60))
    assert sp.mode == "letters" and sp.slots == []


def test_one_list_ordered_by_score_whole_words_and_completions_together(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "hel", clk)
    assert sp.cands[0] == "help"                                    # not the rare 3-letter "gel" (exact-first did that)
    d = sp.d
    scores = [d.score(w, d.last[w]) for w in sp.cands]
    assert scores == sorted(scores, reverse=True)
    assert any(len(d.sig(w)) > 3 for w in sp.cands)                 # completions compete in the same list
    lab = sp.labels()
    assert lab[spell.WORD_KEYS[0]][1] == sp.cands[0] and lab[1][0] == "abcd"


def test_vowels_can_be_skipped(tmp_path):
    sp, clk = make(tmp_path, skip_vowels=True), Clock()
    for typed, word in (("ppl", "people"), ("abt", "about"), ("gd", "good")):
        sp.slots = []
        taps(sp, typed, clk)
        assert word in sp.cands, (typed, sp.cands)                   # among the 8 shown
    off = Speller(SpellDict(WordPredictor(tmp_path), skip_vowels=False))
    taps(off, "ppl", clk)
    assert "people" not in off.cands


def test_skeleton_keeps_the_first_letter_even_a_vowel():
    assert spell.skeleton("about") == "abt" and spell.skeleton("help") == "hlp" and spell.skeleton("a") == "a"


def test_a_tap_counts_on_release_without_waiting(tmp_path):
    sp, clk = make(tmp_path), Clock()
    sp.key(5, True, clk(0))
    assert sp.slots == []                                           # nothing on press: it may become a hold
    ev = sp.key(5, False, clk(300))                                 # slow tap, still under HOLD_MS
    assert sp.slots == [(5, None)] and ev and ev[0][0] == "prompt"


def test_fast_typing_rollover_is_two_taps_not_a_pick(tmp_path):
    sp, clk = make(tmp_path), Clock()
    sp.key(5, True, clk(0))
    sp.key(2, True, clk(50))                                        # second key inside OVERLAP_MS
    sp.key(5, False, clk(30))
    sp.key(2, False, clk(30))
    assert sp.slots == [(5, None), (2, None)]


def test_hold_shows_the_letters_on_the_other_hand_and_a_second_key_picks_one(tmp_path):
    sp, clk = make(tmp_path), Clock()
    sp.key(1, True, clk(0))
    ev = sp.tick(clk(spell.HOLD_MS))
    assert ev == [("prompt", "a, b, c, d")]
    assert sp.labels()[4][0] == "a" and sp.labels()[5][0] == "b" and sp.labels()[1][0] == "held"
    sp.key(5, True, clk(50)); sp.key(5, False, clk(50)); sp.key(1, False, clk(50))
    assert sp.slots == [(1, "b")]


def test_a_pick_needs_no_wait_once_past_the_overlap_window(tmp_path):
    sp, clk = make(tmp_path), Clock()
    sp.key(6, True, clk(0))
    sp.key(spell.LEFT[3], True, clk(spell.OVERLAP_MS + 30))         # wxyz held: 4th letter on the left pinky
    assert sp.slots == [(6, "z")]


def test_a_long_press_without_a_pick_is_still_a_tap(tmp_path):
    """T-Rex 2026-12-10 bench log: presses of 0.5-0.7 s were dropped as "nothing chosen"."""
    sp, clk = make(tmp_path), Clock()
    sp.key(3, True, clk(0)); sp.tick(clk(400))
    ev = sp.key(3, False, clk(700))
    assert sp.slots == [(3, None)] and ev and ev[0][0] == "prompt"


def test_a_spelled_out_word_is_offered_as_written_and_joins_the_word_list(tmp_path):
    sp, clk = make(tmp_path), Clock()
    for c in "zyx":
        hold_pick(sp, KEY_OF[c], c, clk)
    assert sp.cands[0] == "zyx"
    thumb(sp, "SR", clk)
    ev = sp.key(spell.WORD_KEYS[0], True, clk(80)); sp.key(spell.WORD_KEYS[0], False, clk(60))
    assert words(ev) == ["zyx"] and ("new", "zyx") in ev
    taps(sp, "zyx", clk)                                            # at once, no LEARN_AFTER wait
    assert "zyx" in sp.cands
    again = WordPredictor(tmp_path)                                 # and it survives a restart
    assert "zyx" in again.candidates("zy", 3) and LEARN_AFTER > 1


def test_held_letters_constrain_the_dictionary_words(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "g", clk)
    hold_pick(sp, KEY_OF["o"], "o", clk)
    assert sp.cands and all(w.replace("'", "")[1] == "o" for w in sp.cands if w != "go")


def test_apostrophes_are_free_dont_finds_don_t(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "dont", clk)
    assert "don't" in sp.cands


def test_i_is_written_with_its_capital(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "i", clk)
    thumb(sp, "SR", clk)
    k = spell.WORD_KEYS[sp.cands.index("i")]
    assert words(sp.key(k, True, clk(80))) == ["I"]


def test_punctuation_with_nothing_typed_is_entered_at_once(tmp_path):
    sp, clk = make(tmp_path), Clock()
    ev = hold_pick(sp, spell.SYMBOL_KEY, ".", clk)
    assert ("word", ".", "suffix") in ev and sp.slots == []


def test_thumbs_page_the_symbol_key_and_their_release_is_not_a_gesture(tmp_path):
    sp, clk = make(tmp_path), Clock()
    sp.key(8, True, clk(0))
    ev = sp.key("SR", True, clk(100))
    assert ev == [("prompt", ", ".join(spell.SYMBOL_PAGES[1]))]
    assert sp.key("SR", False, clk(50)) == [] and sp.mode == "letters"
    sp.key(pick_keys(8)[2], True, clk(50))                          # page 2 = digits: third key = "2"
    sp.key(pick_keys(8)[2], False, clk(50)); sp.key(8, False, clk(50))
    assert sp.slots == [(8, "2")]
    thumb(sp, "SR", clk)
    assert sp.cands == ["2"]                                        # digits: only the literal


def test_a_tap_on_the_symbol_key_says_to_hold_it(tmp_path):
    sp, clk = make(tmp_path), Clock()
    assert tap(sp, 8, clk) == [("note", "hold for numbers and punctuation")] and sp.slots == []


def test_back_deletes_a_tap_then_finishes(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "th", clk)
    thumb(sp, "SL", clk)
    assert sp.slots == [(KEY_OF["t"], None)]
    thumb(sp, "SL", clk)
    assert thumb(sp, "SL", clk) == [("exit",)]


def test_back_from_the_word_list_keeps_the_taps(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "the", clk)
    thumb(sp, "SR", clk); thumb(sp, "SL", clk)
    assert sp.mode == "letters" and len(sp.slots) == 3


def test_select_again_shows_the_next_eight(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "a", clk)
    thumb(sp, "SR", clk)
    first = list(sp.cands)
    thumb(sp, "SR", clk)
    assert sp.page == 1 and sp.cands and not set(sp.cands) & set(first)


def test_both_thumbs_cancel_and_report_how_many_words_to_take_back(tmp_path):
    sp, clk = make(tmp_path), Clock()
    for w in ("the", "the"):
        taps(sp, w, clk); thumb(sp, "SR", clk)
        sp.key(1, True, clk(80)); sp.key(1, False, clk(60))
    taps(sp, "go", clk)
    sp.key("SL", True, clk(80)); sp.key("SR", True, clk(20))
    assert sp.key("SL", False, clk(60)) == []
    assert sp.key("SR", False, clk(10)) == [("cancel", 2)] and sp.slots == []


def test_select_and_back_thumbs_are_configurable(tmp_path):
    sp, clk = make(tmp_path, select="SL", back="SR"), Clock()
    taps(sp, "the", clk)
    thumb(sp, "SL", clk)
    assert sp.mode == "choose"


def test_using_a_word_raises_it(tmp_path):
    sp, clk = make(tmp_path), Clock()
    taps(sp, "good", clk)
    low = sp.cands[-1]
    for _ in range(12):
        thumb(sp, "SR", clk)
        k = spell.WORD_KEYS[sp.cands.index(low)]
        sp.key(k, True, clk(80)); sp.key(k, False, clk(60))
        taps(sp, "good", clk)
    assert sp.cands.index(low) == 0, (low, sp.cands)


def test_a_word_that_showed_late_moves_the_weights_toward_it_and_they_are_kept(tmp_path):
    """Learning (spell.SpellDict.chose): each earlier tap at which the chosen word was NOT among the 8 shown
    moves the weights toward its features and away from the 8th word's. Inside LIMITS, kept per user."""
    d = make(tmp_path, adapt=True).d

    def missed_at(word, slots, first):
        """Taps before `first` at which the word fit the keys (in the pool) but was not among the 8 shown."""
        out = []
        for j in range(1, first):
            d.candidates(slots[:j])
            if word in d.last:
                out.append(j)
        return out

    for word in ("question", "different", "something", "another", "because", "important"):
        slots = [(KEY_OF[c], None) for c in word]
        first = next(j for j in range(1, len(slots) + 1) if word in d.candidates(slots[:j]))
        miss = missed_at(word, slots, first)
        if len(miss) == 1:
            break
    assert len(miss) == 1, "no test word with exactly one missed tap"
    top = d.candidates(slots[:miss[0]])
    f, g = d.last[word], d.last[top[-1]]
    w0 = dict(d.w)
    d.chose(word, slots[:first])
    for k in spell.WEIGHTS:                                         # one update, so its direction is known
        if f[k] != g[k]:
            assert (d.w[k] - w0[k]) * (f[k] - g[k]) > 0, k
    assert all(spell.LIMITS[k][0] <= v <= spell.LIMITS[k][1] for k, v in d.w.items())
    assert SpellDict(WordPredictor(tmp_path)).w == d.w


def test_choosing_the_top_word_changes_no_weight(tmp_path):
    sp, clk = make(tmp_path, adapt=True), Clock()
    w0 = dict(sp.d.w)
    taps(sp, "the", clk); thumb(sp, "SR", clk)
    sp.key(spell.WORD_KEYS[0], True, clk(80))
    assert sp.d.w == w0


def test_word_list_latency(tmp_path):
    """Latency is accessibility (CONVENTIONS.md): the live list is rebuilt on every tap. Worst case is one tap
    (a seventh of the dictionary starts that way). Budget on a desktop: p95 under 15 ms."""
    d = SpellDict(WordPredictor(tmp_path))
    seqs = [[(k, None)] for k in spell.LETTER_KEYS] + [[(a, None), (b, None)] for a in spell.LETTER_KEYS
                                                       for b in spell.LETTER_KEYS]
    ms = []
    for _ in range(3):
        for s in seqs:
            t0 = time.perf_counter(); d.candidates(s); ms.append((time.perf_counter() - t0) * 1000)
    ms.sort()
    assert ms[int(len(ms) * .95)] < 15, ms[-5:]


def test_tft_layout_stays_on_the_panel_and_keeps_each_key_on_its_side(tmp_path):
    import tft_layout as L
    sp, clk = make(tmp_path), Clock()
    views = [sp.view()]
    taps(sp, "helping", clk); views.append(sp.view())
    sp.key(KEY_OF["p"], True, clk(80)); sp.tick(clk(400)); views.append(sp.view())
    sp.key(KEY_OF["p"], False, clk(10)); thumb(sp, "SR", clk); views.append(sp.view())
    for w, h in ((128, 160), (240, 320)):
        for grip in ("handheld", "desk"):
            for v in views:
                items = L.layout(v, w, h, grip)
                for x, y, s, colour, text in items:
                    assert 0 <= x and x + len(text) * 6 * s <= w and 0 <= y and y + 7 * s <= h, (w, grip, text)
                    assert colour in L.COLOURS
                    if text in ("abcd", "pqrs"):                    # a key's letters: on its hand's side
                        left = x + len(text) * 6 * s <= w // 2
                        assert left == (text == "abcd"), (w, grip, text, x)


def test_words_the_trees_reach_can_be_kept_lowered_or_hidden(tmp_path):
    """Spell it is mostly for words the trees cannot reach (T-Rex 2026-12-03): a config option."""
    d = SpellDict(WordPredictor(tmp_path))
    go = [(KEY_OF["g"], None), (KEY_OF["o"], None)]
    keep = d.candidates(go)
    top = keep[0]
    d.set_tree_words({top}, "lower")
    assert d.candidates(go, 64).index(top) > 0                      # lowered, still offered
    d.set_tree_words({top}, "hide")
    assert top not in d.candidates(go, 64)
    d.set_tree_words({top}, "keep")
    assert d.candidates(go) == keep
    d.set_tree_words({"go"}, "hide")
    assert "go" not in d.candidates(go, 64)
    assert d.candidates([(KEY_OF["g"], "g"), (KEY_OF["o"], "o")])[0] == "go"
