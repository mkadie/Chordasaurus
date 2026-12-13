"""Ordered-hold selector: commit on release, release window, step back, rejects, cancel."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "library"))
from selector import Tree, HeldSelector

OUT = pathlib.Path(__file__).parent.parent / "aac" / "library" / "out"


def tree():
    # 1 -> {1-4, 1-2 -> {1-2-4}}, 4
    nodes = [{"path": p, "label": p, "say": p} for p in ("1", "1-4", "1-2", "1-2-4", "4")]
    return Tree(nodes)


def kinds(ev):
    return [e[0] for e in ev]


def test_single_press_commits_head():
    s = HeldSelector(tree())
    assert s.press(1, 0) == [("enter", (1,))]
    assert s.release(1, 200) == [("commit", (1,))]
    assert not s.active


def test_held_sequence_commits_deepest_with_lifo_release():
    s = HeldSelector(tree(), release_ms=150)
    s.press(1, 0); s.press(2, 100); s.press(4, 200)
    ev = s.release(4, 400) + s.release(2, 430) + s.release(1, 470)   # last-pressed lifts first
    assert ev == [("commit", (1, 2, 4))]


def test_deliberate_lift_of_last_key_steps_back():
    s = HeldSelector(tree(), release_ms=150)
    s.press(1, 0); s.press(2, 100); s.press(4, 200)
    s.release(4, 400)
    assert s.tick(500) == []                       # still inside the window
    assert s.tick(551) == [("back", (1, 2))]
    assert s.release(2, 900) + s.release(1, 920) == [("commit", (1, 2))]


def test_lift_and_press_changes_last_choice():
    s = HeldSelector(tree(), release_ms=150)
    s.press(1, 0); s.press(2, 100)
    s.release(2, 300)
    assert s.press(4, 320) == [("back", (1,)), ("enter", (1, 4))]
    assert s.release(4, 600) + s.release(1, 610) == [("commit", (1, 4))]


def test_stale_lift_resolves_without_ticks():
    s = HeldSelector(tree(), release_ms=150)
    s.press(1, 0); s.press(2, 100); s.press(4, 200)
    s.release(4, 300)                              # no tick() calls at all
    ev = s.release(2, 900) + s.release(1, 920)
    assert ev == [("back", (1, 2)), ("commit", (1, 2))]


def test_middle_key_lift_keeps_path():
    s = HeldSelector(tree(), release_ms=150)
    s.press(1, 0); s.press(2, 100); s.press(4, 200)
    s.release(2, 300)
    assert s.tick(600) == []
    assert s.path == [1, 2, 4]
    assert s.release(4, 900) + s.release(1, 910) == [("commit", (1, 2, 4))]


def test_reject_has_no_effect():
    s = HeldSelector(tree())
    s.press(1, 0)
    assert s.press(5, 50) == [("reject", 5)]
    assert s.release(5, 300) == []
    assert s.release(1, 500) == [("commit", (1,))]


def test_cancel_commits_nothing_and_ignores_until_all_up():
    s = HeldSelector(tree())
    s.press(1, 0); s.press(2, 50)
    assert s.cancel() == [("cancel", None)]
    assert s.press(4, 60) == []
    assert s.release(4, 70) + s.release(2, 80) + s.release(1, 90) == [("idle", None)]
    assert s.press(4, 200) == [("enter", (4,))]


def test_every_built_tree_is_walkable():
    for f in OUT.glob("*.json"):
        t = Tree.from_json(json.loads(f.read_text()), f.stem)
        for path in t.nodes:
            s = HeldSelector(t)
            if len(set(path)) < len(path):            # a menu word (@fill 8): open its list, then press its key
                s.goto(path[:-1])
                assert s.press(path[-1], 0)[-1] == ("enter", path)
                assert s.release(path[-1], 50) == [("commit", path)], (f.name, path)
                continue
            for i, k in enumerate(path):
                assert s.press(k, i * 100)[-1] == ("enter", path[: i + 1])
            ev = []
            for i, k in enumerate(reversed(path)):
                ev += s.release(k, 10_000 + i * 10)
            assert ev == [("commit", path)], (f.name, path)
