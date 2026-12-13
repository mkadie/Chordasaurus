"""Compact vocabulary source -> .lib outline.

    == Shelf label | say=... | key=N        shelf (depth 1)
    -- Sub label | say=...                  sub-category (depth 2)
    head: leaf, leaf, leaf                  group head (depth 3) + leaves (depth 4)
    head:                                   a head with no leaves, then INDENTED groups
      head: leaf, leaf                      one level deeper: head (depth 4) + leaves (depth 5)

Every group head is itself a word (sayable). Leaves are words; a leaf may
contain spaces ("best friend"). Lines starting with # are comments.
Other fields pass through to the .lib: "== Spell it | key=8 | kind=spell".

Capacity (no-reuse tree, 8 keys): a sub-category holds 6 heads, a depth-3 head
5 children, a depth-4 head 4 leaves. Indented groups are how a full shelf grows
past depth 4 without cutting words.
With "@fill 8" (hs-words, 2026-12-10) every list may hold 8: the extra entries
sit on keys used above them and are reached by opening the list (hybrid input).
"""
import sys, pathlib

def node(word):
    """Affixes: '-ed' is a suffix, 're-' a prefix; written without the hyphen."""
    w = word.strip()
    if w.startswith("-") and len(w) > 1:
        return f"{w} | say=ending {w[1:]} | text={w[1:]} | kind=suffix"
    if w.endswith("-") and len(w) > 1:
        return f"{w} | say=prefix {w[:-1]} | text={w[:-1]} | kind=prefix"
    if w == "'s":
        return "'s | say=ending apostrophe s | text='s | kind=suffix"
    if w == "n't":
        return "n't | say=ending n t | text=n't | kind=suffix"
    return w

def convert(src):
    out = []; outer = False          # outer: the last head had no leaves, so indented groups may follow
    for n, raw in enumerate(pathlib.Path(src).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            out.append(line); outer = False; continue
        if line.startswith("=="):
            out.append(line[2:].strip()); outer = False; continue
        if line.startswith("--"):
            out.append("  " + line[2:].strip()); outer = False; continue
        head, _, leaves = line.partition(":")
        leaves = [x.strip() for x in leaves.split(",") if x.strip()]
        if raw[:1] in (" ", "\t"):                  # indented: a group under the head above
            if not outer:
                raise ValueError(f"{src}:{n}: an indented group needs a head with no leaves above it")
            pad = "      "
        else:
            pad = "    "; outer = not leaves
        out.append(pad + node(head))
        for leaf in leaves:
            out.append(pad + "  " + node(leaf))
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    for src in sys.argv[1:]:
        dst = pathlib.Path(src).with_suffix(".lib")
        dst.write_text(f"# GENERATED from {pathlib.Path(src).name} by compact_to_lib.py — edit the source, not this file\n" + convert(src))
        print(dst)
