"""The indented .tree files for the Chords ordered app (aac/library/words_v0.tree, phrases_v0.tree: v0 of the
findability study, 2026-11-30; now in AAC-Findability-Vocabulary-Research). Stdlib only, no hardware.

Format: one node per line, two spaces of indent per level, `#` lines are comments. A node's children are the
lines one level under it, in button order: child 1 = dot 1 ... child 8 = dot 8 (the 8 fingers in dot order).
Every node is itself a word or phrase: stopping at any level and pressing a thumb says it."""
import pathlib


class Node:
    def __init__(self, text, parent=None):
        self.text, self.parent, self.kids = text, parent, []

    def path(self):
        """The nodes from the first level down to this one (empty for the root)."""
        n, out = self, []
        while n.parent is not None:
            out.append(n); n = n.parent
        return out[::-1]

    def buttons(self):
        """The finger presses (1-8) that reach this node from the top."""
        return [p.parent.kids.index(p) + 1 for p in self.path()]

    def walk(self):
        for k in self.kids:
            yield k
            yield from k.walk()


def load(path):
    root, stack = Node("(root)"), []
    for ln in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        d = (len(ln) - len(ln.lstrip())) // 2
        stack = stack[:d]
        parent = stack[-1] if stack else root
        n = Node(ln.strip(), parent); parent.kids.append(n); stack.append(n)
    return root


def announce(node, title):
    """What the app says on arriving at a node: the node (the tree's name at the top), then its choices in
    button order. A leaf is just itself."""
    name = title if node.parent is None else node.text
    return f"{name}: " + ", ".join(k.text for k in node.kids) if node.kids else name


def prompt_texts(root, title):
    """Every text the app can speak from this tree (for bin/precache --ordered)."""
    out = [announce(root, title)]
    for n in root.walk():
        out += [announce(n, title), n.text]
    return list(dict.fromkeys(out))
