"""What the TFT shows: where you are, what you have, what each key does (T-Rex 2026-12-10: "get rid of the
functional / device information / debugging information on the screen and try to put more information about what
is happening, what the keys do, current selection / context").

    f = fields(device)          # {"ctx", "main", "note", "keys": {1..8: label}, "SL", "SR", "hint", "hi"}
    items = layout(f)           # [(x, y, scale, colour, text)] for a 240x320 portrait panel (128x160 also works)
    encode(items)               # the firmware's "screen" command (0.4.0): x\\x1fy\\x1fs\\x1fc\\x1ftext, joined by \\x1e

The panel sits between the two key columns (tft_layout.py, docs/SPELL.md "Screen"), so each key's meaning is drawn
BESIDE that key: left keys 1 2 3 BS down the left edge, right keys 4 5 6 EN down the right edge, the thumbs' line at
the USB end (handheld grip: thumbs on top, fingers round the back). No firmware, Bridge or panel details here:
those were the old screen's debug lines; they stay in the logs (`app logs`, `bin/boardcheck`).
Stdlib only; render_png (Pillow) is for previews on a dev machine.
"""
LEFT, RIGHT = (1, 2, 3, 7), (4, 5, 6, 8)
KEY_TAG = {1: "1", 2: "2", 3: "3", 7: "BS", 4: "4", 5: "5", 6: "6", 8: "EN"}
SEP = "\x1f"
FIELDS = ("ctx", "main", "note", "SL", "SR", "hint") + tuple(f"k{k}" for k in (1, 2, 3, 7, 4, 5, 6, 8)) + ("hi",)
MAX_PAYLOAD = 900                                      # the MCU's RPC decoder holds 1024 bytes per message


def _ascii(s):
    """The firmware font is 5x7 ASCII: map the few non-ASCII marks we use, drop the rest."""
    s = (s or "").replace("›", ">").replace("‹", "<").replace("…", "...").replace("“", '"').replace("”", '"')
    s = s.replace("’", "'").replace("—", "-").replace("–", "-")
    return "".join(c for c in s if 32 <= ord(c) < 127)


def _tree_keys(view):
    return {k: (n or {}).get("label", "") for k, n in view.get("children", {}).items() if k in KEY_TAG}


def fields(d):
    """Screen fields for Device d, from the app's screen() if it has one, else from the generic tree view."""
    v = d.view()
    f = {"ctx": "", "main": "", "note": "", "keys": {}, "SL": "", "SR": "", "hint": "knob: menu", "hi": set()}
    if d.menu:
        m = d.menu_view()
        items = m.get("items", [])
        cur = items[m["i"]][0] if items else ""
        f.update(ctx="Menu" if d.menu.get("level") != "adjust" else "Menu > setting", main=cur,
                 note=f"{m['i'] + 1} of {len(items)}" if len(items) > 1 else "",
                 hint="turn: choose   press: select")
        return f
    custom = getattr(d.app, "screen", None)
    if custom:
        custom(f, v)
        return f
    name = d.app.name
    if getattr(d.app, "placeholder", False):
        f.update(ctx=name, main="Not built yet", note=d.status or "", hint="knob: menu (Apps)")
        return f
    if d.mode == "spell" and d.speller:
        spell(f, d, f"{name} > Spell it" if d.spell_target is None else f"{name} > {FIELD_NAMES.get(d.spell_target, d.spell_target)}")
        return f
    if d.mode == "braille":                              # Perkins: the six dots, backspace, enter, thumbs = space
        text = (v.get("braille") or {}).get("text", "") or ""
        f.update(ctx=name, main=text.strip()[-40:] or "Type braille", note=d.status if d.status not in (name, d.app.short) else "",
                 keys={1: "dot 1", 2: "dot 2", 3: "dot 3", 7: "backspace", 4: "dot 4", 5: "dot 5", 6: "dot 6", 8: "enter"},
                 SL="space", SR="space", hi=set(v.get("down") or ()))
        return f
    if d.mode == "chords" and v.get("chords"):           # Chords ordered: key n picks the n-th choice
        c = v["chords"]
        choices = c.get("choices") or []
        f.update(ctx=" > ".join([name] + list(c.get("path") or [])[1:]), main=c.get("sentence") or "Your words go here",
                 keys={k: choices[k - 1] for k in (1, 2, 3, 4, 5, 6, 7, 8) if k - 1 < len(choices)},
                 SL="say", SR="say")
        return f
    # the word-tree apps (Talk, Phrases, Test Hardware, Chords classic, ASL): keys walk the tree
    crumbs = v.get("crumbs") or []
    f["ctx"] = " > ".join([d.app.name] + crumbs)
    f["main"] = v.get("compose") or ""
    f["note"] = "" if (d.status or "") in (d.app.name, d.app.short) else (d.status or "")
    f["hi"] = set(v.get("held") or ())
    # A held key cannot be pressed again in this chord: a menu word on it (@fill 8) shows once the list is open.
    f["keys"] = {k: lab for k, lab in _tree_keys(v).items() if k not in f["hi"]}
    f["SL"], f["SR"] = "delete", "speak"
    sel = getattr(d, "sel", None)
    if getattr(d.app, "hybrid", False) and sel is not None and d.mode == "library":
        f["hint"] = "tap: open   hold: chord"
        if sel.base and not sel.active:                  # an open category: left = up a level, right = select it
            here = sel.tree.node(sel.base) or {}
            f["SL"], f["SR"] = "back", "add " + (here.get("label") or "")
    if not f["main"]:
        f["main"] = "Your words go here"
    return f


