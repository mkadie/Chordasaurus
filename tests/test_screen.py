"""The device screen (aac/app/screen.py, firmware 0.4.0 "screen"): what is happening, what the keys do, the current
selection; no device / debug information (T-Rex 2026-12-10). No hardware."""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "aac" / "app"), str(ROOT / "tests")]
import screen as S                                              # noqa: E402
from apps import APPS                                           # noqa: E402
from test_home import Run                                       # noqa: E402

DEBUG = ("fw ", "0.3.", "0.4.", "ST7789", "haptics", "clr", "top SPACE", "bot DOT", " dn", "Speech ready")


def states(tmp_path):
    """(name, Run) for every app, a held key, the menu and the tutorial."""
    r = Run(tmp_path / "tut")
    yield "tutorial", r
    r.tap(4)
    yield "tutorial-miss", r
    r = Run(tmp_path / "main", done=True)
    yield "home", r
    for app_id in APPS:
        if app_id in ("home", "tutorial"):
            continue
        r.d.switch_app(app_id, announce=False)
        yield app_id, r
        r.k(1, True)
        yield app_id + "-held", r
        r.k(1, False, 60); r.t += 600; r.d.tick(r.t)
    r.d.switch_app("talk", announce=False)
    r.knob()
    yield "menu", r


def check(f, items, w, h):
    s = S.encode(items)
    assert 0 < len(s) <= S.MAX_PAYLOAD
    assert all(32 <= ord(c) < 127 or c in "\x1e\x1f" for c in s)
    for x, y, sc, c, t in items:
        assert 0 <= x and x + len(t) * 6 * sc <= w and 0 <= y and y + 7 * sc <= h, (x, y, sc, t)
        assert not any(d in t for d in DEBUG), t
    return s


def test_every_app_and_state_fits_the_panel_and_the_message(tmp_path):
    seen = set()
    for name, r in states(tmp_path):
        f = S.fields(r.d)
        for w, h in ((240, 320), (128, 160)):
            check(f, S.layout(f, w, h), w, h)
        seen.add(name)
    assert {"tutorial", "home", "talk", "talk-held", "menu", "perkins"} <= seen


def test_each_key_label_sits_on_its_own_side(tmp_path):
    r = Run(tmp_path, done=True)
    r.d.switch_app("talk", announce=False)
    f = S.fields(r.d)
    items = S.layout(f)
    for k, label in f["keys"].items():
        first = S._wrap(S._ascii(label), 9, 2)[0]
        xs = [x for x, y, sc, c, t in items if t == first and sc == 2]
        assert xs, (k, label)
        if k in S.LEFT:
            assert min(xs) < 120
        else:
            assert max(x + len(first) * 12 for x in xs) > 120


def test_talk_shows_where_you_are_the_line_and_what_the_thumbs_do(tmp_path):
    r = Run(tmp_path, done=True)
    r.tap(1)                                                     # Home > Talk
    f = S.fields(r.d)
    assert f["ctx"] == "Talk" and f["SL"] == "delete" and f["SR"] == "speak"
    assert f["keys"][1] == "People" and f["keys"][8] == "Spell it"
    r.k(1, True)                                                 # holding People: its children on the keys
    f = S.fields(r.d)
    assert f["ctx"] == "Talk > People" and 1 in f["hi"] and f["keys"] and "People" not in f["keys"].values()


def test_tutorial_lights_the_key_it_wants_and_names_every_finger(tmp_path):
    r = Run(tmp_path)
    f = S.fields(r.d)
    assert f["main"] == "Press dot 1" and f["hi"] == {1} and f["keys"][7] == "left little"
    r.tap(4)
    assert S.fields(r.d)["note"].startswith("That was dot 4")


def test_home_and_menu(tmp_path):
    r = Run(tmp_path, done=True)
    f = S.fields(r.d)
    assert f["ctx"] == "Home" and f["keys"][1] == "Talk" and f["keys"][8] == "Settings" and not f["SL"]
    r.knob()                                                     # Home: the knob reads the list; Talk opens the menu
    r.tap(1); r.knob()
    f = S.fields(r.d)
    assert f["ctx"].startswith("Menu") and f["main"] and "turn" in f["hint"] and not f["keys"]


def test_encode_matches_the_firmware_parser_format():
    items = [(4, 2, 2, S.KEY, "delete"), (100, 300, 1, S.DIM, "knob: menu")]
    s = S.encode(items)
    recs = [r.split("\x1f") for r in s.split("\x1e")]
    assert recs == [["4", "2", "2", "k", "delete"], ["100", "300", "1", "d", "knob: menu"]]
    assert S.panel_size("ST7735") == (128, 160) and S.panel_size("ST7789") == (240, 320) and S.panel_size("") == (240, 320)


