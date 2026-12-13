"""Spell it and the edit mode inside the device host (aac/app/device.py, docs/SPELL.md). No hardware."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aac" / "app"))
from device import Device, NEW_WORDS, ADDITIONS, PLACE_ORDER   # noqa: E402
import spell                                                    # noqa: E402

CFG = json.loads((ROOT / "aac" / "app" / "configs" / "hs10k.json").read_text())
KEY_OF = {c: k for k, g in zip(spell.LETTER_KEYS, spell.GROUPS) for c in g}


class Rec:
    def __init__(self):
        self.said = []

    def say(self, t):
        self.said.append(t)

    def stop(self):
        pass


class Run:
    def __init__(self, tmp_path):
        self.d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False)
        self.t = 1000

    def k(self, key, pressed, dt=80):
        self.t += dt
        self.d.key(key, pressed, self.t)
        self.d.tick(self.t)

    def tap(self, key):
        self.k(key, True); self.k(key, False, 60)

    def spell_open(self):
        self.k("SL", True); self.k(3, True); self.k(3, False); self.k("SL", False)

    def letters(self, word):
        for c in word:
            self.tap(KEY_OF[c])

    def held(self, ch):
        h = KEY_OF[ch]
        self.k(h, True)
        self.t += 400; self.d.tick(self.t)                         # held past HOLD_MS: its letters show
        k = dict((c, kk) for kk, c in self.d.speller.options(self.d.speller.hold))[ch]
        self.k(k, True, 50); self.k(k, False, 50); self.k(h, False, 50)

    def choose(self, word):
        self.tap("SR")
        sp = self.d.speller
        for _ in range(6):                                         # tree words are lowered: maybe a later page
            if word in sp.cands:
                break
            self.tap("SR")
        self.tap(spell.WORD_KEYS[sp.cands.index(word)])


def test_left_thumb_3_opens_spell_it_and_a_chosen_word_lands_in_compose(tmp_path):
    r = Run(tmp_path)
    r.spell_open()
    assert r.d.mode == "spell"
    r.letters("the"); r.choose("the")
    r.letters("good"); r.choose("good")
    assert r.d.compose.text() == "the good"
    r.tap("SL")                                                    # nothing typed: done
    assert r.d.mode == "library" and r.d.compose.text() == "the good"


def test_spell_it_is_in_the_encoder_menu_and_can_be_a_tree_node(tmp_path):
    r = Run(tmp_path)
    labels = [i["label"] for i in r.d._top_items()]
    assert "Spell it" in labels and any(l.startswith("Place new words") for l in labels)
    r.d._commit({"kind": "spell", "label": "Spell it"})
    assert r.d.mode == "spell"


def test_cancel_takes_this_sessions_words_back_out(tmp_path):
    r = Run(tmp_path)
    r.d.compose.add("hello")
    r.spell_open()
    r.letters("the"); r.choose("the")
    r.k("SL", True); r.k("SR", True, 20); r.k("SL", False); r.k("SR", False, 10)
    assert r.d.mode == "library" and r.d.compose.text() == "hello"


def test_punctuation_joins_the_word_before_it(tmp_path):
    r = Run(tmp_path)
    r.spell_open()
    r.letters("go"); r.choose("go")
    r.k(8, True); r.t += 400; r.d.tick(r.t)
    r.k(spell.pick_keys(8)[0], True, 50); r.k(spell.pick_keys(8)[0], False, 50); r.k(8, False, 50)
    assert r.d.compose.text() == "go."


def test_tft_text_fits_todays_two_fields(tmp_path):
    r = Run(tmp_path)
    r.spell_open()
    for step in (lambda: None, lambda: r.letters("hel"), lambda: r.tap("SR")):
        step()
        mode, status = r.d.tft_idle()
        assert len(mode) <= 10 and len(status) <= 21, (mode, status)


def test_spelled_word_is_kept_then_placed_in_a_category_and_survives_a_restart(tmp_path):
    r = Run(tmp_path)
    r.spell_open()
    for c in "zyx":
        r.held(c)
    r.choose("zyx")
    assert r.d.compose.text() == "zyx" and r.d.new_words() == ["zyx"]
    r.tap("SL")
    tree = r.d._tree(r.d.base["tree"])
    target = next(p for p in sorted(tree.nodes) if len(p) == 2 and len(tree.children.get(p, {})) < 8)
    placed = target + (next(k for k in PLACE_ORDER if k not in tree.children.get(target, {})),)
    r.d.open_edit()
    assert r.d.mode == "edit"
    for k in target:                                               # hold to the category, release
        r.k(k, True)
    for k in target:
        r.k(k, False, 10)
    assert tree.node(placed)["label"] == "zyx"
    assert r.d.mode == "library" and r.d.new_words() == []
    saved = json.loads((tmp_path / ADDITIONS).read_text(encoding="utf-8"))
    assert saved[r.d.base["tree"]] == [{"path": "-".join(map(str, placed)), "text": "zyx"}]
    again = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False)  # a restart: the tree has it, at the same keys
    assert again._tree(again.base["tree"]).node(placed)["label"] == "zyx"


def test_edit_mode_skip_drop_and_done(tmp_path):
    r = Run(tmp_path)
    for w in ("alpha", "beta", "gamma"):
        r.d.user.add(NEW_WORDS, w)
    r.d.open_edit()
    assert r.d.edit["words"][0] == "alpha"
    r.tap("SR")                                                    # skip: to the back of the queue
    assert r.d.edit["words"] == ["beta", "gamma", "alpha"] and r.d.new_words() == ["alpha", "beta", "gamma"]
    r.k("SL", True); r.k("SR", True, 20); r.k("SL", False); r.k("SR", False, 10)   # both: drop "beta"
    assert "beta" not in r.d.new_words() and r.d.edit["words"][0] == "gamma"
    r.tap("SL")
    assert r.d.mode == "library" and r.d.new_words() == ["alpha", "gamma"]


def test_edit_mode_with_no_new_words_says_so(tmp_path):
    r = Run(tmp_path)
    r.d.open_edit()
    assert r.d.mode == "library" and r.d.speech.said[-1] == "No new words"


def test_spell_it_keeps_tree_words_and_a_placed_word_joins_them(tmp_path):
    """Default "keep" since 2026-12-10: "ho" did not find "how" with tree words lowered (bench log)."""
    r = Run(tmp_path)
    r.spell_open()
    d = r.d._spelldict
    assert d.tree_mode == "keep" and d.w["tree"] == 0 and "people" in d.tree
    r.d.user.add(NEW_WORDS, "zyx")
    r.tap("SL")
    tree = r.d._tree(r.d.base["tree"])
    target = next(p for p in sorted(tree.nodes) if len(p) == 2 and len(tree.children.get(p, {})) < 8)
    r.d.open_edit()
    for k in target:
        r.k(k, True)
    for k in target:
        r.k(k, False, 10)
    assert "zyx" in d.tree


def test_a_new_word_cannot_be_placed_under_spell_it(tmp_path):
    r = Run(tmp_path)
    r.d.user.add(NEW_WORDS, "zyx")
    r.d.open_edit()
    r.k(8, True); r.k(8, False, 10)                                # the Spell it node, key 8
    tree = r.d._tree(r.d.base["tree"])
    assert not tree.children.get((8,)) and r.d.new_words() == ["zyx"] and "Spell it" in r.d.status