FIELD_NAMES = {"name": "your name", "email": "email", "about": "about you"}


def spell(f, d, ctx):
    """Spell it (also the tutorial's name / email / about you): what each key does NOW. Typing letters: the key's
    letter group, and the first matching word above; after the right thumb lists words: the word each key picks;
    holding a key: the exact letter each key picks (T-Rex 2026-12-10: "needs context ... what the keys are doing")."""
    sv = d.speller.view()
    cands, pattern, labels = sv.get("cands") or [], sv.get("pattern") or "", sv.get("labels", {})
    typed = d._field_text() if d.spell_target else (d.compose.text() if hasattr(d, "compose") else "")
    f["ctx"] = ctx
    held = sv.get("held")
    if held is not None:                                 # a held key: the other keys pick one exact letter
        f["keys"] = {k: top for k, (top, bottom, live) in labels.items() if k != held and top}
        f["hi"] = {held}
        f["note"] = "press a key for that letter"
    elif sv.get("mode") == "choose":                     # words listed: each key picks its word
        f["keys"] = {k: bottom for k, (top, bottom, live) in labels.items() if bottom}
        f["note"] = "press a key to pick its word"
    else:                                                # typing: one tap per letter, on the key that holds it
        f["keys"] = {k: top for k, (top, bottom, live) in labels.items()}
        f["note"] = (f"{pattern}  right thumb: pick" if cands else f"{pattern}  (no word yet)") if pattern \
            else "tap the key with each letter"
    f["main"] = typed or ("Type " + ctx.split(" > ")[-1] if d.spell_target else "Spell it")
    if held is None and sv.get("mode") != "choose" and pattern and cands:
        f["main"] = " ".join(cands)                      # the suggestions, on top, as you type (T-Rex 2026-12-10)
    th = sv.get("thumbs", {})
    f["SL"], f["SR"] = th.get("SL", ""), th.get("SR", "")
    f["hint"] = "hold a key: exact letter" if held is None else ""


def payload(f):
    """One string for the firmware: the FIELDS in order, joined by \\x1f; 'hi' is the held / wanted keys' tags."""
    vals = {k: f.get(k, "") for k in ("ctx", "main", "note", "SL", "SR", "hint")}
    for k in (1, 2, 3, 7, 4, 5, 6, 8):
        vals[f"k{k}"] = f["keys"].get(k, "")
    vals["hi"] = " ".join(KEY_TAG.get(k, str(k)) for k in sorted(f.get("hi", ()), key=str))
    s = SEP.join(_ascii(str(vals[k]))[:60] for k in FIELDS)
    return s.encode("ascii")[:MAX_PAYLOAD].decode("ascii")


# ---- layout (mirrors what the firmware draws; previews and tests use it) -------------------------------------

FG, DIM, ACCENT, HELD, KEY = "fg", "dim", "accent", "held", "key"
TOP_HIDDEN = 22                                        # px under the case window at the top (240x320 ribbon panel)
COLOURS = {FG: (235, 238, 242), DIM: (165, 172, 185), ACCENT: (40, 120, 220), HELD: (240, 160, 40),
           KEY: (180, 210, 255), "bg": (16, 18, 22)}               # = the firmware's (chord-braille.ino)
CODE = {FG: "f", DIM: "d", ACCENT: "a", HELD: "h", KEY: "k"}


def encode(items):
    """The firmware's "screen" payload. Kept under MAX_PAYLOAD by dropping the last items (the knob hint)."""
    recs = [f"{x}\x1f{y}\x1f{s}\x1f{CODE[c]}\x1f{_ascii(t)}" for x, y, s, c, t in items]
    while recs and len("\x1e".join(recs)) > MAX_PAYLOAD:
        recs.pop()
    return "\x1e".join(recs)


PART = 160                                             # MEASURED 2026-12-10: the router path drops a 249-byte string


def parts(payload):
    """The payload as the firmware's "screen" parts: 'A' + all, or 'S' + first, 'C' + more ..., 'E' + last."""
    chunks = [payload[i:i + PART] for i in range(0, len(payload), PART)] or [""]
    if len(chunks) == 1:
        return ["A" + chunks[0]]
    return ["S" + chunks[0]] + ["C" + c for c in chunks[1:-1]] + ["E" + chunks[-1]]


def panel_size(display):
    """(w, h) of the panel the settings name: the ST7735 module is 128x160, the ribbon ST7789 240x320."""
    return (128, 160) if (display or "").upper().startswith("ST7735") else (240, 320)


