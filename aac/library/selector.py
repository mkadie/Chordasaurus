"""Ordered-hold selector — runtime for the library trees (docs/ENCODINGS.md §5).

Runtime-portable logic (CONVENTIONS.md rule): integer key ids, millisecond
timestamps, no threads, no I/O, no dataclasses, no typing — so it can be
copied to CircuitPython (FR-001, RP2350) unchanged. The Linux app runs it
today; an MCU port uses this file as the test oracle (as aac/braille/chord.py).

Gesture
    Press and HOLD dot keys one after another. Each newly pressed key moves to
    the child on that key; keys already held cannot be used again (no reuse).
    Releasing EVERYTHING commits the node reached.

Release window (decision 3 / 4 in ENCODINGS.md, "to measure")
    People release a held chord over tens of ms, often last-pressed first.
    So when the first key comes up, the path is snapshotted; if every key is
    up within `release_ms`, the snapshot commits. If some keys are still held
    when the window closes, the lift was deliberate:
      - lifted keys that are the TAIL of the path step back (undo), one level
        per key;
      - a lifted key in the middle of the path changes nothing (its level
        stays chosen; the key is simply free under the finger again).
    Lift-and-press inside the window = step back, then the new press: this is
    "change my last choice" without starting over.

Rejects
    A key with no child at the current node is a reject: nothing moves, the
    key is ignored until it is released.

Cancel
    `cancel()` (thumb pressed during a sequence) drops the path; nothing is
    committed and further presses are ignored until every key is up.

Menus (hybrid input, T-Rex 2026-12-10)
    `goto(path)` makes a node the BASE: the next chord starts there instead of at the top, keys already used
    above it are free again (each chord is its own gesture), and nothing below the base can be stepped back
    out of by a lift. The host decides what a release means (open a category, add a word); the selector only
    reports the node reached. `goto(())` = back to the top.

Events returned by press/release/tick (list of tuples):
    ("enter",  path)        moved down to path
    ("back",   path)        stepped back to path
    ("reject", key)         key has no child here
    ("commit", path)        selection made (path non-empty)
    ("cancel", None)        sequence abandoned
    ("idle",   None)        all keys up, nothing committed (e.g. after cancel)
"""
DOTS = (1, 2, 3, 4, 5, 6, 7, 8)


class Tree:
    """Node lookup over a build_library.py JSON (`nodes` list)."""

    def __init__(self, nodes, meta=None, name=""):
        self.meta = meta or {}
        self.name = name
        self.nodes = {}
        self.children = {(): {}}
        for n in nodes:
            p = tuple(int(k) for k in n["path"].split("-"))
            self.nodes[p] = n
        for p in self.nodes:
            self.children.setdefault(p, {})
            self.children.setdefault(p[:-1], {})[p[-1]] = p

    def add(self, n):
        """Add one node (a user's placed word, edit mode): n is a node dict with "path" "1-4-2"."""
        p = tuple(int(k) for k in n["path"].split("-"))
        self.nodes[p] = n
        self.children.setdefault(p, {})
        self.children.setdefault(p[:-1], {})[p[-1]] = p

    @classmethod
    def from_json(cls, data, name=""):
        return cls(data["nodes"], data.get("meta", {}), name)

    def child(self, path, key):
        return self.children.get(tuple(path), {}).get(key)

    def node(self, path):
        return self.nodes.get(tuple(path))

    def labels(self, path):
        """Breadcrumb labels along a path."""
        return [self.nodes[tuple(path[:i])]["label"] for i in range(1, len(path) + 1)]

    def menu_prompt(self, path, order=(1, 4, 2, 5, 3, 6, 7, 8)):
        """What opening a list says (hybrid input): "pronouns: I, you, we, ...", the words in key order
        (index fingers first). bin/precache --menus caches exactly these texts."""
        node = self.nodes[tuple(path)]
        kids = sorted(self.children.get(tuple(path), {}).items(),
                      key=lambda kp: order.index(kp[0]) if kp[0] in order else len(order))
        return f"{node.get('say') or node['label']}: " + ", ".join(
            self.nodes[p].get("say") or self.nodes[p]["label"] for _, p in kids)

    def __len__(self):
        return len(self.nodes)


