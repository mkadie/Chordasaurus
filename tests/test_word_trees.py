"""Settings > Word tree: the base word tree can be swapped for one of the config's word_trees, and the choice is
remembered (config_chord.txt words =). T-Rex 2026-12-04: the re-homed research tree "as alternate menu choice".
No hardware. The stand-in alternate is the math tree, so the test does not depend on the research trees."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aac" / "app"))
from device import Device                                       # noqa: E402
from settings import Settings                                   # noqa: E402

CFG = json.loads((ROOT / "aac" / "app" / "configs" / "hs10k.json").read_text())


class Rec:
    def __init__(self):
        self.said = []

    def say(self, t):
        self.said.append(t)

    def stop(self):
        pass


def cfg():
    c = dict(CFG)
    c["word_trees"] = [{"tree": "math", "title": "Math as a stand-in"}, {"tree": "no-such-tree", "title": "missing"}]
    return c


def test_only_built_trees_are_offered_and_the_default_comes_first(tmp_path):
    d = Device(cfg(), speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / "s.txt"))
    assert [t["tree"] for t in d.word_trees()] == [CFG["base"]["tree"], "math"]
    assert any(i["label"].startswith("Word tree, ") for i in d._settings_items())


def test_no_alternates_no_menu_item(tmp_path):
    c = {k: v for k, v in CFG.items() if k != "word_trees"}
    d = Device(c, speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / "s.txt"))
    assert not any(i["label"].startswith("Word tree") for i in d._settings_items())


def test_switching_is_used_at_once_and_remembered_after_a_restart(tmp_path):
    st = Settings(tmp_path / "s.txt")
    d = Device(cfg(), speech=Rec(), data_dir=tmp_path, log=False, settings=st)
    d._next_word_tree()
    assert d.base["tree"] == "math" and d.spec is d.base and d.sel.tree is d._tree("math")
    assert Settings(tmp_path / "s.txt").words == "math"
    d2 = Device(cfg(), speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / "s.txt"))
    assert d2.base["tree"] == "math" and d2.sel.tree is d2._tree("math")
    d2._next_word_tree()                                          # round the list: back to the default
    assert d2.base["tree"] == CFG["base"]["tree"] and Settings(tmp_path / "s.txt").words == ""


def test_a_remembered_tree_the_config_no_longer_lists_falls_back(tmp_path):
    (tmp_path / "s.txt").write_text("words = gone-tree\n")
    d = Device(cfg(), speech=Rec(), data_dir=tmp_path, log=False, settings=Settings(tmp_path / "s.txt"))
    assert d.base["tree"] == CFG["base"]["tree"]


def test_every_tree_the_config_offers_is_built():
    """a config that names a tree whose out/<tree>.json is missing would silently offer one fewer choice"""
    lib = ROOT / "aac" / "library" / "out"
    assert [w["tree"] for w in CFG.get("word_trees", []) if not (lib / f"{w['tree']}.json").exists()] == []