def _wrap(text, n, lines):
    words, out, cur = text.split(), [], ""
    for w in words:
        if len(w) > n:
            w = w[:n - 1] + "~"
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= n:
            cur += " " + w
        else:
            out.append(cur); cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = (out[-1][:n - 1] + "~") if len(out[-1]) >= n else out[-1] + "~"
    return out


def layout(f, w=240, h=320):
    big = w >= 200
    s1, s2 = (1, 2) if big else (1, 1)
    gw1, gh1, gw2, gh2 = 6 * s1, 7 * s1, 6 * s2, 7 * s2
    m = 4 if big else 2
    hi = {KEY_TAG.get(k, str(k)) for k in f.get("hi", ())} | {str(k) for k in f.get("hi", ())}
    items = []

    def put(x, y, s, c, t):
        if t:
            items.append((x, y, s, c, _ascii(t)))

    # thumbs line (USB end). MEASURED 2026-12-10 (camera, clear_case): the case window hides the panel's top
    # ~20 px (more on the left: the panel sits a little tilted); the bottom and both sides are visible.
    top = TOP_HIDDEN if big else 2
    y = top
    col_chars2 = (w // 2 - m - 2) // gw2
    sl, sr = _ascii(f.get("SL", "")), _ascii(f.get("SR", ""))
    st = s2 if max(len(sl), len(sr)) <= col_chars2 else s1          # long thumb labels drop to the small font
    n = (w // 2 - m - 2) // (6 * st)
    sl, sr = sl[:n], sr[:n]
    put(m, y + (gh2 - 7 * st) // 2, st, HELD if "SL" in hi else KEY, sl)
    put(w - m - len(sr) * 6 * st, y + (gh2 - 7 * st) // 2, st, HELD if "SR" in hi else KEY, sr)
    y += gh2 + 6
    # where am I
    n1 = (w - 2 * m) // gw1
    ctx = _ascii(f.get("ctx", ""))
    put(m, y, s1, DIM, ctx if len(ctx) <= n1 else "~" + ctx[-(n1 - 1):])   # keep the deepest part
    y += gh1 + 4
    # the line / current selection
    for line in _wrap(_ascii(f.get("main", "")), (w - 2 * m) // gw2, 2):
        put(m, y, s2, FG, line)
        y += gh2 + 3
    y = max(y, top + gh2 + 6 + gh1 + 4 + 2 * (gh2 + 3))
    # what just happened
    put(m, y, s1, ACCENT, _ascii(f.get("note", ""))[:n1])
    y += gh1 + 6
    # key rows: index row first (handheld grip), each label beside its key
    rows_y0, rows_y1 = y, h - gh1 - 4
    row_h = (rows_y1 - rows_y0) // 4
    col_chars = (w // 2 - m - 2) // gw2
    for col, keys in ((0, LEFT), (1, RIGHT)):
        for r, k in enumerate(keys):
            ry = rows_y0 + r * row_h
            tag = KEY_TAG[k]
            on = tag in hi
            if not f.get("keys") and not on:
                continue                                             # nothing on the keys (menu): no empty tags
            x_tag = m if col == 0 else w - m - len(tag) * gw1
            put(x_tag, ry, s1, HELD if on else DIM, tag)
            label = f.get("keys", {}).get(k, "")
            for i, line in enumerate(_wrap(_ascii(label), col_chars, 2)):
                x = m if col == 0 else w - m - len(line) * gw2
                put(x, ry + gh1 + 2 + i * (gh2 + 2), s2, HELD if on else FG, line)
    # the knob (encoder end)
    hint = _ascii(f.get("hint", ""))[:n1]
    put((w - len(hint) * gw1) // 2, h - gh1 - 2, s1, DIM, hint)
    return items


def render_png(items, w, h, path, zoom=2, title=None):
    """Preview with the firmware's own 5x7 font (tft_layout.font5x7)."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "spell"))
    from tft_layout import font5x7
    from PIL import Image, ImageDraw
    font = font5x7()
    img = Image.new("RGB", (w, h), COLOURS["bg"])
    px = img.load()
    for x0, y0, s, c, text in items:
        col = COLOURS[c]
        for i, ch in enumerate(text):
            g = font.get(ch) or font.get("?")
            for cx, colbits in enumerate(g):
                for cy in range(7):
                    if colbits >> cy & 1:
                        for dx in range(s):
                            for dy in range(s):
                                X, Y = x0 + (i * 6 + cx) * s + dx, y0 + cy * s + dy
                                if 0 <= X < w and 0 <= Y < h:
                                    px[X, Y] = col
    img = img.resize((w * zoom, h * zoom), Image.NEAREST)
    if title:
        pad = 28
        out = Image.new("RGB", (img.width, img.height + pad), (245, 245, 245))
        out.paste(img, (0, pad))
        ImageDraw.Draw(out).text((6, 8), title, fill=(20, 20, 20))
        img = out
    img.save(path)
    return path
