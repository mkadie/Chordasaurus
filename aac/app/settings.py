"""Persisted device settings: `config_chord.txt` in the data directory (2026-11-21).

One `key = value` per line, `#` comments, unknown keys kept so a hand edit survives the menu.
Written atomically (tmp + rename) so a power cut mid-write leaves the old file, not half a file.
Everything the encoder menu can change lives here, together, so there is ONE place to look:

    volume  = 90        # 0..100, speech.volume_params() maps it to EQ strength / limiter / attenuation
    display =           # empty = the firmware's build default; else ST7789 | ST7735 | ST7735G | ST7735B | ILI9341,
                        # sent to the MCU as set_display when the Bridge links (a bench override made permanent)
    sleep_min = 5       # minutes without a key or the knob before the panel sleeps (DISPOFF + SLPIN + backlight off);
                        # 0 = never. Any key or knob movement wakes it and is still acted on. 2026-11-24: image sticking
                        # on the ribbon panels is driven by hours of the static UI; the datasheet also wants sleep-in
                        # before power goes.
    app = test_hardware # the active app (apps.py), restored at boot; the encoder menu's Apps item sets it
    visually_impaired = on  # on: continuous voice prompting (menu, predictions, word echo); off: the screen
                            # carries them. Off still speaks ONE line when the menu opens -- the way back on
                            # for someone who cannot see the screen (T-Rex 2026-11-28).
    keyboard = off      # on: the device is a USB keyboard to the computer on its USB-C cable and types the line
                        # it composes (aac/app/hidkbd.py); off: it only speaks (T-Rex 2026-12-02).
    keyboard_send = select  # select: outside Perkins / braille mode nothing reaches the computer until the right
                            # thumb sends the line (spoken, then typed + Enter) -- T-Rex 2026-12-02 "it won't send
                            # chords until you press the last button ... one of the thumb buttons"; immediate:
                            # every committed word is typed as it is chosen. Perkins and braille mode always type
                            # as you go. Config file only (not in the menu).

No pygame, no numpy: stdlib only, so it runs under the tests and could move to a microcontroller.
"""
import os, pathlib, tempfile

FILENAME = "config_chord.txt"
DEFAULTS = {"volume": 90, "display": "", "sleep_min": 5, "app": "test_hardware", "visually_impaired": "on",
            "start": "home", "tutorial": "due", "layout": "perkins", "words": "",
            "chords_tree": "words", "keyboard": "off", "keyboard_send": "select"}
# "layout" was "keyboard" on branch spell-it; renamed at the merge with main (2026-12-04), where "keyboard" is the
# USB keyboard on/off and is already in units' config_chord.txt
CHOICES = {"start": ("home", "last"), "tutorial": ("due", "done"), "layout": ("perkins", "chords", "spell")}
KEYBOARD_SEND = ("select", "immediate")
CHORDS_TREES = ("words", "phrases")
DISPLAYS = ("", "ST7789", "ST7735", "ST7735G", "ST7735B", "ILI9341")   # "" = auto (build default)
SLEEP_OPTIONS = (0, 1, 2, 5, 10, 30)   # minutes the menu cycles through; 0 = never
SLEEP_MAX = 240
VOLUME_MIN, VOLUME_MAX = 0, 100
HEADER = ("# chord_braille device settings -- written by the encoder menu, safe to edit by hand.\n"
          "# volume 0..100 (70 = speaker EQ 1.0, 80 = 0.5, 90 = 0.25, 100 = EQ off; below 70 -0.5 dB/step).\n"
          "# display: empty = the firmware's build default, else ST7789 | ST7735 | ST7735G | ST7735B | ILI9341.\n"
          "# sleep_min: minutes without a key or the knob before the panel sleeps (0 = never); any input wakes it.\n"
          "# app: the active app -- test_hardware | perkins | perkins_words | perkins_phrases.\n"
          "# visually_impaired: on = voice prompts for everything; off = the screen carries the prompts.\n"
          "# chords_tree: words | phrases -- the tree the Chords ordered app opens with (menu: Words tree / Phrases tree).\n"
          "# keyboard: on = type the composed line into the computer on the USB-C cable (USB HID); off = speak only.\n"
          "# keyboard_send: select = outside Perkins/braille, type only when the right thumb sends the line; immediate = type each word.\n"
          "# start: home | last. tutorial: due | done. layout: perkins | chords | spell (Home > Keyboard).\n"
          "# words: the word tree, one of the config's word_trees (empty = the config's base tree).\n")


def clamp_volume(v):
    try:
        v = int(round(float(v)))
    except (TypeError, ValueError):
        return DEFAULTS["volume"]
    return max(VOLUME_MIN, min(VOLUME_MAX, v))


def clean_sleep(v):
    try:
        v = int(round(float(v)))
    except (TypeError, ValueError):
        return DEFAULTS["sleep_min"]
    return max(0, min(SLEEP_MAX, v))


def sleep_label(v):
    return "off" if not v else f"{v} min"


def clean_display(s):
    s = str(s or "").strip().upper()
    return s if s in DISPLAYS else DEFAULTS["display"]


