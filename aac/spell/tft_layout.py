"""Where Spell it goes on the TFT (docs/SPELL.md "Screen"): a pure layout, text items with positions.

    items = layout(speller.view(), w=128, h=160, grip="handheld")   # [(x, y, scale, colour, text)]

The panel sits between the two key columns (mech/case: portrait TFT, 4 keys each side). So each key's
LETTERS and the WORD it will pick sit on the screen beside that key: left-hand keys (1 2 3 7) in the left
column, right-hand keys (4 5 6 8) in the right, text hugging the key's edge, one row per finger. The thumb
line sits at the thumbs' end of the screen. Two rows on top carry the big top word and the typed pattern.

    grip "handheld"  fingers on the bottom keys, thumbs on top: index row at the top, thumbs line at the top
    grip "desk"      top keys, the screen flipped 180 degrees for the reader: pinky row at the top, thumbs
                     line at the bottom
Which way round a person actually holds it is to be checked on a unit (docs/SPELL.md, open points).

Firmware: today's sketch draws only two text fields (set_mode / set_status), so the device shows
Speller.tft_text() there. These items are what a future firmware command would draw (one text item per
entry, ~20 items, glyph 6s x 7s px as st7789.h draw_text). render_png() previews them with the firmware's
own 5x7 font. Stdlib only, except render_png (Pillow, dev machine only).
"""
import pathlib, re

LEFT, RIGHT = (1, 2, 3, 7), (4, 5, 6, 8)
FG, DIM, ACCENT, HELD, BG, PANEL = "fg", "dim", "accent", "held", "bg", "panel"
COLOURS = {FG: (235, 238, 242), DIM: (130, 138, 150), ACCENT: (40, 120, 220), HELD: (240, 160, 40),
           BG: (16, 18, 22), PANEL: (30, 34, 42)}


def _fit(text, px, s):
    n = max(0, px // (6 * s))
    return text if len(text) <= n else text[:max(0, n - 1)] + "~"


def layout(view, w=128, h=160, grip="handheld"):
    big = w >= 200
    s1, s2 = (2, 3) if big else (1, 2)                  # small and large glyph scales
    gw = 6 * s1                                          # small glyph width
    m = 2 if not big else 6
    top_h = 7 * s2 + 7 * s1 + (6 if not big else 14)     # big word + pattern
    thumb_h = 7 * s1 + (4 if not big else 8)
    rows_y0 = (thumb_h if grip == "handheld" else 0) + top_h
    rows_y1 = h - (0 if grip == "handheld" else thumb_h)
    row_h = (rows_y1 - rows_y0) // 4
    col_w = w // 2 - m - 1
    items = []
    # thumbs line
    th = view["thumbs"]
    ty = 1 if grip == "handheld" else h - 7 * s1 - 1
    items.append((m, ty, s1, DIM, _fit(th.get("SL", ""), col_w, s1)))
    tr = _fit(th.get("SR", ""), col_w, s1)
    items.append((w - m - len(tr) * gw, ty, s1, DIM, tr))
    # top word and pattern
    y = (thumb_h if grip == "handheld" else 0) + 1
    cands = view["cands"]
    if view.get("held") is not None:
        big_text = "hold: pick"
    elif view["mode"] == "choose":
        big_text = "choose"
    else:
        big_text = cands[0] if cands else ("spell it" if not view["pattern"] else "no words")
    items.append((m, y, s2, FG if cands or view["mode"] == "choose" else DIM, _fit(big_text, w - 2 * m, s2)))
    items.append((m, y + 7 * s2 + 3, s1, ACCENT, _fit(view["pattern"] or "tap a key per letter", w - 2 * m, s1)))
    # key rows
    for col, keys in ((0, LEFT), (1, RIGHT)):
        order = keys if grip == "handheld" else tuple(reversed(keys))
        for r, k in enumerate(order):
            top, bottom, live = view["labels"][k]
            ry = rows_y0 + r * row_h + 1
            held = view.get("held") == k
            if view.get("held") is not None:              # a held key: its options, large, beside their keys
                lines = [(top if not held else "held", s2, HELD if held else FG)]
            else:
                lines = [(top, s1, ACCENT if not live else DIM), (bottom, s1, FG if live else DIM)]
            yy = ry
            for text, sc, colour in lines:
                text = _fit(text, col_w, sc)
                x = m if col == 0 else w - m - len(text) * 6 * sc
                if text:
                    items.append((x, yy, sc, colour, text))
                yy += 7 * sc + 3
    return items


def font5x7(path=None):
    path = path or pathlib.Path(__file__).resolve().parent.parent.parent / "firmware" / "chord-braille" / "font5x7.h"
    body = pathlib.Path(path).read_text(encoding="utf-8").split("{", 1)[1]
    body = re.sub(r"//[^\n]*", "", body)               # comments may quote old bytes ('d', 2026-12-03)
    vals = [int(v, 16) for v in re.findall(r"0x([0-9a-fA-F]{2})", body)]
    return {chr(32 + i): vals[i * 5:i * 5 + 5] for i in range(len(vals) // 5)}


def render_png(items, w, h, path, zoom=4, title=None):
    """Preview: the panel at `zoom`x, drawn glyph by glyph like st7789.h draw_char."""
    from PIL import Image, ImageDraw
    font = font5x7()
    img = Image.new("RGB", (w, h), COLOURS[BG])
    px = img.load()
    for x0, y0, s, colour, text in items:
        c = COLOURS[colour]
        for i, ch in enumerate(text):
            cols = font.get(ch, font["?"])
            for cx, bits in enumerate(cols):
                for cy in range(7):
                    if bits >> cy & 1:
                        for dx in range(s):
                            for dy in range(s):
                                X, Y = x0 + i * 6 * s + cx * s + dx, y0 + cy * s + dy
                                if 0 <= X < w and 0 <= Y < h:
                                    px[X, Y] = c
    img = img.resize((w * zoom, h * zoom), Image.NEAREST)
    if title:
        out = Image.new("RGB", (img.width, img.height + 28), (255, 255, 255))
        out.paste(img, (0, 28))
        ImageDraw.Draw(out).text((4, 8), title, fill=(0, 0, 0))
        img = out
    img.save(path)