def test_non_tree_modes_show_their_own_keys(tmp_path):
    r = Run(tmp_path, done=True)
    r.d.switch_app("perkins", announce=False)
    f = S.fields(r.d)
    assert f["keys"][1] == "dot 1" and f["keys"][7] == "backspace" and f["SL"] == "space"
    r.d.switch_app("chords_ordered", announce=False)
    f = S.fields(r.d)
    assert f["keys"] and "People" not in f["keys"].values() and f["SR"] == "say"
    r.d.switch_app("talk", announce=False)
    r.d.open_spell()
    f = S.fields(r.d)
    assert f["ctx"].endswith("Spell it") and f["keys"][1].startswith("abcd")


def test_parts_are_small_and_rebuild_the_payload():
    s = "x" * 400
    ps = S.parts(s)
    assert [p[0] for p in ps] == ["S", "C", "E"] and all(len(p) <= S.PART + 1 for p in ps)
    assert "".join(p[1:] for p in ps) == s
    assert S.parts("short") == ["Ashort"]


def test_tutorial_name_step_says_what_each_key_does(tmp_path):
    """T-Rex 2026-12-10: at "enter your name" the screen "needs context information about what the keys are doing"."""
    from test_home import keys_part, KEY_OF
    r = Run(tmp_path)
    keys_part(r); r.knob(); r.tap("SL")                          # keys, knob, keep voice prompts -> your name
    f = S.fields(r.d)
    assert f["ctx"] == "Tutorial > your name" and f["keys"][1] == "abcd" and f["SL"] == "done" and f["SR"] == "words"
    for ch in "mic":
        r.tap(KEY_OF[ch])
    f = S.fields(r.d)
    assert "right thumb" in f["note"] and f["main"].split()[0] == r.d.speller.cands[0]   # suggestions on top
    r.tap("SR")
    f = S.fields(r.d)
    assert "pick its word" in f["note"] and all(len(w) > 1 for w in f["keys"].values())


def test_spell_it_shows_the_suggestions_on_top_as_you_type(tmp_path):
    """T-Rex 2026-12-10: "push the first keys and have you suggest, maybe on top"; "Ho" must find "How"."""
    from test_home import KEY_OF
    r = Run(tmp_path, done=True)
    r.d.switch_app("talk", announce=False)
    r.d.open_spell()
    for ch in "ho":
        r.tap(KEY_OF[ch])
    f = S.fields(r.d)
    assert "how" in f["main"].split()[:4], f["main"]


def test_talk_tap_opens_a_category_and_the_right_thumb_selects_it(tmp_path):
    """Hybrid input (T-Rex 2026-12-10): tap = open the submenu, hold = chord; select confirms a category word."""
    r = Run(tmp_path, done=True)
    r.tap(1)                                                     # Home > Talk
    r.tap(1)                                                     # People: opened, not added
    f = S.fields(r.d)
    assert r.d.compose.text() == "" and f["ctx"] == "Talk > People" and f["keys"][4] == "pronouns"
    assert f["SL"] == "back" and f["SR"] == "add People"
    r.tap(4)                                                     # pronouns
    r.tap(2)                                                     # I: has its own list (me, my ...): opened
    f = S.fields(r.d)
    assert f["ctx"].endswith("pronouns > I") and f["keys"][5] == "me"
    r.tap("SR")                                                  # select: "I"
    assert r.d.compose.text() == "I" and S.fields(r.d)["ctx"] == "Talk"
    r.tap(1); r.tap(4); r.tap(2); r.tap(5)                       # a word with no list: added at once
    assert r.d.compose.text() == "I me" and r.d.sel.base == ()
    r.tap(1); r.tap("SL")                                        # back out of People: nothing added
    assert r.d.sel.base == () and r.d.compose.text() == "I me"


def test_talk_chord_from_an_open_category_and_a_slow_release(tmp_path):
    """A chord starts from the open category; a late finger (0.26 s, the bench log) no longer steps back."""
    r = Run(tmp_path, done=True)
    r.tap(1)
    r.k(1, True); r.k(4, True); r.k(2, True)                     # People > pronouns > I
    r.k(2, False, 300); r.k(1, False, 40); r.k(4, False, 220)
    assert r.d.sel.base == (1, 4, 2)                             # I opened (has a list), not "pronouns" added
    r.k(5, True); r.k(5, False, 400)                             # me
    assert r.d.compose.text() == "me"
