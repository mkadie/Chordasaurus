"""Who I am (Settings > Who I am, aac/app/whoami.py): name, email, about me, share switch. No hardware."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aac" / "app"))
from device import Device                                   # noqa: E402
from settings import Settings, FILENAME                     # noqa: E402
from whoami import Profile, FILENAME as WHO_FILE            # noqa: E402
import spell                                                # noqa: E402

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
        self.d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / FILENAME))
        self.t = 1000

    def k(self, key, pressed, dt=80):
        self.t += dt
        self.d.key(key, pressed, self.t); self.d.tick(self.t)

    def tap(self, key):
        self.k(key, True); self.k(key, False, 60)

    def enc(self, what):
        self.t += 50
        self.d.encoder(what, self.t)

    def to_who(self):
        """Encoder: open the menu, Settings, down to Who I am, open it."""
        self.enc("ENC_PRESS")
        while self.d.menu["items"][self.d.menu["i"]]["label"] != "Settings":
            self.enc("ENC_DOWN")
        self.enc("ENC_PRESS")
        while self.d.menu["items"][self.d.menu["i"]]["label"] != "Who I am":
            self.enc("ENC_DOWN")
        self.enc("ENC_PRESS")

    def to_item(self, prefix):
        while not self.d.menu["items"][self.d.menu["i"]]["label"].startswith(prefix):
            self.enc("ENC_DOWN")

    def word(self, w):
        for c in w:
            self.tap(KEY_OF[c])
        self.tap("SR")
        for _ in range(6):                                         # not on this page of 8: the next page
            if w in self.d.speller.cands:
                break
            self.tap("SR")
        self.tap(spell.WORD_KEYS[self.d.speller.cands.index(w)])

    def spelled(self, w):
        """Every letter held and picked: the word as written comes first."""
        for c in w:
            h = KEY_OF[c]
            self.k(h, True); self.t += 400; self.d.tick(self.t)
            k = dict((ch, kk) for kk, ch in self.d.speller.options(self.d.speller.hold))[c]
            self.k(k, True, 40); self.k(k, False, 40); self.k(h, False, 40)
        self.tap("SR"); self.tap(spell.WORD_KEYS[0])

    def symbol(self, ch):
        page = next(i for i, p in enumerate(spell.SYMBOL_PAGES) if ch in p)
        self.k(8, True); self.t += 400; self.d.tick(self.t)        # held: past the fast-typing window
        for _ in range(page):
            self.k("SR", True, 40); self.k("SR", False, 40)
        k = spell.pick_keys(8)[spell.SYMBOL_PAGES[page].index(ch)]
        self.k(k, True, 40); self.k(k, False, 40); self.k(8, False, 40)


def test_file_round_trip_keeps_hand_edits_and_unknown_keys(tmp_path):
    f = tmp_path / WHO_FILE
    f.write_text("# mine\nname = Sam Example\nabout = I build keyboards = fun\nshare = yes\nfavourite = blue\n",
                 encoding="utf-8")
    p = Profile(f)
    assert p.get("name") == "Sam Example" and p.get("about") == "I build keyboards = fun" and p.share
    p.set("email", "sam@example.org")
    again = Profile(f)
    assert again.get("email") == "sam@example.org" and again.extra == {"favourite": "blue"}
    assert again.shared() == {"name": "Sam Example", "email": "sam@example.org", "about": "I build keyboards = fun"}
    p.set("about", "two\nlines")
    assert Profile(f).get("about") == "two lines"                  # one line in the file, always


def test_nothing_is_shared_by_default(tmp_path):
    p = Profile(tmp_path / WHO_FILE)
    p.set("name", "Sam")
    assert not p.share and p.shared() == {}


def test_who_i_am_is_in_settings_and_never_speaks_the_email(tmp_path):
    r = Run(tmp_path)
    r.d.who.set("email", "sam@example.org")
    r.to_who()
    labels = [i["label"] for i in r.d.menu["items"]]
    assert labels[:3] == ["Name, not set", "Email, set", "About me, not set"]
    r.to_item("Email")
    assert all("example" not in s for s in r.d.speech.said)


def test_name_is_spelled_into_the_field_capitalised_and_saved(tmp_path):
    r = Run(tmp_path)
    r.d.compose.add("hello")
    r.to_who(); r.to_item("Name"); r.enc("ENC_PRESS")
    assert r.d.mode == "spell" and r.d.spell_target == "name"
    r.word("good"); r.word("home")
    r.tap("SL")                                                    # nothing typed: done
    assert r.d.who.get("name") == "Good Home" and r.d.mode == "library"
    assert r.d.compose.text() == "hello"                           # the sentence being built is untouched
    assert "Good Home" in (tmp_path / WHO_FILE).read_text(encoding="utf-8")


def test_email_joins_without_spaces_and_teaches_the_word_list_nothing(tmp_path):
    r = Run(tmp_path)
    r.d.open_spell(target="email")
    r.word("home"); r.symbol("@")
    r.tap("SR"); r.tap(spell.WORD_KEYS[0])                         # the "@" as written
    r.word("mail"); r.symbol("."); r.spelled("com")                # "com" is 44th by keys alone
    r.tap("SL")
    assert r.d.who.get("email") == "home@mail.com"
    assert r.d._spelldict.p.uses == {}                             # no use counted, no word added
    assert "home@mail.com" not in " ".join(r.d.speech.said)        # "Email saved", not the address


def test_cancel_or_nothing_typed_leaves_the_field_unchanged(tmp_path):
    r = Run(tmp_path)
    r.d.who.set("name", "Sam")
    r.d.open_spell(target="name")
    r.tap("SL")
    assert r.d.who.get("name") == "Sam" and r.d.speech.said[-1] == "Name unchanged"
    r.d.open_spell(target="name")
    r.word("good")
    r.k("SL", True); r.k("SR", True, 20); r.k("SL", False); r.k("SR", False, 10)
    assert r.d.who.get("name") == "Sam"


def test_share_switch_stays_in_the_menu_and_is_saved(tmp_path):
    r = Run(tmp_path)
    r.to_who(); r.to_item("Share")
    r.enc("ENC_PRESS")
    assert r.d.menu and r.d.menu["items"][r.d.menu["i"]]["label"] == "Share with others, on"
    assert Profile(tmp_path / WHO_FILE).share
    r.enc("ENC_PRESS")
    assert not Profile(tmp_path / WHO_FILE).share


def test_clear_asks_first(tmp_path):
    r = Run(tmp_path)
    r.d.who.set("name", "Sam"); r.d.who.set("share", "on")
    r.to_who(); r.to_item("Clear"); r.enc("ENC_PRESS")
    r.enc("ENC_DOWN"); r.enc("ENC_PRESS")                          # "No, keep them"
    assert r.d.who.get("name") == "Sam"
    r.to_item("Clear"); r.enc("ENC_PRESS"); r.enc("ENC_PRESS")     # "Yes, clear ..."
    assert r.d.who.get("name") == "" and not r.d.who.share
    assert r.d.menu["items"][0]["label"] == "Name, not set"


def test_read_who_i_am_speaks_everything_on_request(tmp_path):
    r = Run(tmp_path)
    r.d.who.set("name", "Sam"); r.d.who.set("email", "sam@example.org")
    r.to_who(); r.to_item("Read"); r.enc("ENC_PRESS")
    assert "sam@example.org" in r.d.speech.said[-1] and "Sharing off" in r.d.speech.said[-1]
