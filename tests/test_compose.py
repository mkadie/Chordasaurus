import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "compose"))
from blocks import blocks, presses_to_reach, MAX_BLOCKS
from compose import Compose
from lists import UserLists, autocomplete

NAMES = ["Abby", "Alex", "Ben", "Bree", "Carlos", "Chen", "Dana", "Eli", "Fatima",
         "Gus", "Hana", "Ivan", "Jo", "Kai", "Lena", "Maya", "Noor", "Omar", "Priya",
         "Quinn", "Raj", "Sam", "Tara", "Uma", "Vic", "Wen", "Xavi", "Yara", "Zoe"]

def test_blocks_cover_everything_in_order():
    b = blocks(NAMES)
    assert len(b) <= MAX_BLOCKS
    flat = [x for _, _, sub in b for x in sub]
    assert flat == sorted(NAMES, key=str.casefold)

def test_blocks_break_at_letters_and_label_ranges():
    for key, label, sub in blocks(NAMES):
        assert label[:1].casefold() == sub[0][:1].casefold()

def test_small_list_puts_items_on_keys():
    assert [lab for _, lab, _ in blocks(["b", "a"])] == ["a", "b"]

def test_presses():
    assert presses_to_reach(6) == 1 and presses_to_reach(36) == 2 and presses_to_reach(216) == 3

def test_compose_one_part_says():
    c = Compose(); c.add("Hello", "phrase")
    assert c.enter() == ("say", "Hello")

def test_compose_two_parts_offers_choice_and_joins_letters():
    c = Compose(); c.add("I like", "phrase")
    for ch in "cats": c.add(ch, "letter")
    assert c.enter() == ("choose", "I like cats")
    assert c.choose(2) == ("both", "I like cats") and c.parts == []

def test_user_lists_dedupe(tmp_path):
    u = UserLists(tmp_path / "l.json")
    assert u.add("Words", "robot") and not u.add("Words", "Robot")
    assert u.items("Words") == ["robot"]

def test_integrated_autocomplete_raises_user_words():
    base = {"the": 100, "there": 50, "then": 40, "theory": 1}
    assert autocomplete("the", base, integrated=False)[0] == "the"
    assert autocomplete("the", base, {"theory": 3})[0] == "theory"

def test_math_parts_write_symbols_and_speak_words():
    c = Compose()
    c.add("x²", "math", "x squared"); c.add(" + ", "math", "plus")
    c.add("2", "number", "two"); c.add("x", "math", "x")
    assert c.text() == "x² + 2x"
    assert c.spoken() == "x squared plus two x"

def test_suffix_attaches_to_word():
    c = Compose(); c.add("walk"); c.add("ed", "suffix")
    assert c.text() == "walked"

def test_prefix_attaches_to_next_word():
    c = Compose(); c.add("re", "prefix"); c.add("do")
    assert c.text() == "redo"
