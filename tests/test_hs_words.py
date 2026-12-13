"""The high-school word tree (aac/library/hs-words.vocab): 7 categories + Spell it. No hardware."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB = ROOT / "aac" / "library"
sys.path.insert(0, str(LIB))
sys.path.insert(0, str(ROOT / "aac" / "app"))
import build_library as bl          # noqa: E402
import compact_to_lib               # noqa: E402

TOP = {1: "People", 4: "Actions", 2: "Describing", 5: "Little words", 3: "Needs",
       6: "Things, places and time", 7: "My topics", 8: "Spell it"}


def nodes(tmp_path):
    _, ns, errors, dups = bl.build(LIB / "hs-words.lib", tmp_path)
    assert not errors and not dups, (errors, dups)
    return ns


def test_top_level_is_seven_categories_and_spell_it(tmp_path):
    ns = nodes(tmp_path)
    assert {int(n["path"]): n["label"] for n in ns if n["depth"] == 1} == TOP
    spell = next(n for n in ns if n["path"] == "8")
    assert spell["kind"] == "spell" and not any(n["path"].startswith("8-") for n in ns)


def test_chord_paths_never_reuse_a_key_and_menus_fill_free_keys_first(tmp_path):
    """@fill 8 (T-Rex 2026-12-10, hybrid input): a list may use all 8 keys; the keys used above it come last and
    those words are "menu" words (open the list, then press). No deeper than 5."""
    ns = nodes(tmp_path)
    kids = {}
    for n in ns:
        keys = n["path"].split("-")
        assert n["depth"] <= 5 and n["menu"] == int(len(keys) != len(set(keys))), n
        kids.setdefault(tuple(keys[:-1]), []).append(n)
    for parent, cs in kids.items():                 # keys used above the list come last
        reused = [c["path"].split("-")[-1] in parent for c in cs]
        assert len(cs) <= 8 and reused == sorted(reused), parent


def test_lists_are_fuller(tmp_path):
    """"I went to pronouns and there was only one option" / "a lot of trees ... not enough words" (2026-12-10)."""
    ns = nodes(tmp_path)
    say = {n["say"]: n["path"] for n in ns}
    assert len(ns) >= 2700
    assert len([n for n in ns if n["path"].startswith("1-4-") and n["depth"] == 3]) == 8     # pronouns
    assert say["each other"] == "1-4-1" and say["I'll"].startswith("1-4-2-")


def test_learned_core_paths_did_not_move(tmp_path):
    say = {n["say"]: n["path"] for n in nodes(tmp_path)}
    assert say["I"] == "1-4-2" and say["want"] == "4-2-1" and say["pizza"] == "6-1-5-4"
    assert say["the"] == "5-1-4" and say["good"] == "2-4-1" and say["confused"] == "2-5-7"
    old = json.loads((ROOT / "tests" / "data" / "hs-words-paths-1843.json").read_text(encoding="utf-8"))
    assert len(old) == 1843 and all(say[w] == p for w, p in old.items())     # 2026-12-10 fill moved none


def test_generated_files_match_the_source(tmp_path):
    """hs-words.lib and out/hs-words.json are generated: a source edit without a rebuild fails here."""
    lib = (LIB / "hs-words.lib").read_text(encoding="utf-8")
    assert lib.split("\n", 1)[1] == compact_to_lib.convert(LIB / "hs-words.vocab")
    built = json.loads((LIB / "out" / "hs-words.json").read_text(encoding="utf-8"))["nodes"]
    assert [(n["path"], n["say"], n["kind"]) for n in built] == [(n["path"], n["say"], n["kind"]) for n in nodes(tmp_path)]


def test_key_8_alone_on_the_word_tree_opens_spell_it(tmp_path):
    from device import Device
    cfg = json.loads((ROOT / "aac" / "app" / "configs" / "hs10k.json").read_text())
    d = Device(cfg, speech=None, data_dir=tmp_path, log=False)
    d.key(8, True, 1000); d.key(8, False, 1100); d.tick(1400)
    assert d.mode == "spell"
