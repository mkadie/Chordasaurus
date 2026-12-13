"""Home and the first-run tutorial (apps.HomeApp, apps.TutorialApp, Device.boot; T-Rex 2026-12-04,
docs/HOME.md). No hardware."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aac" / "app"))
from device import Device                                       # noqa: E402
from settings import Settings, FILENAME                         # noqa: E402
from apps import KEY_ORDER                                      # noqa: E402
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
    def __init__(self, tmp_path, boot=True, done=False, start=None):
        self.st = Settings(tmp_path / FILENAME)
        if done:
            self.st.set("tutorial", "done")
        if start:
            self.st.set("start", start)
        self.d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=self.st)
        self.t = 1000
        if boot:
            self.d.boot()

    @property
    def said(self):
        return self.d.speech.said[-1]

    def k(self, key, pressed, dt=80):
        self.t += dt
        self.d.key(key, pressed, self.t)
        self.d.tick(self.t)

    def tap(self, key):
        self.k(key, True); self.k(key, False, 60)

    def knob(self, what="ENC_PRESS"):
        self.t += 50
        self.d.encoder(what, self.t)

    def held(self, ch):                                          # Spell it: hold a key, pick the exact letter
        h = KEY_OF[ch]
        self.k(h, True)
        self.t += 400; self.d.tick(self.t)
        k = dict((c, kk) for kk, c in self.d.speller.options(self.d.speller.hold))[ch]
        self.k(k, True, 50); self.k(k, False, 50); self.k(h, False, 50)

    def choose(self, word):
        self.tap("SR")
        sp = self.d.speller
        for _ in range(6):
            if word in sp.cands:
                break
            self.tap("SR")
        self.tap(spell.WORD_KEYS[sp.cands.index(word)])


def keys_part(r):
    for k in KEY_ORDER:
        assert r.d.app.id == "tutorial"
        r.tap(k)


# ---- tutorial ---------------------------------------------------------------------------------------------

def test_first_power_on_runs_the_tutorial_and_a_wrong_key_is_named(tmp_path):
    r = Run(tmp_path)
    assert r.d.app.id == "tutorial" and "Press dot 1, your left index" in r.said
    r.tap(4)
    assert r.said.startswith("That was dot 4, your right index.") and "Press dot 1" in r.said
    r.tap(1)
    assert r.said.startswith("Good.") and "dot 2, your left middle" in r.said


def test_tutorial_says_backspace_and_enter_not_dot_7_and_8(tmp_path):
    """T-Rex 2026-12-10: the keys are labelled BS and EN; the voice said "dot 7" and "dot 8"."""
    r = Run(tmp_path)
    for k in (1, 2, 3):
        r.tap(k)
    assert "Press backspace, your left little finger" in r.said and "dot 7" not in r.said
    r.tap(8)
    assert r.said.startswith("That was enter, your right little finger.")
    for k in (7, 4, 5, 6):
        r.tap(k)
    assert "Press enter, your right little finger" in r.said
    r.tap(8)
    assert "Press your left thumb" in r.said
    r.tap("SR")
    assert r.said.startswith("That was your right thumb.")     # not "right thumb, your right thumb"


def test_tutorial_all_the_way_with_skips_lands_on_home_and_runs_once(tmp_path):
    r = Run(tmp_path)
    keys_part(r)
    assert "press the knob" in r.said.lower()
    r.tap(1)
    assert r.said == "Press the knob, not a key."
    r.knob()
    assert "Voice prompts" in r.said
    r.tap("SL")                                                  # keep voice prompts
    assert r.st.visually_impaired and "your name" in r.said and r.d.mode == "spell"
    r.tap("SL")                                                  # Spell it, nothing typed: skip the name
    assert r.d.app.id == "tutorial" and r.d.mode == "tutorial" and "email" in r.said
    r.tap("SL")                                                  # skip email
    assert "about you" in r.said
    r.tap("SL")                                                  # skip about me; no name, so no share question
    assert r.d.app.id == "home" and "That's the tutorial" in r.said and "dot 1, Talk" in r.said
    assert r.st.tutorial == "done"
    again = Run(tmp_path)                                        # next power-on: Home, no tutorial
    assert again.d.app.id == "home"


def test_tutorial_name_spelled_and_shared(tmp_path):
    r = Run(tmp_path)
    keys_part(r); r.knob(); r.tap("SL")
    for c in "zyx":
        r.held(c)
    r.choose("zyx")
    r.tap("SL")                                                  # done: the name is saved
    assert r.d.who.get("name") == "Zyx" and "email" in r.said
    r.tap("SL"); r.tap("SL")
    assert "Share your name" in r.said
    r.tap("SR")
    assert r.d.who.share and r.d.app.id == "home"


def test_tutorial_voice_off_choice(tmp_path):
    r = Run(tmp_path)
    keys_part(r); r.knob()
    r.tap("SR")
    assert not r.st.visually_impaired


# ---- Home ------------------------------------------------------------------------------------------------

def test_home_keys_open_apps_and_left_thumb_goes_back(tmp_path):
    r = Run(tmp_path, done=True)
    assert r.d.app.id == "home"
    r.tap(1)
    assert r.d.app.id == "talk" and r.d.mode == "library" and r.st.app == "talk"
    r.knob(); assert r.d.menu["items"][0]["label"] == "Home"   # press, press: Home from anywhere
    r.knob()
    assert r.d.app.id == "home" and r.d.menu is None
    r.tap("SL")
    assert r.d.app.id == "talk"


def test_knob_press_reads_every_item_with_its_dot_even_with_voice_prompts_off(tmp_path):
    r = Run(tmp_path, done=True)
    r.st.set("visually_impaired", "off")
    r.knob()
    s = r.said
    assert s.startswith("Home.")
    for i, name in enumerate(("Talk", "Phrases", "Keyboard", "Braille", "Notes", "Exchange", "Help", "Settings"), 1):
        assert f"dot {i}, {name}" in s
    assert s.index("dot 1,") < s.index("dot 2,") < s.index("dot 8,")
    r.knob("ENC_DOWN")
    assert r.said == "dot 1, Talk"
    r.knob("ENC_DOWN")
    assert r.said == "dot 2, Phrases"


def test_braille_page_and_back(tmp_path):
    r = Run(tmp_path, done=True)
    r.tap(4)
    assert r.d.app.id == "home" and r.d.app.page == "braille" and "word suggestions" in r.said
    r.tap("SL")
    assert r.d.app.page == "top"
    r.tap(4)
    assert dict((k, act) for k, _, _, act in r.d.app.items())[4] == ("app", "perkins_words")
    try:
        import louis                                             # noqa: F401  (liblouis: on the board, not every PC)
    except ImportError:
        return
    r.tap(4)
    assert r.d.app.id == "perkins_words"


def test_phrases_opens_the_phrase_tree(tmp_path):
    r = Run(tmp_path, done=True)
    r.tap(2)
    assert r.d.app.id == "phrases" and r.d.spec["tree"] == "general-adult"
    r.k(1, True); r.k(1, False)                                  # "Yes."
    assert r.d.last_spoken == "Yes."
    r.knob(); r.knob()                                           # Home: the list is closed again
    assert r.d.spec is r.d.base


def test_not_built_items_say_so_and_keyboard_remembers_the_layout(tmp_path):
    r = Run(tmp_path, done=True)
    r.tap(6)
    assert "Exchange is not built yet" in r.said and r.d.app.id == "home"
    r.tap(3); r.tap(4)
    assert r.st.layout == "chords" and "not built yet" in r.said


def test_settings_from_home_opens_the_menu_on_settings(tmp_path):
    r = Run(tmp_path, done=True)
    r.tap(8)
    assert r.d.menu and r.d.menu["items"][0]["key"] == "volume" and r.said.startswith("Settings, Volume")
    labels = [i["label"] for i in r.d.menu["items"]]
    assert "Start on Home" in labels


def test_two_keys_at_once_do_nothing(tmp_path):
    r = Run(tmp_path, done=True)
    r.k(1, True); r.k(4, True); r.k(1, False); r.k(4, False)
    assert r.d.app.id == "home" and r.said == "One key at a time"


def test_start_last_resumes_the_last_app_and_home_is_never_stored(tmp_path):
    r = Run(tmp_path, done=True)
    r.st.set("start", "last")
    r.tap(1)
    r.knob(); r.knob()                                           # back to Home: settings.app stays "talk"
    assert r.st.app == "talk"
    again = Run(tmp_path)
    assert again.d.app.id == "talk"


def test_home_and_tutorial_are_not_in_the_apps_list(tmp_path):
    r = Run(tmp_path, done=True)
    labels = [i["label"] for i in r.d._apps_items()]
    assert not any(l.startswith(("Home", "Tutorial")) for l in labels)
    assert any(l.startswith("Talk") for l in labels)


def test_help_reruns_the_tutorial(tmp_path):
    r = Run(tmp_path, done=True)
    r.tap(7); r.tap(1)
    assert r.d.app.id == "tutorial" and "Press dot 1" in r.said