def clean_onoff(v):
    s = str(v).strip().lower()
    if s in ("off", "0", "no", "false"):
        return "off"
    return "on"                                   # anything else, including junk: on (the safe side)


def clean_choice(key, v):
    s = str(v or "").strip().lower()
    return s if s in CHOICES[key] else DEFAULTS[key]


def clean_tree(s):
    """A word tree name from the config's word_trees ("" = the config's base tree); checked against the
    config in device.py, here only kept to a safe file-name shape."""
    s = str(s or "").strip().lower()
    return s if s.replace("_", "").replace("-", "").isalnum() else ""
def clean_chords_tree(s):
    s = str(s or "").strip().lower()
    return s if s in CHORDS_TREES else DEFAULTS["chords_tree"]


def clean_offon(v):
    """Like clean_onoff but junk falls to OFF: a keyboard that types into a computer by surprise is the unsafe side."""
    s = str(v).strip().lower()
    return "on" if s in ("on", "1", "yes", "true") else "off"


def clean_keyboard_send(s):
    s = str(s or "").strip().lower()
    return s if s in KEYBOARD_SEND else DEFAULTS["keyboard_send"]


def clean_app(s):
    s = str(s or "").strip().lower()
    return s if s.replace("_", "").isalnum() else DEFAULTS["app"]   # unknown names fall back in device.py


class Settings:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.values = dict(DEFAULTS)
        self.extra = {}                      # unknown keys, written back untouched
        self.first_run = not self.path.exists()
        if not self.first_run:
            self.load()

    # ---- file ------------------------------------------------------------------
    def load(self):
        vals, extra = dict(DEFAULTS), {}
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError:
            self.first_run = True
            self.values, self.extra = vals, extra
            return self
        for ln in text.splitlines():
            s = ln.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = (p.strip() for p in s.split("=", 1))
            if k in DEFAULTS:
                vals[k] = v
            else:
                extra[k] = v
        vals["volume"] = clamp_volume(vals["volume"])
        vals["display"] = clean_display(vals["display"])
        vals["sleep_min"] = clean_sleep(vals["sleep_min"])
        vals["app"] = clean_app(vals["app"])
        vals["visually_impaired"] = clean_onoff(vals["visually_impaired"])
        vals["words"] = clean_tree(vals["words"])
        for k in CHOICES:
            vals[k] = clean_choice(k, vals[k])
        vals["chords_tree"] = clean_chords_tree(vals["chords_tree"])
        vals["keyboard"] = clean_offon(vals["keyboard"])
        vals["keyboard_send"] = clean_keyboard_send(vals["keyboard_send"])
        self.values, self.extra = vals, extra
        return self

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lines = [HEADER]
        for k in DEFAULTS:
            lines.append(f"{k} = {self.values[k]}\n")
        for k, v in self.extra.items():
            lines.append(f"{k} = {v}\n")
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".config_chord.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("".join(lines))
        os.replace(tmp, self.path)
        self.first_run = False
        return self

    # ---- typed access --------------------------------------------------------------
    @property
    def volume(self):
        return self.values["volume"]

    @volume.setter
    def volume(self, v):
        self.values["volume"] = clamp_volume(v)

    @property
    def display(self):
        return self.values["display"]

    @display.setter
    def display(self, s):
        self.values["display"] = clean_display(s)

    @property
    def sleep_min(self):
        return self.values["sleep_min"]

    @sleep_min.setter
    def sleep_min(self, v):
        self.values["sleep_min"] = clean_sleep(v)

    @property
    def app(self):
        return self.values["app"]

    @app.setter
    def app(self, s):
        self.values["app"] = clean_app(s)

    @property
    def visually_impaired(self):
        return self.values["visually_impaired"] == "on"

    @visually_impaired.setter
    def visually_impaired(self, v):
        self.values["visually_impaired"] = clean_onoff("on" if v is True else "off" if v is False else v)

    @property
    def words(self):
        return self.values["words"]

    @words.setter
    def words(self, s):
        self.values["words"] = clean_tree(s)

    def __getattr__(self, key):                  # start / tutorial / layout
        if key in CHOICES:
            return self.values[key]
        raise AttributeError(key)

    @property
    def keyboard(self):
        return self.values["keyboard"] == "on"

    @keyboard.setter
    def keyboard(self, v):
        self.values["keyboard"] = clean_offon("on" if v is True else "off" if v is False else v)

    @property
    def keyboard_send(self):
        return self.values["keyboard_send"]

    @keyboard_send.setter
    def keyboard_send(self, s):
        self.values["keyboard_send"] = clean_keyboard_send(s)

    @property
    def chords_tree(self):
        return self.values["chords_tree"]

    @chords_tree.setter
    def chords_tree(self, s):
        self.values["chords_tree"] = clean_chords_tree(s)

    def set(self, key, value):
        """Set and persist one setting. Returns the stored (cleaned) value."""
        if key in CHOICES:
            self.values[key] = clean_choice(key, value)
        else:
            setattr(self, key, value)
        self.save()
        return self.values[key]
