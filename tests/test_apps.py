"""Apps on the device host (DECISIONS 2026-11-28, "Apps and the encoder"): switching with the encoder, the
spoken menu, and the three Perkins apps (stock, + words, + phrases). No pygame, no hardware."""
import json, pathlib, random, sys, time
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "predict"))
pytest.importorskip("louis")
from device import Device                     # noqa: E402
from settings import Settings, FILENAME       # noqa: E402
from predict import WordPredictor, PhrasePredictor, LEARN_AFTER   # noqa: E402

CFG = json.loads((pathlib.Path(__file__).parent.parent / "aac" / "app" / "configs" / "hs10k.json").read_text())
LETTER = {"a": (1,), "c": (1, 4), "e": (1, 5), "h": (1, 2, 5), "l": (1, 2, 3), "n": (1, 3, 4, 5), "o": (1, 3, 5),
          "t": (2, 3, 4, 5), "w": (2, 4, 5, 6), "y": (1, 3, 4, 5, 6), "z": (1, 3, 5, 6), "r": (1, 2, 3, 5),
          "b": (1, 2), "s": (2, 3, 4), "i": (2, 4), "p": (1, 2, 3, 4)}


class Rec:
    """Fake speech: what was said, in order, with every stop() as a marker."""
    def __init__(self):
        self.said, self.log = [], []

    def say(self, t):
        self.said.append(t); self.log.append(("say", t))

    def stop(self):
        self.log.append(("stop", None))


class FakePlayer:
    def __init__(self):
        self.levels, self.stops = [], 0

    def set_level(self, v):
        self.levels.append(v)

    def stop(self):
        self.stops += 1


def make(tmp_path, app=None):
    st = Settings(tmp_path / FILENAME)
    if app:
        st.set("app", app)
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=st)
    d.player = FakePlayer()
    return d, st


class Clock:
    def __init__(self):
        self.t = 1000

    def __call__(self, dt=20):
        self.t += dt
        return self.t


def chord(d, keys, clk):
    for k in keys:
        d.key(k, True, clk())
    for k in keys:
        d.key(k, False, clk())


def word(d, s, clk):
    for ch in s:
        chord(d, LETTER[ch], clk)


def menu_to(d, path, t=0):
    """Open the menu and walk it by labels (prefix match), pressing at each step."""
    d.encoder("ENC_PRESS", t)
    for want in path:
        for _ in range(len(d.menu["items"])):
            if d.menu["items"][d.menu["i"]]["label"].startswith(want):
                break
            d.encoder("ENC_DOWN", t)
        else:
            raise AssertionError(f"{want} not in {[i['label'] for i in d.menu['items']]}")
        d.encoder("ENC_PRESS", t)


# ---- host and switching --------------------------------------------------------------------------------

def test_default_app_is_test_hardware_and_the_menu_lists_perkins_as_one_group(tmp_path):
    d, st = make(tmp_path)
    assert d.app.id == "test_hardware" and st.app == "test_hardware"
    d.encoder("ENC_PRESS", 0); d.encoder("ENC_DOWN", 0); d.encoder("ENC_PRESS", 0)   # Home, Apps: open Apps
    labels = [i["label"] for i in d.menu["items"]]
    assert labels == ["Talk", "Phrases", "ASL test", "Test Hardware App, current", "Perkins", "Chords", "Cyberdeck",
                      "Back"]   # 2026-12-04: Talk, Phrases, ASL test (spell-it) + the Chords and Cyberdeck groups (main)
    assert d.speech.said[-1] == "Apps, Talk"
    for _ in range(4):
        d.encoder("ENC_DOWN", 0)
    d.encoder("ENC_PRESS", 0)                                    # Perkins group
    assert [i["label"] for i in d.menu["items"]] == ["Perkins", "Perkins with words", "Perkins with phrases", "Back"]
    assert d.speech.said[-1] == "Perkins, Perkins"


def test_switching_app_speaks_its_name_persists_and_a_new_device_boots_into_it(tmp_path):
    d, st = make(tmp_path)
    menu_to(d, ["Apps", "Perkins", "Perkins with words"])
    assert d.menu is None and d.app.id == "perkins_words" and d.speech.said[-1] == "Perkins with words"
    assert Settings(tmp_path / FILENAME).app == "perkins_words"
    d2 = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / FILENAME))
    assert d2.app.id == "perkins_words" and d2.speech.said == []          # boot restores silently
    menu_to(d2, ["Apps", "Perkins, current", "Perkins with words, current"])
    assert d2.app.id == "perkins_words" and d2.speech.said[-1] == "Perkins with words, already running"


