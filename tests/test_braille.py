"""Braille engine: chord resolution and UEB back-translation round trips."""
import pathlib, sys
import pytest
louis = pytest.importorskip("louis")
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "braille"))
from chord import ChordResolver, Chord
from engine import BrailleEditor, TABLES

def ch(*keys):
    return Chord(frozenset(keys), 0, 50)

def cell_chord(c):
    m = ord(c) - 0x2800
    return ch(*[d for d in range(1, 7) if m & (1 << (d - 1))])

def type_text(ed, text, grade=2):
    """Translate text forward, then type it cell by cell as chords."""
    braille = louis.translateString(TABLES[grade], text)
    for c in braille:
        ed.chord(ch("S") if c == "\u2800" else cell_chord(c))

def make(grade=2):
    said = []
    return BrailleEditor(speak=said.append, grade=grade), said

def test_rollover_is_one_chord():
    r = ChordResolver()
    assert r.event(1, True, 0) is None
    assert r.event(2, True, 10) is None
    assert r.event(1, False, 40) is None
    assert r.event(4, True, 45) is None
    assert r.event(2, False, 60) is None
    c = r.event(4, False, 80)
    assert c.keys == {1, 2, 4} and c.t_first == 0 and c.t_last == 80

@pytest.mark.parametrize("text", [
    "The cat sat.", "The knowledge of 12 people", "HELLO THERE friend",
    "Where is the quiet room?", "I'll be there at 3:30.",
])
def test_grade2_round_trip(text):
    ed, said = make()
    type_text(ed, text)
    assert ed.chord(ch(8)) == text
    assert said[-1] == text

def test_grade1_round_trip():
    ed, _ = make(grade=1)
    type_text(ed, "the cat", grade=1)
    assert ed.chord(ch(8)) == "the cat"

def test_word_echo_speaks_each_word():
    ed, said = make()
    type_text(ed, "the cat ")
    assert said == ["the", "cat"]

def test_backspace_removes_last_cell():
    ed, _ = make()
    type_text(ed, "cat")
    ed.chord(ch(7))
    assert ed.text() == "ca"

def test_commands():
    ed, said = make()
    type_text(ed, "hello")
    assert ed.chord(ch("S", 1, 2, 3)) == "read_line" and said[-1] == "hello"
    assert ed.chord(ch("S", 1, 2, 4, 5)) == "toggle_grade" and ed.grade == 1
    assert ed.chord(ch("S", 1, 4)) == "clear" and ed.cells == []

def test_dots_with_pinky_rejected():
    effects = []
    ed = BrailleEditor(speak=lambda t: None, haptic=effects.append)
    ed.chord(ch(1, 7))
    assert effects == ["reject"] and ed.cells == []
