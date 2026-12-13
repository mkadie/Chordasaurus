"""The apps that run on the device host (DECISIONS 2026-11-28, "Apps and the encoder").

The host (device.Device) owns speech, settings, panel sleep, the event log and the encoder menu. One app is
active; it gets every key edge (unless the menu is open) and every tick, contributes items to the menu, and
says what the TFT shows when the menu is closed.

    test_hardware     the software as it was on 2026-11-27 (library talker, compose, browse, braille mode)
    perkins           the braille editor as it is: UEB grade 2, either thumb = space
    perkins_words     grade 1; the top predicted word is spoken after every letter; right thumb (SR) accepts it
    perkins_phrases   perkins_words, and after an accepted word the best phrase that continues the line is
                      spoken; SR accepts it
    home              the start page (2026-12-04, docs/HOME.md): eight items on the finger keys, thumbs back/home
    talk, phrases     the library talker under plain names: the word tree, or the phrase tree open
    asl               ASL test: words picked in ASL order, the English sentence they make is spoken (docs/ASL.md)
    tutorial          first run: the keys, the knob, voice prompts, Who I am; then Home
    chords_classic    (group Chords) the library talker as it is: held-sequence selection
    chords_ordered    (group Chords) a category tree, one finger press per level picks 1 of 8; thumbs execute /
                      generate (handoff 2026-11-30, to be confirmed at the bench)
    cyber_notes, cyber_exchange   (group Cyberdeck) placeholders: the conference functions

A placeholder is in the menu; selecting it says "<name>, not built yet" and the current app stays.

No pygame, no I/O beyond the user files: runs under the tests.
"""
import pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
for sub in ("braille", "predict", "asl"):
    p = str(ROOT / "aac" / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

THUMBS = ("SL", "SR")
SPACE = "⠀"


class App:
    id = "app"
    group = None             # apps sharing a group sit in one submenu of Apps (e.g. "Perkins")
    hybrid = False           # word-tree apps: True = letting go on a category OPENS it (menus), on a word adds it;
                             # the right thumb selects the open category's own word (T-Rex 2026-12-10, hybrid input)
    listed = True            # shown in the encoder menu's Apps list
    remember = True          # stored as settings.app (the app "start = last" resumes); Home / the tutorial are not
    placeholder = False      # in the menu, not built: selecting it speaks "<name>, not built yet" and does not switch
    serves = None            # which of the three USES it serves (the applications list, bin/apps-list); None = the
                             # device itself (Home, the tutorial), left out of the applications list
    variant_of = None        # an app id: listed under that app, not on its own line
    about = ""               # one line for the applications list
    name = "App"             # spoken, and shown on the desktop
    short = "App"            # the TFT's mode field fits ~10 characters

    def __init__(self, host):
        self.host = host

    def enter(self):
        pass

    def greeting(self):
        """Spoken right after the app's name when it is entered from the menu, queued (not interrupting), so the
        name is heard whole. None = nothing more. Chords ordered announces its top level (T-Rex 2026-12-01)."""
        return None

    def exit(self):
        pass

    def key(self, k, pressed, t):
        pass

    def tick(self, t):
        pass

    def encoder(self, what, t):
        """The knob while the encoder menu is closed. Return True if the app used it (the menu does not open)."""
        return False

    def render(self, compose):
        """What the right thumb speaks instead of the compose buffer (ASL: the English sentence), or None."""
        return None

    def after_add(self):
        """A word or phrase was just added to the compose buffer."""
        pass

    def settings_changed(self):
        """A setting that apps read changed (visually impaired mode)."""
        pass

    def menu_items(self):
        """Extra top-level menu items: dicts with label (spoken), tft, fn, optional say (False = silent)."""
        return []

    types_on_tick = False    # True when tick() can change the line (held-selector commits): the host diffs it then too

    def types_as_you_go(self):
        """True when this app's keys are braille typing (Perkins, braille mode): the USB keyboard follows the line
        key by key whatever `keyboard_send` says. False: with keyboard_send = select (the default) only what the
        app SENDS (host.send, the right thumb) reaches the computer (T-Rex 2026-12-02)."""
        return False

    def line(self):
        """The text this app is composing right now, as the USB keyboard should see it (device.py types the
        difference after every key when the Keyboard setting is on). Default: the host's compose buffer."""
        return self.host.compose.text()

    def view(self, v):
        """Add this app's state to the host's view dict (pygame front end)."""
        return v

    def tft_idle(self):
        """(mode text, status text or None = the front end's default) for the TFT when the menu is closed."""
        return self.short, None


# ---- 1. Test Hardware App: the 2026-11-27 software, unchanged ---------------------------------------------

class TestHardwareApp(App):
    id, name, short = "test_hardware", "Test Hardware App", "Test HW"
    serves = "aac"
    variant_of = "talk"
    about = "the library talker as first built: compose, browse, braille mode"
    types_on_tick = True     # library mode commits a held selection from tick()

    def key(self, k, pressed, t):
        self.host._legacy_key(k, pressed, t)

    def line(self):
        h = self.host
        if h.mode == "braille" and h.braille:
            return h.braille.get("text", "")
        return h.compose.text()

    def tick(self, t):
        self.host._legacy_tick(t)

    def types_as_you_go(self):
        return self.host.mode == "braille"

    def exit(self):
        h = self.host
        if h.mode != "library":
            h.set_mode("library")

    def menu_items(self):
        h = self.host
        return [
            {"label": f"Library, {h.base['title']}", "tft": "Library", "fn": lambda: h.set_mode("library")},
            {"label": "Braille mode, grade 2", "tft": "Braille", "fn": lambda: h.set_mode("braille")},
            {"label": f"Release window minus 25, now {h.release_ms}", "tft": "Release -25", "fn": lambda: h._rw(-25)},
            {"label": f"Release window plus 25, now {h.release_ms}", "tft": "Release +25", "fn": lambda: h._rw(+25)},
            {"label": "Stop speaking", "tft": "Stop", "say": False, "fn": lambda: h.device_command("stop")},
            {"label": "Spell it", "tft": "Spell it", "fn": h.open_spell},
            {"label": f"Place new words, {len(h.new_words())} waiting", "tft": "New words", "fn": h.open_edit},
        ]

    def tft_idle(self):
        h = self.host
        if h.mode == "spell" and h.speller and h.spell_target:
            return h.speller.tft_text()[0], (h._field_text() or h.speller.tft_text()[1])[-21:]
        if h.mode == "spell" and h.speller:
            return h.speller.tft_text()
        if h.mode == "edit" and h.edit:
            return "Place", h.edit["words"][0][:21]
        return ("Braille" if h.mode == "braille" else "Test HW"), None


# ---- 2. Perkins: the braille editor as it is ---------------------------------------------------------------

class PerkinsApp(App):
    id, name, short = "perkins", "Perkins", "Perkins"
    serves = "braille"
    variant_of = None
    about = "a Perkins braille keyboard: UEB grade 2 from six keys; in visually impaired mode every word is read back"
    group = "Perkins"
    grade = 2

    def enter(self):
        from chord import ChordResolver
        from engine import BrailleEditor
        h = self.host
        self.res = ChordResolver()
        self.raw = set()                          # physical keys seen in the chord being built (which thumb)
        self.cells, self.text = [], ""

        def show(cells, text):
            self.cells, self.text = list(cells), text
        self.ed = BrailleEditor(speak=h.say, show=show, save=lambda s: h.user.add("Phrases", s), grade=self.grade)
        self.settings_changed()
        h.mode = "braille"
        h.braille = {"cells": self.cells, "text": self.text}

    def settings_changed(self):
        # word echo is a voice PROMPT: on in visually impaired mode, off when the screen carries it
        self.ed.echo = "word" if self.host.vi else "off"

    def exit(self):
        self.host.mode, self.host.braille = "library", None

    def key(self, k, pressed, t):
        if pressed:
            self.raw.add(k)
        ch = self.res.event("S" if k in THUMBS else k, pressed, t)
        if ch is None:
            return
        raw, self.raw = self.raw, set()
        self.chord(ch, raw)
        self.host.braille = {"cells": self.cells, "text": self.text}

    def chord(self, ch, raw):
        if ch.keys == {8}:
            self.host.enter_pending = True        # the line is sent: the keyboard presses Enter, not Backspace x n
        self.ed.chord(ch)

    def line(self):
        return self.ed.text()

    def types_as_you_go(self):
        return True

    def menu_items(self):
        return [{"label": "Read the line", "tft": "Read line", "say": False,
                 "fn": lambda: self.host.say(self.ed.text().strip() or "Empty")}]

    def view(self, v):
        v["mode"], v["braille"] = "braille", {"cells": self.cells, "text": self.text}
        return v

    def tft_idle(self):
        tail = self.text.strip()[-21:]
        return self.short, (tail or None)


# ---- 3. Perkins + words: speak the top prediction after every letter, SR accepts ----------------------

class PerkinsWordsApp(PerkinsApp):
    id, name, short = "perkins_words", "Perkins with words", "Perk+word"
    serves = "braille"
    variant_of = "perkins"
    about = "grade 1, the most likely word spoken after every letter; the right thumb accepts it"
    grade = 1

    def enter(self):
        super().enter()
        from predict import WordPredictor
        self.words = WordPredictor(self.host.data_dir)
        self.prompt = None                        # {"kind": "word"|"phrase", "text": str}

    def key(self, k, pressed, t):
        if pressed:
            self.host.interrupt()                 # any key stops the prompt that is playing (latency rule)
        super().key(k, pressed, t)

    # -- line helpers (cells -> text) --
    def _word_start(self):
        c = self.ed.cells
        i = len(c)
        while i > 0 and c[i - 1] != SPACE:
            i -= 1
        return i

    def partial(self):
        """Text of the word being typed (grade 1 back-translation of the cells after the last space)."""
        i = self._word_start()
        return self.ed.text(self.ed.cells[i:]) if i < len(self.ed.cells) else ""

    def _cells_for(self, text):
        import louis
        from engine import TABLES
        return list(louis.translateString(TABLES[self.grade], text))

    @staticmethod
    def _case_like(word, typed):
        if len(typed) > 1 and typed.isupper():
            return word.upper()
        if typed[:1].isupper():
            return word[:1].upper() + word[1:]
        return word

    # -- prompts --
    def _say_prompt(self, kind, text):
        self.prompt = {"kind": kind, "text": text}
        # words are spoken lowercase: the speech cache is keyed by exact text and bin/precache --words fills
        # it lowercase; the accepted word still gets the capital the user typed
        self.host.prompt(text.lower() if kind == "word" else text)

    def _word_prompt(self):
        typed = self.partial()
        c = self.words.candidates(typed, 1)
        if c:
            self._say_prompt("word", self._case_like(c[0], typed))
        else:
            self.prompt = None

    def chord(self, ch, raw):
        keys = ch.keys
        thumb_only = keys == {"S"}
        if thumb_only and raw & set(THUMBS) == {"SR"} and self.prompt:
            return self.accept()
        before = len(self.ed.cells)
        if thumb_only or keys == {8}:             # space or enter commits the word being typed
            w = self.partial()
            if w:
                self.words.learn(w)
        self.prompt = None
        if keys == {8}:
            self.host.enter_pending = True
        self.ed.chord(ch)
        if ch.dots and not keys & {"S", 7, 8} and len(self.ed.cells) > before:
            self._word_prompt()                   # a letter was added: speak the top prediction

    def accept(self):
        p, self.prompt = self.prompt, None
        if p["kind"] == "word":
            i = self._word_start()
            self.ed.cells[i:] = self._cells_for(p["text"])
            self.words.learn(p["text"])
            self.ed._space()                      # echo speaks the accepted word: the confirmation
            self.after_word()
        else:
            self.ed.cells[:] = self._cells_for(p["text"]) + [SPACE]
            for w in p["text"].split():
                self.words.learn(w)
            self.ed.show(self.ed.cells, self.ed.text())
            self.host.say(p["text"])

    def after_word(self):
        pass

    def view(self, v):
        v = super().view(v)
        v["prompt"] = self.prompt["text"] if self.prompt else None
        return v

    def tft_idle(self):
        if self.prompt:
            return self.short, ("> " + self.prompt["text"])[:21]
        return super().tft_idle()


# ---- 4. Perkins + phrases: after an accepted word, the phrase that continues the line --------------------

class PerkinsPhrasesApp(PerkinsWordsApp):
    id, name, short = "perkins_phrases", "Perkins with phrases", "Perk+phr"
    serves = "braille"
    variant_of = "perkins"
    about = "after an accepted word, the best phrase that continues the line is spoken"

    def enter(self):
        super().enter()
        from predict import PhrasePredictor
        self.phrases = PhrasePredictor(self.host.phrase_sources())

    def after_word(self):
        c = self.phrases.candidates(self.ed.text())
        if c:
            self._say_prompt("phrase", c[0])


# ---- 5. Talk and Phrases: the library talker under plain names (Home, T-Rex 2026-12-04) --------------------

class TalkApp(TestHardwareApp):
    """Default chording: the word tree (7 categories + Spell it, aac/library/LIBRARY.md), compose, speak.
    Hybrid input (T-Rex 2026-12-10): tap a key = open that category (its words go on the keys); hold keys = a
    chord, a shortcut down several levels at once. Letting go on a word adds it; on a category, opens it. In an
    open category the right thumb SELECTS its own word ("I" under pronouns) and the left thumb goes back up."""
    id, name, short = "talk", "Talk", "Talk"
    serves = "aac"
    variant_of = None
    about = "the word tree on 8 keys: tap to open a category, hold a chord to jump straight to a word, Spell it for the rest"
    hybrid = True

    def enter(self):
        h = self.host
        if h.spec is not h.base:
            h.close_list()
        h.mode = "library"
        h.sel.goto(())

    def tft_idle(self):
        mode, status = super().tft_idle()
        return ("Talk" if mode == "Test HW" else mode), status


class PhrasesApp(TestHardwareApp):
    """Whole sentences, spoken at once: the config's phrase tree (hs10k: general-adult, Core phrases) as the
    open list. Left thumb + 7 closes it to the word tree, as in Talk."""
    id, name, short = "phrases", "Phrases", "Phrases"
    serves = "aac"
    variant_of = None
    about = "whole sentences said at once: one key for “Yes.”, two or three for the rest"
    hybrid = False           # kept as built: a shelf key alone says its head phrase ("Yes.") in one press

    def enter(self):
        h = self.host
        want = h.cfg.get("phrases_tree", "general-adult")
        spec = next((v for v in h.lists.values() if v.get("tree") == want), None)
        if spec is not None:
            h.open_tree(spec)
        h.mode = "library"

    def exit(self):
        super().exit()
        if self.host.spec is not self.host.base:
            self.host.close_list()

    def tft_idle(self):
        mode, status = super().tft_idle()
        return ("Phrases" if mode == "Test HW" else mode), status


# ---- 6. Home: the page the device starts on (T-Rex 2026-12-04, docs/HOME.md) -------------------------------
# One item per finger key; the most used on the strongest fingers (1 4 2 5 3 6 7 8, as PLACE_ORDER). Left thumb
# = back (a page up; on the top page, the app you came from), right thumb = home (the top page; there, read the
# items). Knob press = read every item with its key ("based on the braille": dot numbers); knob turn = step
# through them one at a time. Keys act on release, one key at a time.

NOT_READY = {
    "notes": "Notes is not built yet. It is planned: fast notes in braille or chords, kept on the device.",
    "exchange": ("Exchange is not built yet. It is planned: two people both open Exchange, hear each other's "
                 "names, and both agree; only what you chose to share in Who I am is sent."),
    "keyboard": ("Keyboard layouts are not built yet. Your choice is remembered. To type into a computer on the "
                 "USB cable, turn on Settings, Keyboard."),
}
FINGERS = {1: "left index", 2: "left middle", 3: "left ring", 7: "left little finger",
           4: "right index", 5: "right middle", 6: "right ring", 8: "right little finger",
           "SL": "left thumb", "SR": "right thumb"}


def home_pages():
    """{page: [(key, label, tft, action)]}. action: ("app", id) | ("page", name) | ("not_ready", what) |
    ("settings",) | ("keyboard", layout) | ("keys",)."""
    return {
        "top": [
            (1, "Talk", "Talk", ("app", "talk")),
            (4, "Braille", "Braille", ("page", "braille")),
            (2, "Phrases", "Phrases", ("app", "phrases")),
            (5, "Notes", "Notes", ("not_ready", "notes")),
            (3, "Keyboard", "Keyboard", ("page", "keyboard")),
            (6, "Exchange", "Exchange", ("not_ready", "exchange")),
            (7, "Help", "Help", ("page", "help")),
            (8, "Settings", "Settings", ("settings",)),
        ],
        "braille": [
            (1, "Braille", "Braille", ("app", "perkins")),
            (4, "Braille with word suggestions", "+words", ("app", "perkins_words")),
            (2, "Braille with phrase suggestions", "+phrases", ("app", "perkins_phrases")),
        ],
        "keyboard": [
            (1, "Braille keys, Perkins style", "Perkins", ("keyboard", "perkins")),
            (4, "Chords, the Talk categories", "Chords", ("keyboard", "chords")),
            (2, "Spell it keys", "Spell it", ("keyboard", "spell")),
        ],
        "help": [
            (1, "Tutorial", "Tutorial", ("app", "tutorial")),
            (4, "Which finger is which key", "Keys", ("keys",)),
        ],
    }


class HomeApp(App):
    id, name, short = "home", "Home", "Home"
    listed = remember = False

    def enter(self):
        self.page, self.i = "top", -1                  # -1: the knob's first turn says dot 1
        self.host.mode = "home"
        self._fresh()

    def _fresh(self):
        self.pressed, self.thumbs, self.extra = set(), set(), False

    def items(self):
        return home_pages()[self.page]

    def title(self):
        return "Home" if self.page == "top" else {"braille": "Braille", "keyboard": "Keyboard",
                                                  "help": "Help"}[self.page]

    def spoken_list(self):
        parts = [f"dot {k}, {label}" for k, label, _, _ in sorted(self.items(), key=lambda it: it[0])]
        tail = "Left thumb, back. Right thumb, home." if self.page != "top" else "Left thumb, back."
        return f"{self.title()}. " + ". ".join(parts) + ". " + tail

    def announce(self, first=None):
        """Entering a page: its name, then (visually impaired) every item with its key."""
        h = self.host
        h.status = " ".join(f"{k}:{tft}" for k, _, tft, _ in sorted(self.items(), key=lambda it: it[0]))
        if h.vi:
            h._say_ui((first + ". " if first else "") + self.spoken_list())
        else:
            h._say_ui((first + ". " if first else "") + self.title(), force=False)

    # -- input --
    def key(self, k, pressed, t):
        h = self.host
        if pressed:
            h.interrupt()
            (self.thumbs if k in THUMBS else self.pressed).add(k)
            if len(self.pressed) + len(self.thumbs) > 1:
                self.extra = True
            return
        if h.down:                                    # act when every key is up
            return
        dots, thumbs, extra = self.pressed, self.thumbs, self.extra
        self._fresh()
        if extra:
            h.status = "one key at a time"
            h._say_ui("One key at a time")
            return
        if thumbs == {"SL"}:
            return self.back()
        if thumbs == {"SR"}:
            return self.home()
        if dots:
            self.choose(next(iter(dots)))

    def encoder(self, what, t):
        h = self.host
        if what == "ENC_PRESS":
            h.interrupt()
            h._say_ui(self.spoken_list(), force=True)  # asked for: heard even with voice prompts off
            return True
        items = sorted(self.items(), key=lambda it: it[0])
        self.i = (self.i + (1 if what == "ENC_DOWN" else -1)) % len(items)
        k, label, _, _ = items[self.i]
        h.status = f"dot {k}: {label}"
        h._say_ui(f"dot {k}, {label}", force=True)
        return True

    def back(self):
        h = self.host
        if self.page != "top":
            self.page, self.i = "top", -1
            return self.announce()
        last = getattr(h, "last_app", None)
        if last and last != self.id:
            return h.switch_app(last)
        h._say_ui("Home")

    def home(self):
        if self.page != "top":
            self.page, self.i = "top", -1
            return self.announce()
        self.host._say_ui(self.spoken_list(), force=True)

    def choose(self, k):
        h = self.host
        hit = next((it for it in self.items() if it[0] == k), None)
        if hit is None:
            h.status = f"dot {k}: nothing here"
            return h._say_ui(f"Dot {k}, nothing here")
        _, label, _, act = hit
        if act[0] == "app":
            return h.switch_app(act[1])
        if act[0] == "page":
            self.page, self.i = act[1], -1
            return self.announce()
        if act[0] == "not_ready":
            h.status = f"{label}: not built yet"
            return h._say_ui(NOT_READY[act[1]], force=True)
        if act[0] == "keyboard":
            if h.settings is not None:
                h.settings.set("layout", act[1])
            h.status = f"layout {act[1]}: not built yet"
            return h._say_ui(f"{label}. " + NOT_READY["keyboard"], force=True)
        if act[0] == "settings":
            return h.open_settings()
        if act[0] == "keys":
            h.status = "keys: left 1 2 3 BS, right 4 5 6 EN, thumbs"
            return h._say_ui(". ".join(f"{FINGERS[x]}, {_key_name(x)}" for x in (1, 2, 3, 7, 4, 5, 6, 8))
                             + ". Thumbs: left thumb and right thumb.", force=True)

    def view(self, v):
        v["mode"] = "home"
        v["home"] = {"title": self.title(), "items": {k: label for k, label, _, _ in self.items()},
                     "thumbs": {"SL": "back", "SR": "home"}}
        return v

    def tft_idle(self):
        return self.title()[:10], " ".join(f"{k}{tft[:4]}" for k, _, tft, _ in
                                           sorted(self.items(), key=lambda it: it[0]))[:21]

    def screen(self, f, view):
        """screen.py fields: each item beside its key; thumbs back / home off the top page."""
        top = self.page == "top"
        f.update(ctx="Home" if top else f"Home > {self.title()}", main="Choose with a key" if top else self.title(),
                 keys={k: label for k, label, _, _ in self.items()}, SL="" if top else "back", SR="" if top else "home",
                 hint="knob: read the choices")


# ---- 7. Tutorial: the first thing a new device does (T-Rex 2026-12-04) ------------------------------------
# Teach the ten keys one at a time (a wrong key is named, finger and all, and the step repeats), the knob, the
# voice-prompt choice, then Who I am: a name (Spell it), optional email, about me and share. Ends on Home and
# records tutorial = done, so it runs once; Home > Help > Tutorial runs it again.

KEY_ORDER = (1, 2, 3, 7, 4, 5, 6, 8, "SL", "SR")


KEY_WORDS = {7: "backspace", 8: "enter"}          # the keys are labelled BS and EN, so say that (T-Rex, 2026-12-10)


def _key_name(k):
    return FINGERS[k] if k in THUMBS else KEY_WORDS.get(k, f"dot {k}")


class TutorialApp(App):
    id, name, short = "tutorial", "Tutorial", "Tutorial"
    listed = remember = False

    def enter(self):
        h = self.host
        h.mode = "tutorial"
        self.steps = [("key", k) for k in KEY_ORDER] + [("knob",), ("voice",), ("spell", "name"),
                                                         ("ask", "email"), ("ask", "about"), ("share",)]
        self.n, self.down, self.spelling = 0, set(), False
        self.say("Welcome. This device speaks for you. First, the keys. Rest your fingers on them. "
                 + self.prompt_for(self.steps[0]))

    def say(self, text):
        self.host.status = text if len(text) < 120 else text[:117] + "..."
        self.host._say_ui(text, force=True)           # the tutorial always speaks: it is how it teaches

    def prompt_for(self, step):
        kind = step[0]
        if kind == "key":
            k = step[1]
            return f"Press {_key_name(k)}, your {FINGERS[k]}." if k not in THUMBS else f"Press your {FINGERS[k]}."
        if kind == "knob":
            return ("Now press the knob. Anywhere, pressing the knob opens the menu; on Home it reads the "
                    "choices aloud with their keys.")
        if kind == "voice":
            return ("Voice prompts read everything aloud. To keep them, press left thumb. If you would rather "
                    "read the screen, press right thumb.")
        if kind == "spell":
            return ("Now your name, with Spell it. Tap the key that holds each letter. Hold a key to choose "
                    "one exact letter with the other hand. Right thumb lists words; press a word's key. Left "
                    "thumb when you are done, or now to skip.")
        if kind == "ask":
            what = {"email": "an email address", "about": "a few words about you"}[step[1]]
            return f"Would you like to add {what}? Right thumb, yes. Left thumb, skip."
        if kind == "share":
            return ("Share your name with people you exchange with? Right thumb, yes. Left thumb, no. You can "
                    "change this in Settings, Who I am.")
        return ""

    def next(self, said=""):
        self.n += 1
        while self.n < len(self.steps) and self.steps[self.n][0] == "share" and not self.host.who.get("name"):
            self.n += 1                                # nothing to share without a name
        if self.n >= len(self.steps):
            return self.finish(said)
        step = self.steps[self.n]
        if step[0] == "spell":
            return self.start_spell(step[1], said)
        self.say((said + " " if said else "") + self.prompt_for(step))

    def start_spell(self, field, said=""):
        h = self.host
        self.spelling = True
        h.open_spell(target=field)                     # first: its own short prompt is then replaced, not cut
        h.mode = "spell"
        self.say((said + " " if said else "") + self.prompt_for(("spell", field)))

    def finish(self, said=""):
        h = self.host
        if h.settings is not None:
            h.settings.set("tutorial", "done")
        h.go_home(first=(said + " " if said else "") + "That's the tutorial. You are on Home")

    # -- input --
    def key(self, k, pressed, t):
        h = self.host
        if self.spelling:
            h._spell_events(h.speller.key(k, pressed, t))
            return self._spell_done()
        if pressed:
            self.down.add(k)
            return
        if h.down:
            return
        keys, self.down = self.down, set()
        step = self.steps[self.n]
        kind = step[0]
        if kind == "key":
            want = step[1]
            if keys == {want}:
                return self.next("Good.")
            got = next(iter(keys)) if len(keys) == 1 else None
            miss = (f"That was your {FINGERS[got]}. " if got in THUMBS
                    else f"That was {_key_name(got)}, your {FINGERS[got]}. " if got is not None
                    else "That was more than one key. ")
            return self.say(miss + self.prompt_for(step))
        if kind == "knob":
            return self.say("Press the knob, not a key.")
        thumb = next(iter(keys)) if len(keys) == 1 and keys <= set(THUMBS) else None
        if thumb is None:
            return self.say("Left or right thumb, please. " + self.prompt_for(step))
        if kind == "voice":
            if thumb == "SR" and h.settings is not None:
                h.settings.set("visually_impaired", "off"); h.app.settings_changed()
                return self.next("Voice prompts off: the screen shows them. The knob menu can turn them back on.")
            return self.next("Voice prompts stay on.")
        if kind == "ask":
            if thumb == "SR":
                return self.start_spell(step[1])
            return self.next("Skipped.")
        if kind == "share":
            h.who.set("share", thumb == "SR")
            return self.next("Sharing on." if thumb == "SR" else "Sharing off.")

    def _spell_done(self):
        h = self.host
        if h.speller is None:                          # Spell it ended (left thumb): Who I am saved or unchanged
            self.spelling = False
            h.mode = "tutorial"
            self.next(h.status + ".")

    def tick(self, t):
        h = self.host
        if self.spelling and h.speller is not None:
            h._spell_events(h.speller.tick(t))
            self._spell_done()

    def encoder(self, what, t):
        if self.spelling:
            return False
        if self.steps[self.n][0] == "knob":
            if what == "ENC_PRESS":
                self.next("Good.")
            return True
        if what == "ENC_PRESS":
            self.say(self.prompt_for(self.steps[self.n]))    # the knob repeats the current step
        return True

    def view(self, v):
        if self.spelling:
            return v
        v["mode"] = "tutorial"
        step = self.steps[self.n]
        v["tutorial"] = {"step": self.n + 1, "of": len(self.steps), "text": self.host.status,
                         "want": step[1] if step[0] == "key" else None}
        return v

    def tft_idle(self):
        h = self.host
        if self.spelling and h.speller:
            return h.speller.tft_text()[0], (h._field_text() or h.speller.tft_text()[1])[-21:]
        step = self.steps[self.n]
        if step[0] == "key":
            return "Tutorial", f"press {_key_name(step[1])}"[:21]
        return "Tutorial", {"knob": "press the knob", "voice": "L voice  R screen",
                            "ask": "R yes  L skip", "share": "share? R yes L no"}.get(step[0], "")

    def screen(self, f, view):
        """screen.py fields: the key it wants, lit beside that key; every key labelled with its finger."""
        h = self.host
        step = self.steps[self.n]
        f.update(ctx="Tutorial", hint="")
        if step[0] == "key":
            k = step[1]
            f.update(main=f"Press {_key_name(k)}" if k not in THUMBS else f"Press your {FINGERS[k]}",
                     note=(h.status or "").split(".")[0] if (h.status or "").startswith("That was") else "",
                     keys={x: FINGERS[x].replace("little finger", "little") for x in (1, 2, 3, 7, 4, 5, 6, 8)},
                     SL="L thumb", SR="R thumb", hi={k})
            return
        if self.spelling and h.speller:
            import screen
            screen.spell(f, h, "Tutorial > " + screen.FIELD_NAMES.get(h.spell_target or "name", "your name"))
            return
        f.update(main={"knob": "Press the knob", "voice": "Voice prompts?",
                       "ask": {"email": "Add an email?", "about": "Add about you?"}.get(step[1] if len(step) > 1 else "", "Add this?"),
                       "share": "Share your name?"}.get(step[0], ""),
                 SL={"voice": "keep voice", "ask": "skip", "share": "no"}.get(step[0], ""),
                 SR={"voice": "screen only", "ask": "yes", "share": "yes"}.get(step[0], ""),
                 hint="knob: press" if step[0] == "knob" else "")


# ---- 8. ASL test: words in ASL order, English out (T-Rex 2026-12-04, docs/ASL.md) ---------------------------
# Talk's word tree and keys, but the words are ASL glosses in sign order (TOMORROW STORE I GO). After each word
# the screen shows the English it makes and the likely next signs; the right thumb SPEAKS the English
# ("I will go to the store tomorrow."). Knob turn = hear the next-sign suggestions one by one, knob press = take
# the one just heard (within 5 s; otherwise the press opens the menu as usual).

ASL_PICK_MS = 5000


class AslApp(TalkApp):
    id, name, short = "asl", "ASL test", "ASL"
    serves = "aac"
    variant_of = "talk"
    about = "words picked in ASL order; the English sentence they make is spoken"
    hybrid = False           # the ASL test keeps plain chords (its tests pick category words directly)

    def enter(self):
        super().enter()
        import json as _json
        from asl import Lexicon, NextSign
        h = self.host
        try:
            data = _json.loads((h.libdir / "out" / f"{h.base['tree']}.json").read_text(encoding="utf-8"))
            self.lex = Lexicon.default(data)
        except (OSError, ValueError, KeyError):
            self.lex = Lexicon.default()
        ngrams = ROOT / "aac" / "asl" / "gloss_ngrams.json"
        self.next = NextSign.load(ngrams) if ngrams.exists() else NextSign()
        self.vocab = set(h.tree_words()) | {"?"}
        self.sugg, self.i, self.t_pick = [], -1, None

    def glosses(self, compose=None):
        c = compose or self.host.compose
        return [p.text for p in c.parts]

    def english(self, compose=None):
        from asl import english
        return english(self.glosses(compose), self.lex)

    def render(self, compose):
        return self.english(compose) or None

    def after_add(self):
        g = self.glosses()
        self.sugg, self.i, self.t_pick = self.next.predict(g, 3, self.vocab), -1, None
        e = self.english()
        self.host.status = f"→ {e}" + (f"   next: {' · '.join(self.sugg)}" if self.sugg else "")

    def encoder(self, what, t):
        h = self.host
        if what in ("ENC_UP", "ENC_DOWN"):
            if not self.sugg:
                self.sugg = self.next.predict(self.glosses(), 3, self.vocab)
            if not self.sugg:
                return False
            self.i = (self.i + (1 if what == "ENC_DOWN" else -1)) % len(self.sugg)
            self.t_pick = t
            h.status = f"next sign: {self.sugg[self.i]} (press the knob to take it)"
            h._say_ui(self.sugg[self.i], force=True)
            return True
        if what == "ENC_PRESS" and self.t_pick is not None and t - self.t_pick <= ASL_PICK_MS and self.i >= 0:
            w = self.sugg[self.i]
            h.compose.add(w, "word")
            if h.speech:
                h.interrupt(); h.speech.say(w)
            self.after_add()
            return True
        return False

    def key(self, k, pressed, t):
        self.t_pick = None                            # any key ends a knob pick
        super().key(k, pressed, t)

    def view(self, v):
        v = super().view(v)
        v["asl"] = {"english": self.english(), "next": list(self.sugg)}
        return v

    def tft_idle(self):
        e = self.english()
        return "ASL", (e[-21:] if e else "signs in ASL order")


# ---- 9. Chords (handoff 2026-11-30, Task 2) ------------------------------------------------------------------

class ChordsClassicApp(TestHardwareApp):
    """The library talker as it is (held-sequence selection), without the Test Hardware App's braille mode."""
    id, name, short = "chords_classic", "Chords classic", "Chords"
    serves = "chord"
    variant_of = None
    about = "held key sequences pick from a phrase library, about 400 phrases within three presses"
    group = "Chords"

    def enter(self):
        if self.host.mode != "library":
            self.host.set_mode("library")

    def menu_items(self):
        return [i for i in super().menu_items() if i["tft"] != "Braille"]

    def tft_idle(self):
        return self.short, None


class ChordsOrderedApp(App):
    """A category tree: one finger press per level picks 1 of 8 groups (dot order 1-8); speech names the choices at
    each level and the TFT shows what fits. Trees: aac/library/words_v0.tree and phrases_v0.tree (v0 from the
    findability study, now in AAC-Findability-Vocabulary-Research).

    Thumbs — the handoff's reading of T-Rex ("the top thumb buttons generate and execute the current selection"),
    to be confirmed at the bench before polishing:
      right thumb = EXECUTE: speak the current node and go back to the top; at the top, speak the sentence;
      left thumb  = GENERATE: word tree: add the node to the sentence (spoken so far) and go back to the top;
                    phrase tree: same as the right thumb.
    Up one level = LEFT THUMB + 7 (the talker's own "left thumb + 7" convention). The handoff said plain 7, but
    v0 parents have up to 8 children, so 7 must stay a finger. At the top it removes the last word of the sentence.
    """
    id, name, short = "chords_ordered", "Chords ordered", "Chords ord"
    serves = "chord"
    variant_of = None
    about = "one press per level picks 1 of 8; the device names the choices; thumbs speak or add"
    group = "Chords"
    TREES = (("words", "words_v0.tree", "Words"), ("phrases", "phrases_v0.tree", "Phrases"))

    def enter(self):
        from ordered_tree import load
        self.trees = {k: (load(self.host.libdir / f), title) for k, f, title in self.TREES}
        st = self.host.settings
        self.which = st.chords_tree if st is not None else "words"     # the tree comes back after a reboot (T-Rex 2026-12-01)
        self.node = self.root
        self.sentence = []
        self.down, self.raw = set(), set()
        self.host.mode = "chords"

    def greeting(self):
        from ordered_tree import announce
        return announce(self.node, self.title)          # "Words: people, actions, …" -- the first finger is not blind

    def exit(self):
        self.host.mode = "library"

    @property
    def root(self):
        return self.trees[self.which][0]

    @property
    def title(self):
        return self.trees[self.which][1]

    def _announce(self):
        from ordered_tree import announce
        self.host.prompt(announce(self.node, self.title))

    # -- keys: act on the press (latency rule: the speech is issued inside the key event) --
    def key(self, k, pressed, t):
        if pressed:
            self.host.interrupt()                     # any press stops what is speaking
            self.down.add(k); self.raw.add(k)
            if k in THUMBS:
                return
            if k == 7 and "SL" in self.down:
                return self.up()
            if isinstance(k, int) and 1 <= k <= 8:
                return self.pick(k)
            return
        self.down.discard(k)
        if k in THUMBS and self.raw == {k}:           # a thumb alone, released
            self.generate() if k == "SL" else self.execute()
        if not self.down:
            self.raw = set()

    def pick(self, k):
        kids = self.node.kids
        if k > len(kids):
            self.host.prompt(f"Only {len(kids)} choices" if kids else "No more choices")
            return
        self.node = kids[k - 1]
        self._announce()

    def up(self):
        if self.node.parent is None:
            if self.sentence:
                self.host.prompt(f"Removed {self.sentence.pop()}")
            else:
                self.host.prompt("Empty")
            return
        self.node = self.node.parent
        self._announce()

    def execute(self):
        if self.node.parent is None:                  # nothing selected: the sentence
            if self.sentence:
                self.host.say(" ".join(self.sentence))
                self.host.send(" ".join(self.sentence))
            else:
                self.host.prompt("Empty")
            return
        self.host.say(self.node.text)
        self.host.send(self.node.text)                # the USB keyboard types what the right thumb speaks
        self.node = self.root

    def generate(self):
        if self.which != "words" or self.node.parent is None:
            return self.execute()
        self.sentence.append(self.node.text)
        self.node = self.root
        self.host.prompt(" ".join(self.sentence))     # the sentence so far

    def use(self, which):
        self.which, self.node = which, self.trees[which][0]
        if self.host.settings is not None:
            self.host.settings.set("chords_tree", which)
        self._announce()

    def clear(self):
        self.sentence = []

    def menu_items(self):
        items = [{"label": f"{title} tree", "tft": title, "say": False, "fn": (lambda k=k: self.use(k))}
                 for k, _, title in self.TREES if k != self.which]
        return items + [{"label": "Clear the sentence", "tft": "Clear", "fn": self.clear}]

    def view(self, v):
        v["mode"] = "chords"
        v["chords"] = {"tree": self.title, "path": [n.text for n in self.node.path()],
                       "choices": [k.text for k in self.node.kids], "sentence": " ".join(self.sentence)}
        return v

    def tft_idle(self):
        if self.node.parent is None and self.sentence:
            return self.short, " ".join(self.sentence)[-21:]
        head = self.title if self.node.parent is None else self.node.text
        line = " ".join(f"{i + 1} {k.text}" for i, k in enumerate(self.node.kids)) or "thumb = say"
        return self.short, f"{head}: {line}"[:21]


class PlaceholderApp(App):
    placeholder = True


# ---- 10. Cyberdeck: the conference functions (placeholders) -------------------------------------------------

class NotesApp(PlaceholderApp):
    id, name, short, group = "cyber_notes", "Notes", "Notes", "Cyberdeck"
    serves = "chord"
    variant_of = None
    about = "a notebook typed by chords, for the conference floor"


class ExchangeApp(PlaceholderApp):
    id, name, short, group = "cyber_exchange", "Exchange", "Exchange", "Cyberdeck"
    serves = "chord"
    variant_of = None
    about = "store what you want to share (Who I am) and exchange it with another unit"


USES = {                     # the three uses the applications list is grouped by (T-Rex 2026-12-12); anything else
    "chord": "Chorded input, for demonstration at an event",     # is a variation of one of them, or the device itself
    "braille": "Braille with text to speech, for visually impaired users",
    "aac": "AAC: a voice for people who cannot speak",
}

APPS = {a.id: a for a in (HomeApp, TalkApp, PhrasesApp, AslApp, TestHardwareApp, PerkinsApp, PerkinsWordsApp,
                          PerkinsPhrasesApp, ChordsClassicApp, ChordsOrderedApp, NotesApp, ExchangeApp, TutorialApp)}
# ChordsASLApp (main's placeholder for the gloss-to-sentence app) is gone: AslApp is that app (merge 2026-12-04)
DEFAULT_APP = TestHardwareApp.id