def test_an_unknown_app_in_the_file_falls_back_to_test_hardware(tmp_path):
    (tmp_path / FILENAME).write_text("volume = 90\napp = no_such_app\n")
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / FILENAME))
    assert d.app.id == "test_hardware"


def test_every_encoder_action_in_the_menu_speaks(tmp_path):
    """T-Rex 2026-11-28: the encoder speaks with every action, so a blind user knows where they are."""
    rng = random.Random(7)
    for app in ("test_hardware", "perkins", "perkins_words", "perkins_phrases"):
        d, st = make(tmp_path / app, app=app)
        d.hooks["display"] = lambda name: None
        t = 0
        for _ in range(400):
            t += 50
            what = rng.choice(["ENC_UP", "ENC_DOWN", "ENC_DOWN", "ENC_PRESS"])
            if d.menu is None and what != "ENC_PRESS":
                continue                                    # rotation outside the menu does nothing (spec)
            if d.menu is not None and d.menu["level"] == "list":
                item = d.menu["items"][d.menu["i"]]
                if what == "ENC_PRESS" and item.get("label") == "Stop speaking":
                    continue                                # the one deliberately silent item
            n, m, vi = len(d.speech.said), len(d.speech.log), d.vi
            d.encoder(what, t)
            if not vi:
                continue                                    # visually impaired mode off: silence is correct
            assert len(d.speech.said) > n, f"{app}: {what} said nothing (menu {d.menu and d.menu['level']})"
            first_say = next(i for i in range(m, len(d.speech.log)) if d.speech.log[i][0] == "say")
            assert d.speech.log[first_say - 1][0] == "stop"  # each step interrupts the previous one (a greeting may queue behind the name)


def test_menu_timeout_and_any_key_exit_are_spoken(tmp_path):
    d, st = make(tmp_path)
    d.encoder("ENC_PRESS", 0)
    d.tick(20_000)
    assert d.menu is None and d.speech.said[-1] == "Menu closed"
    d.encoder("ENC_PRESS", 30_000)
    d.key(1, True, 30_100)
    assert d.menu is None and d.speech.said[-1] == "Menu closed"


def test_the_event_log_carries_every_ui_line_prompt_and_stop_for_bench_evidence(tmp_path):
    """2026-12-01: the menu speech left no trace on the board (RESULTS), so bench verification and the
    press-to-silence latency could not be read back. Every ui line, prompt, say and interrupt is a row."""
    import csv
    st = Settings(tmp_path / FILENAME); st.set("app", "perkins_words")
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=True, settings=st)
    d.player = FakePlayer(); d.hooks["display"] = lambda name: None
    clk = Clock()
    d.encoder("ENC_PRESS", clk()); d.encoder("ENC_DOWN", clk())          # Menu, Home / Apps (Home first since 2026-12-04)
    d.key(1, True, clk()); d.key(1, False, clk())                          # any key: menu closed (that chord is swallowed)
    word(d, "a", clk)                                                      # letter a -> a word prompt
    d.key(1, True, clk())                                                  # the next press cuts the prompt off
    d.log.flush()
    rows = list(csv.reader(open(next(tmp_path.glob("events-*.csv")))))
    kinds = [r[2] for r in rows]
    ui = [r[3] for r in rows if r[2] == "ui"]
    assert ui[:2] == ["Menu, Home", "Apps"] and "Menu closed" in ui
    assert all(r[4] == "1" for r in rows if r[2] in ("ui", "prompt"))     # visually impaired on: all spoken
    assert "prompt" in kinds and kinds.count("stop") >= 3
    i_key = max(i for i, r in enumerate(rows) if r[2] == "1" and r[3] == "1")
    assert "stop" in kinds[i_key:]                                        # the press is followed by the stop row
    st.set("visually_impaired", "off"); d.app.settings_changed()
    d.encoder("ENC_PRESS", clk()); d.log.flush()
    last = list(csv.reader(open(next(tmp_path.glob("events-*.csv")))))[-1]
    assert last[2] == "ui" and last[4] == "1" and "Visually impaired off, press to turn on" in last[3]   # the way back is spoken
    d.encoder("ENC_DOWN", clk()); d.log.flush()
    last = list(csv.reader(open(next(tmp_path.glob("events-*.csv")))))[-1]
    assert last[2] == "ui" and last[4] == "0"                            # a silent step is still a row


