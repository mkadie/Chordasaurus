"""Chords and Cyberdeck groups (handoff 2026-11-30, Task 2): the menu shows them, placeholders never switch, the
Chords ordered app walks both v0 trees one finger press per level, execute speaks, generate builds a sentence, and
the latency rule holds. No hardware."""
import pathlib, sys
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
sys.path.insert(0, str(pathlib.Path(__file__).parent))
pytest.importorskip("louis")
from test_apps import make, Clock, chord, menu_to, CFG     # noqa: E402  (fixtures of the apps tests)
from ordered_tree import load, announce                    # noqa: E402

LIB = pathlib.Path(__file__).parent.parent / "aac" / "library"


def labels(d):
    return [i["label"] for i in d.menu["items"]]


def press(d, k, clk):
    d.key(k, True, clk()); d.key(k, False, clk())


# ---- the menu -------------------------------------------------------------------------------------------

def test_the_apps_menu_shows_perkins_chords_and_cyberdeck_and_every_new_item_speaks(tmp_path):
    d, st = make(tmp_path)
    d.hooks["display"] = lambda name: None
    menu_to(d, ["Apps"])
    groups = [l.split(",")[0] for l in labels(d)]
    assert groups == ["Talk", "Phrases", "ASL test", "Test Hardware App", "Perkins", "Chords", "Cyberdeck", "Back"]
    # merge 2026-12-04: the Chords ASL placeholder is gone, the built ASL test (spell-it) is that app
    for group, items in (("Chords", ["Chords classic", "Chords ordered", "Back"]),
                         ("Cyberdeck", ["Notes", "Exchange", "Back"])):
        d.menu = None; menu_to(d, ["Apps", group])
        assert labels(d) == items and d.speech.said[-1] == f"{group}, {items[0]}"
        for want in items[1:]:
            n = len(d.speech.said); d.encoder("ENC_DOWN", 0)
            assert d.speech.said[-1] == want and len(d.speech.said) == n + 1


def test_a_placeholder_says_not_built_yet_and_never_switches_app(tmp_path):
    d, st = make(tmp_path, app="perkins")
    d.hooks["display"] = lambda name: None
    for path, name in ((["Apps", "Cyberdeck", "Notes"], "Notes"), (["Apps", "Cyberdeck", "Exchange"], "Exchange")):
        menu_to(d, path)
        assert d.speech.said[-1] == f"{name}, not built yet" and d.menu is None
        assert d.app.id == "perkins" and st.app == "perkins"
    st.set("app", "cyber_notes")                           # a hand-edited file naming a placeholder
    d2, _ = make(tmp_path / "boot", app="cyber_notes")
    assert d2.app.id == "test_hardware"


def test_chords_classic_is_the_library_talker(tmp_path):
    d, st = make(tmp_path, app="chords_classic")
    assert d.mode == "library" and d.app.tft_idle() == ("Chords", None)
    assert [i["tft"] for i in d.app.menu_items()] == ["Library", "Release -25", "Release +25", "Stop",
                                                      "Spell it", "New words"]   # + spell-it's talker items (merge)


# ---- Chords ordered ---------------------------------------------------------------------------------------

def test_entering_chords_ordered_from_the_menu_says_its_name_then_the_top_level_uncut(tmp_path):
    """T-Rex 2026-12-01: the first finger must not be blind. The level is QUEUED after the name (no stop between)."""
    d, st = make(tmp_path)
    d.hooks["display"] = lambda name: None
    menu_to(d, ["Apps", "Chords", "Chords ordered"])
    assert d.app.id == "chords_ordered" and d.menu is None
    root = announce(d.app.root, "Words")
    assert root.startswith("Words: ") and d.speech.said[-2:] == ["Chords ordered", root]
    assert d.speech.log[-2:] == [("say", "Chords ordered"), ("say", root)]       # the name is not interrupted
    menu_to(d, ["Apps", "Perkins", "Perkins"])                                    # other apps: name only, as before
    assert d.speech.said[-1] == "Perkins"

def test_chords_ordered_reaches_every_node_of_both_trees_by_the_path_in_the_file(tmp_path):
    d, st = make(tmp_path, app="chords_ordered")
    d.hooks["display"] = lambda name: None
    clk = Clock()
    assert d.app.tft_idle()[0] == "Chords ord"
    for which, fname, title, n_nodes in (("words", "words_v0.tree", "Words", 449), ("phrases", "phrases_v0.tree", "Phrases", 227)):
        if d.app.which != which:
            menu_to(d, [f"{title} tree"])
        root = load(LIB / fname)
        nodes = list(root.walk())
        assert len(nodes) == n_nodes and len(root.kids) == 8 and max(len(n.kids) for n in nodes) <= 8
        for node in nodes:
            d.app.node = d.app.root
            for b in node.buttons():
                press(d, b, clk)
            assert d.app.node.text == node.text, (which, node.text)
            assert d.speech.said[-1] == announce(node, title)         # the node and its choices, in button order
            assert d.app.tft_idle()[1].startswith(node.text[:21] if not node.kids else f"{node.text}: 1 "[:21])
    press(d, 8, clk); press(d, 8, clk)                                 # a finger beyond the choices
    n = len(d.speech.said); press(d, 8, clk)
    assert d.speech.said[-1].startswith("Only ") or d.speech.said[-1] == "No more choices"