class HeldSelector:
    def __init__(self, tree, release_ms=150):
        self.tree = tree
        self.release_ms = release_ms
        self.base = ()                 # the menu the next chord starts from (goto); () = the top
        self.path = []                 # keys of the node reached, in press order (starts with the base)
        self.held = set()              # dot keys physically down
        self.rejected = set()          # held, but not on the path
        self.cancelled = False
        self._burst_t0 = None          # first release of a release burst
        self._burst_snapshot = ()
        self._burst_lifted = []

    # ---- queries ---------------------------------------------------------
    @property
    def active(self):
        """A chord is in progress (keys held, or a node reached below the base)."""
        return bool(self.held) or len(self.path) > len(self.base)

    def goto(self, path=()):
        """Open a menu: the next chord starts at `path` (a tuple of keys). () = the top."""
        self.base = tuple(path)
        self.path = list(self.base)
        self.rejected, self._burst_t0, self._burst_lifted = set(), None, []

    def free_children(self):
        """{key: child path} reachable from the current node."""
        return dict(self.tree.children.get(tuple(self.path), {}))

    # ---- input -----------------------------------------------------------
    def press(self, key, t):
        ev = self._resolve_burst(t, force=True)
        self.held.add(key)
        if self.cancelled:
            return ev
        if key in self.path[len(self.base):]:      # cannot happen physically; be safe
            return ev
        child = self.tree.child(self.path, key)
        if child is None:
            self.rejected.add(key)
            return ev + [("reject", key)]
        self.path.append(key)
        return ev + [("enter", tuple(self.path))]

    def release(self, key, t):
        ev = self._resolve_burst(t, force=False)   # a stale burst resolves first
        self.held.discard(key)
        if key in self.rejected:
            self.rejected.discard(key)
            return ev + self._maybe_all_up(t)
        if self.cancelled or key not in self.path[len(self.base):]:
            return ev + self._maybe_all_up(t)
        if self._burst_t0 is None:
            self._burst_t0 = t
            self._burst_snapshot = tuple(self.path)
            self._burst_lifted = []
        self._burst_lifted.append(key)
        return ev + self._maybe_all_up(t)

    def tick(self, t):
        """Call regularly (every few ms) so a deliberate lift becomes a step back."""
        return self._resolve_burst(t, force=False)

    def cancel(self):
        had = len(self.path) > len(self.base)
        self.path, self.cancelled = list(self.base), True
        self._burst_t0 = None
        if not self.held:
            self.cancelled = False
        return [("cancel", None)] if had else []

    # ---- internals ---------------------------------------------------------
    def _maybe_all_up(self, t):
        if self.held:
            return []
        if self.cancelled:
            self.cancelled = False
            self._burst_t0 = None
            return [("idle", None)]
        if self._burst_t0 is not None and t - self._burst_t0 <= self.release_ms:
            committed = self._burst_snapshot
        else:
            committed = tuple(self.path)
        self.path, self._burst_t0, self._burst_lifted = list(self.base), None, []
        return [("commit", committed)] if len(committed) > len(self.base) else [("idle", None)]

    def _resolve_burst(self, t, force):
        if self._burst_t0 is None:
            return []
        if not force and t - self._burst_t0 <= self.release_ms:
            return []
        lifted = set(self._burst_lifted)
        self._burst_t0, self._burst_lifted = None, []
        before = len(self.path)
        while len(self.path) > len(self.base) and self.path[-1] in lifted:   # only a lifted TAIL steps back
            self.path.pop()
        return [("back", tuple(self.path))] if len(self.path) != before else []
