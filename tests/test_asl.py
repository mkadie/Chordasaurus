"""ASL test app and its engine (aac/asl/asl.py, apps.AslApp; T-Rex 2026-12-04, docs/ASL.md). No hardware.
The expected sentences are the rules' own targets, written by hand; they are not a claim about ASL."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aac" / "app"))
sys.path.insert(0, str(ROOT / "aac" / "asl"))
from device import Device                                       # noqa: E402
from asl import english, NextSign, Lexicon                      # noqa: E402

CFG = json.loads((ROOT / "aac" / "app" / "configs" / "hs10k.json").read_text())

CASES = [
    ("tomorrow store i go", "I will go to the store tomorrow."),
    ("booth where", "Where is the booth?"),
    ("i finish eat", "I ate."),
    ("i tired", "I am tired."),
    ("you want coffee ?", "Do you want coffee?"),
    ("help me", "Help me."),
    ("i not understand", "I don't understand."),
    ("your name what", "What is your name?"),
    ("yesterday i see demo", "I saw the demo yesterday."),
    ("he like pizza", "He likes pizza."),
    ("i need charge phone", "I need to charge the phone."),
    ("i can not come", "I can't come."),
    ("who teach math", "Who teaches math?"),
    ("thank you", "Thank you."),
    ("presentation start when", "When does the presentation start?"),
    ("she not finish homework", "She didn't finish homework."),
    ("store go i", "I go to the store."),
    ("coffee want", "I want coffee."),
    ("you from where", "Where are you from?"),
    ("her name what", "What is her name?"),
    ("my phone die", "My phone dies."),
    ("mom pick me up after school", "Mom picks me up after school."),
]


def test_rules_turn_asl_order_into_english():
    bad = [(g, english(g.split()), want) for g, want in CASES if english(g.split()) != want]
    assert not bad, bad


def test_next_sign_learns_from_sequences():
    ns = NextSign.train([["booth", "where"], ["bathroom", "where"], ["booth", "where"], ["i", "go"]])
    assert ns.predict(["booth"])[0] == "where"
    assert ns.predict([], 2)                                     # a start-of-sentence guess exists


def test_lexicon_from_the_word_tree_tags_actions_as_verbs():
    data = json.loads((ROOT / "aac" / "library" / "out" / "hs-words.json").read_text(encoding="utf-8"))
    lex = Lexicon.from_tree_json(data)
    assert lex.tag("eat") == "verb" and lex.tag("pizza") == "noun"


class Rec:
    def __init__(self):
        self.said = []

    def say(self, t):
        self.said.append(t)

    def stop(self):
        pass


def pick(d, word, t):
    """Hold the keys of a word's path in the base tree in order, then release them all: the word is chosen."""
    tree = d._tree(d.base["tree"])
    path = next(p for p, n in sorted(tree.nodes.items(), key=lambda x: len(x[0]))
                if (n.get("text") or "").lower() == word)
    for k in path:
        t += 80; d.key(k, True, t); d.tick(t)
    for k in path:
        t += 20; d.key(k, False, t); d.tick(t)
    t += 400; d.tick(t)
    return t


def test_asl_app_speaks_the_english_for_glosses_picked_from_the_tree(tmp_path):
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False)
    d.switch_app("asl")
    t = 1000
    for w in ("i", "tired"):
        t = pick(d, w, t)
    assert [p.text.lower() for p in d.compose.parts] == ["i", "tired"]
    assert d.status.startswith("→ I am tired.")
    d.key("SR", True, t + 50); d.key("SR", False, t + 120)
    assert d.speech.said[-1] == "I am tired." and not d.compose.parts


def test_knob_turn_hears_a_next_sign_and_press_takes_it(tmp_path):
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False)
    d.switch_app("asl")
    d.app.next = NextSign.train([["i", "tired"]] * 3)
    t = pick(d, "i", 1000)
    d.encoder("ENC_DOWN", t + 10)
    assert d.speech.said[-1] == "tired" and d.menu is None
    d.encoder("ENC_PRESS", t + 20)
    assert [p.text.lower() for p in d.compose.parts] == ["i", "tired"] and d.menu is None
    d.encoder("ENC_PRESS", t + 30_000)                            # no pick pending: the menu opens as usual
    assert d.menu is not None


def test_asl_test_is_in_the_apps_menu(tmp_path):
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False)
    assert any(i["label"].startswith("ASL test") for i in d._apps_items())