def test_execute_speaks_the_node_and_returns_to_the_top(tmp_path):
    d, st = make(tmp_path, app="chords_ordered")
    clk = Clock()
    for b in (8, 2, 2):                                   # thing > food > coffee
        press(d, b, clk)
    assert d.app.node.text == "coffee"
    chord(d, ["SR"], clk)
    assert d.speech.said[-1] == "coffee" and d.app.node is d.app.root and d.last_spoken == "coffee"
    chord(d, ["SR"], clk)                                 # nothing selected, nothing built
    assert d.speech.said[-1] == "Empty"


def test_generate_builds_i_want_coffee_from_three_words_and_execute_speaks_the_sentence(tmp_path):
    d, st = make(tmp_path, app="chords_ordered")
    clk = Clock()
    for path in ((1, 1), (3,), (8, 2, 2)):                # people > I ; want ; thing > food > coffee
        for b in path:
            press(d, b, clk)
        chord(d, ["SL"], clk)                             # generate: add the word, back to the top
        assert d.app.node is d.app.root
    assert d.app.sentence == ["I", "want", "coffee"] and d.speech.said[-1] == "I want coffee"   # heard as it grows
    assert d.app.tft_idle() == ("Chords ord", "I want coffee")
    chord(d, ["SR"], clk)                                 # execute at the top: the sentence
    assert d.speech.said[-1] == "I want coffee" and d.last_spoken == "I want coffee"
    menu_to(d, ["Clear the sentence"])
    assert d.app.sentence == []


def test_up_is_left_thumb_plus_7_and_at_the_top_removes_the_last_word(tmp_path):
    """The handoff said plain 7 = up, but v0 parents have 8 children (dot 7 picks the 7th). Bench question."""
    d, st = make(tmp_path, app="chords_ordered")
    clk = Clock()
    press(d, 8, clk); press(d, 2, clk)                    # thing > food
    assert d.app.node.text == "food"
    press(d, 7, clk)                                      # plain 7 picks the 7th child of food
    assert d.app.node.parent.text == "food"
    d.key("SL", True, clk()); d.key(7, True, clk()); d.key(7, False, clk()); d.key("SL", False, clk())   # SL + 7 = up
    assert d.app.node.text == "food" and d.speech.said[-1] == announce(d.app.node, "Words")
    d.key("SL", True, clk()); d.key(7, True, clk()); d.key(7, False, clk()); d.key("SL", False, clk())
    d.key("SL", True, clk()); d.key(7, True, clk()); d.key(7, False, clk()); d.key("SL", False, clk())
    assert d.app.node is d.app.root and d.app.sentence == []      # that SL release did not generate
    press(d, 3, clk); chord(d, ["SL"], clk)               # want -> sentence
    d.key("SL", True, clk()); d.key(7, True, clk()); d.key(7, False, clk()); d.key("SL", False, clk())
    assert d.app.sentence == [] and d.speech.said[-1] == "Removed want"


def test_phrase_tree_left_thumb_is_the_same_as_right_and_the_menu_switches_trees(tmp_path):
    d, st = make(tmp_path, app="chords_ordered")
    d.hooks["display"] = lambda name: None
    clk = Clock()
    menu_to(d, ["Phrases tree"])
    assert d.app.which == "phrases" and d.speech.said[-1].startswith("Phrases: ")
    press(d, 1, clk)                                      # Yes.
    assert d.app.node.text == "Yes."
    chord(d, ["SL"], clk)
    assert d.speech.said[-1] == "Yes." and d.app.node is d.app.root and d.app.sentence == []


def test_latency_rule_speech_is_issued_inside_the_key_event_and_any_press_interrupts(tmp_path):
    d, st = make(tmp_path, app="chords_ordered")
    clk = Clock()
    n = len(d.speech.said)
    d.key(1, True, clk())                                 # the press itself speaks: no release, no timer
    assert len(d.speech.said) == n + 1 and d.speech.log[-2] == ("stop", None)
    stops = d.player.stops
    d.key(2, True, clk())
    assert d.player.stops > stops and d.speech.log[-2] == ("stop", None)


def test_the_chords_apps_and_the_chosen_tree_come_back_after_a_reboot(tmp_path):
    """T-Rex 2026-12-01: "we want the additional menus to return on reboot"."""
    from device import Device
    from settings import Settings, FILENAME
    from test_apps import Rec, FakePlayer
    d, st = make(tmp_path, app="chords_ordered")
    d.hooks["display"] = lambda name: None
    menu_to(d, ["Phrases tree"])
    assert st.chords_tree == "phrases" and "chords_tree = phrases" in (tmp_path / FILENAME).read_text()
    st2 = Settings(tmp_path / FILENAME)                      # a new process reads the same file
    d2 = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=st2)
    d2.player = FakePlayer()
    assert d2.app.id == "chords_ordered" and d2.app.which == "phrases" and d2.app.title == "Phrases"
    for app in ("chords_classic", "perkins_phrases"):
        d3, st3 = make(tmp_path / app, app=app)
        assert Device(CFG, speech=Rec(), data_dir=tmp_path / app, log=False, settings=Settings(tmp_path / app / FILENAME)).app.id == app
    (tmp_path / "junk" ).mkdir(); (tmp_path / "junk" / FILENAME).write_text("chords_tree = banana\n")
    assert Settings(tmp_path / "junk" / FILENAME).chords_tree == "words"

