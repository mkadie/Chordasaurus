"""Build a no-reuse ("library") phrase tree from an outline file.

Outline format (one node per line, two-space indent per level):

    label | say=Spoken text. | icon=keyword | key=5

  label  shown on screen as the group description (required)
  say    what is spoken on commit; defaults to the label
  icon   symbol keyword (OpenMoji / Mulberry name, resolved later)
  text   written form added to the compose buffer (e.g. "×"); defaults to say.
         Wrap in double quotes to keep spaces: text=" + ". Escape a literal pipe as \\|.
  kind   compose part kind (word, phrase, math, suffix, prefix); profile default if empty
  key    pin this node to a key (1-8); otherwise assigned automatically

Keys are Perkins dot numbers: 1 2 3 = left index/middle/ring, 4 5 6 = right
index/middle/ring, 7 = left pinky, 8 = right pinky. Thumbs are not part of the
tree; a thumb pressed FIRST selects another shelf set (see LIBRARY.md).

Automatic key assignment: authors list children most-used first; each gets the
next-best free key. "Best" = strongest finger first (index, middle, ring,
pinky), and at equal strength the hand opposite the previous key (hand
alternation). Appending children later never moves existing paths, so a small
tier grows into a larger one without breaking learned motor patterns.

Menus (`@fill 8`, T-Rex 2026-12-10, hybrid input): a chord cannot reuse a held key,
so a node at depth d has only 8 - d free keys. With `@fill 8` in the outline, the
children past the free keys take the keys used ABOVE them (same priority order).
Those nodes are "menu" nodes: reached by opening the parent (a tap) and pressing
the key, not by one chord. The free keys are always used first, so every node that
a chord reached before still sits on the same path.
"""
import json, csv, sys, math, pathlib, re
from dataclasses import dataclass, field

KEYS = [1, 2, 3, 4, 5, 6, 7, 8]
HAND = {1: "L", 2: "L", 3: "L", 7: "L", 4: "R", 5: "R", 6: "R", 8: "R"}
STRENGTH = {1: 0, 4: 0, 2: 1, 5: 1, 3: 2, 6: 2, 7: 3, 8: 3}

@dataclass
class Node:
    label: str
    say: str = ""
    icon: str = ""
    text: str | None = None # written form for the compose buffer; defaults to say
    kind: str = ""          # compose part kind: word, phrase, math, suffix, prefix…
    key: int | None = None
    children: list = field(default_factory=list)
    line: int = 0

def key_priority(used, last):
    free = [k for k in KEYS if k not in used]
    other = None if last is None else ("R" if HAND[last] == "L" else "L")
    return sorted(free, key=lambda k: (STRENGTH[k], 0 if HAND[k] == other or other is None else 1, k))

def expand(path):
    """Inline '@include file' lines (relative to the including file)."""
    out = []
    for raw in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if raw.startswith("@include "):
            out += expand(pathlib.Path(path).parent / raw.split(None, 1)[1].strip())
        else:
            out.append(raw)
    return out