# ---- 2. Perkins (stock) ----------------------------------------------------------------------------------

def test_stock_perkins_types_grade_2_and_echoes_the_word(tmp_path):
    d, st = make(tmp_path, app="perkins")
    clk = Clock()
    word(d, "hello", clk); chord(d, ["SR"], clk)        # either thumb = space in the stock app
    assert d.speech.said[-1] == "hello"
    assert d.view()["braille"]["text"].strip() == "hello"
    assert d.app.tft_idle() == ("Perkins", "hello")


# ---- 3. Perkins + words ----------------------------------------------------------------------------------

def test_words_app_speaks_the_top_prediction_after_every_letter(tmp_path):
    d, st = make(tmp_path, app="perkins_words")
    wp = WordPredictor()
    clk = Clock()
    typed = ""
    for ch in "hel":
        typed += ch
        chord(d, LETTER[ch], clk)
        assert d.speech.said[-1] == wp.candidates(typed, 1)[0]
    assert d.view()["prompt"] == wp.candidates("hel", 1)[0]


def test_right_thumb_accepts_the_word_and_adds_a_space_left_thumb_is_space(tmp_path):
    d, st = make(tmp_path, app="perkins_words")
    clk = Clock()
    word(d, "beca", clk)
    assert d.speech.said[-1] == "because"
    chord(d, ["SR"], clk)
    assert d.app.ed.text() == "because " and d.speech.said[-1] == "because"   # echo = the confirmation
    assert d.app.prompt is None
    word(d, "it", clk); chord(d, ["SL"], clk)                                  # left thumb: plain space
    assert d.app.ed.text() == "because it "
    chord(d, ["SR"], clk)                                                       # nothing to accept: space
    assert d.app.ed.text().endswith(" ")


def test_accept_keeps_the_capital_the_user_typed(tmp_path):
    d, st = make(tmp_path, app="perkins_words")
    clk = Clock()
    chord(d, [6], clk)                                   # capital indicator
    word(d, "beca", clk)
    assert d.speech.said[-1] == "because"                # spoken lowercase: the cached form
    assert d.app.prompt["text"] == "Because"
    chord(d, ["SR"], clk)
    assert d.app.ed.text() == "Because "


def test_latency_rule_prompt_is_issued_by_the_release_itself_and_any_press_stops_it(tmp_path):
    """CONVENTIONS.md "write the latency expectation as a test": no timer between the letter and its prompt, and a
    new key never waits for the old prompt to finish."""
    d, st = make(tmp_path, app="perkins_words")
    d.key(1, True, 10); d.key(2, True, 20); d.key(5, True, 30)
    n = len(d.speech.said)
    d.key(1, False, 40); d.key(2, False, 41); d.key(5, False, 42)      # the release completes "h"
    assert len(d.speech.said) == n + 1                                 # spoken inside key(), no tick() needed
    stops = d.player.stops
    d.key(1, True, 60)                                                 # the next press
    assert d.player.stops == stops + 1 and d.speech.log[-1] == ("stop", None)


def test_prediction_lookup_is_fast_enough_for_every_letter():
    wp = WordPredictor()
    times = []
    for a in "abcdefghijklmnopqrstuvwxyz":
        for p in (a, a + "e", a + "an"):
            t0 = time.perf_counter(); wp.candidates(p, 3); times.append(time.perf_counter() - t0)
    times.sort()
    p95, worst = times[int(len(times) * .95)], times[-1]
    print(f"candidates(): p50 {times[len(times)//2]*1e3:.2f} ms, p95 {p95*1e3:.2f} ms, max {worst*1e3:.2f} ms")
    assert p95 < 0.010                                   # this host; the A53 at 2 GHz is a few times slower


def test_adaptive_ranking_and_learning(tmp_path):
    wp = WordPredictor(tmp_path)
    before = wp.candidates("th", 3)
    rare = [w for w in wp.sorted if w.startswith("th") and w not in before][-1]
    for _ in range(40):
        wp.learn(rare)
    assert wp.candidates("th", 1) == [rare]               # use raises a word over frequency
    assert WordPredictor(tmp_path).candidates("th", 1) == [rare]          # persisted
    for i in range(LEARN_AFTER):
        assert "zorblax" not in wp.candidates("zor", 5)
        wp.learn("zorblax")
    assert "zorblax" in wp.candidates("zor", 5)          # a new word, offered after its 2nd use
    for _ in range(5):
        wp.learn("damn")
    assert "damn" not in wp.candidates("dam", 10)         # the blocklist is never offered


