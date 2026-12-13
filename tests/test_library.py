"""Library trees: build cleanly, never reuse a key, stay stable when they grow."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "library"))
import build_library as bl

LIB = pathlib.Path(__file__).parent.parent / "aac" / "library"

def built(name, tmp_path):
    return bl.build(LIB / name, tmp_path)

def test_profiles_build_without_errors(tmp_path):
    for name in ("general-adult.lib", "event-au2027.lib"):
        _, nodes, errors, _ = built(name, tmp_path)
        assert not errors and nodes

def test_no_key_reused_and_paths_unique(tmp_path):
    _, nodes, _, _ = built("event-au2027.lib", tmp_path)
    paths = [n["path"] for n in nodes]
    assert len(paths) == len(set(paths))
    for p in paths:
        keys = p.split("-")
        assert len(keys) == len(set(keys))

def test_lehmer_unique_within_depth(tmp_path):
    _, nodes, _, _ = built("event-au2027.lib", tmp_path)
    seen = {(n["depth"], n["lehmer"]) for n in nodes}
    assert len(seen) == len(nodes)

def test_appending_a_child_moves_nothing(tmp_path):
    a = tmp_path / "a.lib"; b = tmp_path / "b.lib"
    base = "Yes | key=1\n  Okay\n  Sure\nNo | key=4\n  Stop\n"
    a.write_text(base); b.write_text(base.replace("  Sure\n", "  Sure\n  Fine\n"))
    na = {n["say"]: n["path"] for n in bl.build(a, tmp_path / "oa")[1]}
    nb = {n["say"]: n["path"] for n in bl.build(b, tmp_path / "ob")[1]}
    assert all(nb[s] == p for s, p in na.items())

def test_capacity_numbers():
    assert bl.capacity(3) == 400 and bl.capacity(5) == 8800 and bl.capacity(7) == 69280
