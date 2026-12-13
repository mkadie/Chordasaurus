"""Braille editor — Linux side. Cells in, text and speech out, via liblouis.

The line is kept as braille cells and back-translated WHOLE at every word
boundary, so indicators that span words (capital passages, numeric mode,
contractions resolved at word end) come out right. Output goes through three
callbacks so the same engine drives Piper, the TFT and the haptics, or a test.
"""
import louis
from chord import Chord

TABLES = {  # grade -> liblouis table list; one entry per language later
    1: ["unicode.dis", "en-ueb-g1.ctb"],
    2: ["unicode.dis", "en-ueb-g2.ctb"],
}
SPACE = "\u2800"

# Space + letter commands (mnemonic, configurable). Masks are dots of the letter.
def _m(*d): return sum(1 << (x - 1) for x in d)
COMMANDS = {
    _m(1, 2, 3): "read_line",      # L
    _m(2, 4, 5, 6): "read_word",   # W
    _m(1, 2, 3, 5): "repeat",      # R  repeat last spoken
    _m(1, 4): "clear",             # C  clear the line
    _m(1, 2, 4, 5): "toggle_grade",# G
    _m(1, 5): "cycle_echo",        # E  echo: word -> cell -> off
    _m(2, 3, 4): "save",           # S  save line to the Phrases list
    _m(1, 2, 5): "help",           # H
}
ECHO_MODES = ("word", "cell", "off")

class BrailleEditor:
    def __init__(self, speak=print, show=lambda cells, text: None, haptic=lambda effect: None,
                 grade=2, save=lambda text: None):
        self.speak_cb, self.show, self.haptic, self.save_cb = speak, show, haptic, save
        self.grade, self.echo, self.cells, self.last_spoken = grade, "word", [], ""

    # ---- translation ------------------------------------------------------
    def text(self, cells=None):
        cells = self.cells if cells is None else cells
        if not cells:
            return ""
        return louis.backTranslateString(TABLES[self.grade], "".join(cells))

    def last_word(self):
        words = self.text().split()
        return words[-1] if words else ""

    def speak(self, text):
        if text:
            self.last_spoken = text
            self.speak_cb(text)

    # ---- input ------------------------------------------------------------
    def chord(self, ch: Chord):
        keys, dots = ch.keys, ch.dots
        if keys == {"S"}:
            return self._space()
        if keys == {7}:
            return self._backspace()
        if keys == {8}:
            return self._enter()
        if "S" in keys and dots and not keys & {7, 8}:
            return self._command(ch.mask)
        if dots and not keys & {"S", 7, 8}:
            return self._cell(ch.cell)
        self.haptic("reject")           # e.g. dots + pinky in literary mode
        return None

    def _cell(self, cell):
        self.cells.append(cell); self.haptic("key")
        if self.echo == "cell":
            self.speak(louis.backTranslateString(TABLES[1], cell))
        self.show(self.cells, self.text())

    def _space(self):
        if self.cells and self.cells[-1] != SPACE:
            word = self.last_word()
            self.cells.append(SPACE)
            if self.echo == "word":
                self.speak(word)
        self.show(self.cells, self.text())

    def _backspace(self):
        if self.cells:
            self.cells.pop(); self.haptic("key")
        else:
            self.haptic("reject")
        self.show(self.cells, self.text())

    def _enter(self):
        line = self.text().strip()
        self.speak(line)
        self.cells = []
        self.show(self.cells, "")
        return line

    def _command(self, mask):
        cmd = COMMANDS.get(mask)
        if cmd is None:
            self.haptic("reject"); return None
        self.haptic("select")
        if cmd == "read_line": self.speak(self.text().strip())
        elif cmd == "read_word": self.speak(self.last_word())
        elif cmd == "repeat": self.speak_cb(self.last_spoken)
        elif cmd == "clear": self.cells = []; self.show(self.cells, "")
        elif cmd == "toggle_grade":
            self.grade = 1 if self.grade == 2 else 2
            self.speak(f"Grade {self.grade}")
        elif cmd == "cycle_echo":
            self.echo = ECHO_MODES[(ECHO_MODES.index(self.echo) + 1) % len(ECHO_MODES)]
            self.speak(f"Echo {self.echo}")
        elif cmd == "save":
            line = self.text().strip()
            if line: self.save_cb(line); self.speak("Saved")
        elif cmd == "help":
            self.speak("Space with L reads the line, W the word, R repeats, "
                       "C clears, G switches grade, E changes echo, S saves.")
        return cmd