def test_typed_words_are_learned_on_space(tmp_path):
    d, st = make(tmp_path, app="perkins_words")
    clk = Clock()
    word(d, "hello", clk); chord(d, ["SL"], clk)
    assert d.app.words.uses["hello"][0] == 1


# ---- 4. Perkins + phrases -----------------------------------------------------------------------------

def test_phrase_predictor_matches_whole_words_user_phrases_first():
    pp = PhrasePredictor([("Can you help me?", "library"), ("Can you say that again?", "library"),
                          ("Can you call my mom", "user"), ("Canada is big", "library")])
    assert pp.candidates("can you") == ["Can you call my mom", "Can you help me?", "Can you say that again?"]
    assert pp.candidates("can") [0] == "Can you call my mom"
    assert "Canada is big" not in pp.candidates("can")
    assert pp.candidates("") == [] and pp.candidates("can you help me") == []


def test_phrases_app_offers_the_continuing_phrase_after_an_accepted_word(tmp_path):
    d, st = make(tmp_path, app="perkins_phrases")
    clk = Clock()
    word(d, "pleas", clk)
    assert d.speech.said[-1] == "please"
    chord(d, ["SR"], clk)                                 # accept the word ...
    phrase = d.app.phrases.candidates("please")[0]
    assert d.app.prompt == {"kind": "phrase", "text": phrase} and d.speech.said[-1] == phrase
    chord(d, ["SR"], clk)                                 # ... and the phrase
    assert d.app.ed.text().strip() == phrase.strip() and d.speech.said[-1] == phrase
    assert d.app.prompt is None


def test_a_letter_after_a_word_goes_back_to_word_prediction(tmp_path):
    d, st = make(tmp_path, app="perkins_phrases")
    clk = Clock()
    word(d, "pleas", clk); chord(d, ["SR"], clk)
    assert d.app.prompt["kind"] == "phrase"
    chord(d, LETTER["h"], clk)
    assert d.app.prompt is None or d.app.prompt["kind"] == "word"


# ---- visually impaired mode (T-Rex 2026-11-28): voice prompting on/off in favour of the screen ------------

def set_vi(d, on, t=0):
    menu_to(d, ["Settings", "Visually impaired"], t)
    if d.menu["value"] != on:
        d.encoder("ENC_DOWN", t)
    d.encoder("ENC_PRESS", t)


def test_visually_impaired_defaults_on_and_round_trips(tmp_path):
    st = Settings(tmp_path / FILENAME)
    assert st.visually_impaired is True
    st.set("visually_impaired", "off"); assert Settings(tmp_path / FILENAME).visually_impaired is False
    (tmp_path / FILENAME).write_text("visually_impaired = junk\n")
    assert Settings(tmp_path / FILENAME).visually_impaired is True      # a bad value falls to the safe side


def test_off_silences_the_menu_and_prompts_but_the_screen_still_has_them(tmp_path):
    d, st = make(tmp_path, app="perkins_words")
    set_vi(d, False)
    assert st.visually_impaired is False and d.speech.said[-1] == "Visually impaired off"   # the switch is heard
    n = len(d.speech.said)
    clk = Clock()
    word(d, "beca", clk)
    assert len(d.speech.said) == n                         # no prediction spoken ...
    assert d.view()["prompt"] == "because" and d.app.tft_idle()[1] == "> because"   # ... it is on the screen
    chord(d, ["SR"], clk)
    assert d.app.ed.text() == "because " and len(d.speech.said) == n   # accept works; no echo
    chord(d, [8], clk)
    assert d.speech.said[-1] == "because"                   # what the user SAYS (enter) is still spoken


def test_off_still_speaks_one_line_when_the_menu_opens_the_way_back_on(tmp_path):
    d, st = make(tmp_path)
    set_vi(d, False)
    d.encoder("ENC_PRESS", 100)
    assert d.speech.said[-1] == "Menu, Visually impaired off, press to turn on"
    n = len(d.speech.said)
    d.encoder("ENC_DOWN", 101)
    assert len(d.speech.said) == n                         # other items are silent while off
    d.encoder("ENC_UP", 102)
    d.encoder("ENC_PRESS", 103)                            # the first item: turn it back on
    assert st.visually_impaired is True and d.speech.said[-1] == "Visually impaired on"
    d.encoder("ENC_PRESS", 200)
    assert d.speech.said[-1] == "Menu, Home"               # and the menu speaks again
