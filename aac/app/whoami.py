"""whoami.py -- Who I am (T-Rex, 2026-12-03): the user's name, email and a short "about me", for sharing with other users.

Kept in `who_i_am.txt` in the data directory: one `key = value` per line, `#` comments, unknown keys kept, so
it is as easy to edit on a computer as on the device (the encoder menu: Settings > Who I am). Written
atomically like config_chord.txt.

    name  = Sam Example
    email = sam@example.org
    about = I build assistive keyboards.
    share = off      # off (default): nothing here leaves the device. on: an Exchange (PLAN, Cyberdeck) may
                     # send name, email and about to a unit the user pairs with. Nothing sends it yet.

Privacy: the email is never spoken by the menu (only "set" / "not set"); "Read who I am" speaks everything,
on purpose. The file is in the data directory, never in the repository.

Editing on a computer is the file itself for now (over SSH, or the SD/USB route later: PLAN "computer input
device"). Stdlib only.
"""
import os, pathlib, tempfile

FILENAME = "who_i_am.txt"
FIELDS = ("name", "email", "about")
LABELS = {"name": "Name", "email": "Email", "about": "About me"}
HEADER = ("# Who I am -- written by the device (Settings > Who I am), safe to edit by hand on a computer.\n"
          "# One line each. share: off = nothing here leaves this device (default); on = an Exchange with another\n"
          "# unit may send name, email and about (nothing sends it yet).\n")


class Profile:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.values = {"name": "", "email": "", "about": "", "share": "off"}
        self.extra = {}
        self.load()

    def load(self):
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError:
            return self
        for ln in text.splitlines():
            s = ln.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = (p.strip() for p in s.split("=", 1))
            if k in self.values:
                self.values[k] = v
            else:
                self.extra[k] = v
        self.values["share"] = "on" if self.values["share"].lower() in ("on", "yes", "1", "true") else "off"
        return self

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lines = [HEADER] + [f"{k} = {' '.join(str(v).split())}\n" for k, v in self.values.items()]
        lines += [f"{k} = {v}\n" for k, v in self.extra.items()]
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".who_i_am.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("".join(lines))
        os.replace(tmp, self.path)
        return self

    def get(self, key):
        return self.values[key]

    def set(self, key, value):
        if key == "share":
            value = "on" if value in (True, "on") else "off"
        self.values[key] = " ".join(str(value).split())        # one line, single spaces
        self.save()
        return self.values[key]

    @property
    def share(self):
        return self.values["share"] == "on"

    def clear(self):
        for k in FIELDS:
            self.values[k] = ""
        self.values["share"] = "off"
        self.save()

    def shared(self):
        """What an Exchange may send: the filled fields when sharing is on, else nothing."""
        return {k: self.values[k] for k in FIELDS if self.values[k]} if self.share else {}

    def spoken(self):
        parts = [f"{LABELS[k]}: {self.values[k]}" for k in FIELDS if self.values[k]]
        return (". ".join(parts) + f". Sharing {self.values['share']}.") if parts else "Who I am is empty."