def parse(path):
    root = Node("ROOT"); stack = [(-1, root)]; meta = {}
    for n, raw in enumerate(expand(path), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("@"):
            k, _, v = raw[1:].partition(" "); meta[k] = v.strip(); continue
        indent = len(raw) - len(raw.lstrip(" "))
        if indent % 2:
            raise ValueError(f"{path}:{n}: indent must be a multiple of 2")
        level = indent // 2
        parts = [p.strip().replace("\\|", "|") for p in re.split(r"(?<!\\)\|", raw.strip())]
        node = Node(parts[0], line=n)
        for p in parts[1:]:
            k, _, v = p.partition("=")
            k = k.strip()
            if k == "say": node.say = v.strip()
            elif k == "icon": node.icon = v.strip()
            elif k == "text":
                v = v.strip()
                node.text = v[1:-1] if len(v) >= 2 and v[0] == v[-1] == '"' else v
            elif k == "key": node.key = int(v)
            elif k == "kind": node.kind = v.strip()
            else: raise ValueError(f"{path}:{n}: unknown field '{k}'")
        node.say = node.say or node.label
        node.text = node.say if node.text is None else node.text
        while stack[-1][0] >= level:
            stack.pop()
        if level != stack[-1][0] + 1:
            raise ValueError(f"{path}:{n}: indent jumps a level")
        stack[-1][1].children.append(node); stack.append((level, node))
    return meta, root

def assign(node, used=(), last=None, path=(), out=None, errors=None, fill=False):
    out = [] if out is None else out; errors = [] if errors is None else errors
    free = key_priority(used, last)
    if fill:                                   # menus: then the keys used above, strongest first
        free = free + sorted(set(used), key=lambda k: (STRENGTH[k], k))
    if len(node.children) > len(free):
        errors.append(f"line {node.line}: '{node.label}' has {len(node.children)} children, only {len(free)} keys free")
        return out, errors
    pinned = {c.key for c in node.children if c.key}
    for c in node.children:
        if c.key and c.key not in free:
            errors.append(f"line {c.line}: key {c.key} not free under '{node.label}'")
    pool = [k for k in free if k not in pinned]
    for c in node.children:
        k = c.key if c.key else pool.pop(0)
        p = path + (k,)
        menu = len(set(p)) < len(p)            # a key reused: reached through the menu, not by one chord
        out.append({"path": "-".join(map(str, p)), "depth": len(p), "label": c.label,
                    "say": c.say, "text": c.text, "kind": c.kind, "icon": c.icon,
                    "lehmer": None if menu else lehmer(p), "line": c.line, "menu": int(menu)})
        assign(c, used + (k,), k, p, out, errors, fill)
    return out, errors

def lehmer(path):
    """Unique integer for a no-reuse key path (factorial number system, by depth)."""
    remaining = KEYS[:]; idx = 0
    for k in path:
        i = remaining.index(k); idx = idx * len(remaining) + i; remaining.pop(i)
    return idx

def capacity(depth):
    return sum(math.perm(8, k) for k in range(1, depth + 1))

def build(src, outdir):
    meta, root = parse(src)
    nodes, errors = assign(root, fill=str(meta.get("fill", "")).strip() == "8")
    for n in nodes:
        n["kind"] = n["kind"] or meta.get("kind", "")
    labels = {}
    for n in nodes:
        labels.setdefault(n["say"], []).append(n["path"])
    dups = {s: p for s, p in labels.items() if len(p) > 1}
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    stem = pathlib.Path(src).stem
    (outdir / f"{stem}.json").write_text(json.dumps({"meta": meta, "nodes": nodes}, indent=1, ensure_ascii=False))
    with open(outdir / f"{stem}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["path", "depth", "label", "say", "text", "kind", "icon", "lehmer", "line", "menu"]); w.writeheader(); w.writerows(nodes)
    by_depth = {}
    for n in nodes: by_depth[n["depth"]] = by_depth.get(n["depth"], 0) + 1
    lines = [f"# {meta.get('title', stem)}", "", f"Profile: {meta.get('profile','')}  ", f"Nodes: {len(nodes)}", "",
             "| depth | nodes | capacity at this depth |", "|---|---|---|"]
    for d in sorted(by_depth): lines.append(f"| {d} | {by_depth[d]} | {math.perm(8, d)} |")
    lines += ["", "| keys | screen label | spoken |", "|---|---|---|"]
    for n in nodes: lines.append(f"| {n['path']} | {'  ' * (n['depth']-1)}{n['label']} | {n['say']} |")
    (outdir / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return meta, nodes, errors, dups

if __name__ == "__main__":
    ok = True
    for src in sys.argv[1:]:
        meta, nodes, errors, dups = build(src, pathlib.Path(src).parent / "out")
        print(f"{src}: {len(nodes)} nodes")
        for e in errors: print("  ERROR", e); ok = False
        for s, p in dups.items(): print(f"  dup spoken text '{s}' at {p}")
    sys.exit(0 if ok else 1)
