"""chord_braille device logic — modes, thumbs, compose, speech. No pygame, no I/O
besides the user files, so it runs under a test harness, under the pygame
front end today (USB keyboard + monitor) and behind the STM32 bridge later.

Input: key ids 1..8 (Perkins dots; 7/8 = pinkies), "SL"/"SR" (thumbs) with a
pressed flag and a millisecond timestamp; encoder "ENC_UP"/"ENC_DOWN"/"ENC_PRESS".

Library mode (the phrase/word trees), bring-up assignment — all configurable
in the config JSON, nothing here is a final decision:
    dots, held in sequence      select from the tree (release commits)
    thumb DURING a sequence     cancel
    left thumb tap              backspace (last compose part)
    right thumb tap             say the compose buffer (empty: repeat last)
    both thumbs tap             clear the compose buffer
    left thumb + dot            open list <dot> (config "lists"); left + 7 closes a list
    right thumb + dot           device command (config "device")
    encoder press               system menu. 2026-11-28 (DECISIONS "Apps and the encoder"): top level
                                Apps (switch app), Settings (Volume, Sleep, Screen), the active app's
                                items, Close; submenus end in Back. Turn = move / adjust, press =
                                select / set (settings saved to config_chord.txt). EVERY encoder action
                                is spoken (interrupting what was playing) so a blind user always knows
                                where they are. 10 s without the encoder, or any key, exits WITHOUT
                                changing anything ("Menu closed"). Rotation outside the menu does nothing.
    idle                        sleep_min minutes (default 5, menu item Sleep) without a key or the
                                knob: hooks["sleep"](True) -- the front end puts the panel to sleep
                                (2026-11-24, image sticking). Any key or knob movement calls
                                hooks["sleep"](False) and is then acted on as usual.
Braille mode: aac/braille (thumbs = space, 7 = backspace, 8 = enter).
Spell it (2026-12-03, aac/spell, docs/SPELL.md): phone-style spelling for words the trees lack. Opened by
a list entry {"spell": true} (hs10k: left thumb + 3) or a tree node of kind "spell". Chosen words go into
the compose buffer; a spelled-out word also joins the word list and the "New words" user list.
Edit mode ("Place new words", encoder menu): each New word in turn; hold keys to a category of the base
tree and release = the word becomes a child there, on the first free key in 1 4 2 5 3 6 7 8 order. Right
thumb = skip, left = done, both = drop it from New words. Placements: <data dir>/tree_additions.json,
laid over the tree at every load (the library files are never rewritten).

Apps (apps.py): the library/browse/braille behaviour above is the Test Hardware App; the Perkins apps
replace it when selected. Keys go to the active app; this class is the host.
Home and the tutorial (2026-12-04, docs/HOME.md): boot() runs the tutorial on the first power-on, then
Home (or the last app, setting start = last). Home puts eight items on the finger keys; the encoder menu's
first item is Home from anywhere.
"""
import csv, json, os, pathlib, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
for sub in ("library", "compose", "braille", "spell", "predict"):
    sys.path.insert(0, str(ROOT / "aac" / sub))

from selector import Tree, HeldSelector          # noqa: E402
from compose import Compose                      # noqa: E402
from lists import UserLists                      # noqa: E402
from blocks import blocks                        # noqa: E402

from settings import DISPLAYS, SLEEP_OPTIONS, sleep_label   # noqa: E402
from apps import APPS, DEFAULT_APP                          # noqa: E402
from whoami import Profile, LABELS as WHO_LABELS, FILENAME as WHO_FILE   # noqa: E402

DOTS = (1, 2, 3, 4, 5, 6, 7, 8)
THUMBS = ("SL", "SR")
NEW_WORDS = "New words"                          # user list: spelled-out words waiting to be placed (edit mode)
PLACE_ORDER = (1, 4, 2, 5, 3, 6, 7, 8)           # a placed word takes the first free key in this order
ADDITIONS = "tree_additions.json"
MENU_TIMEOUT_MS = 10_000                         # no encoder activity for this long: menu closes, nothing changed
DATA = pathlib.Path(os.environ.get("CHORD_BRAILLE_DATA", pathlib.Path.home() / ".local" / "share" / "chord_braille"))


def now_ms():
    return time.monotonic_ns() // 1_000_000


def load_tree(name, libdir):
    p = pathlib.Path(libdir) / "out" / f"{name}.json"
    return Tree.from_json(json.loads(p.read_text(encoding="utf-8")), name)


class Device:
    def __init__(self, config, speech=None, libdir=ROOT / "aac" / "library", data_dir=DATA, log=True, settings=None):
        self.cfg = config
        self.speech = speech
        self.settings = settings                     # settings.Settings (config_chord.txt) or None
        self.hooks = {}                              # "display": fn(name), "sleep": fn(bool) -- set by the front end (Bridge)
        self.last_input = now_ms()                   # last key or knob event (sleep timer)
        self.asleep = False                          # panel asleep (hooks["sleep"](True) was called)
        self.libdir = pathlib.Path(libdir)
        data_dir = pathlib.Path(data_dir); data_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = data_dir
        self.who = Profile(data_dir / WHO_FILE)      # Who I am (Settings menu), who_i_am.txt
        try:
            self.additions = json.loads((data_dir / ADDITIONS).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.additions = {}                      # {tree name: [{"path": "1-4-2", "text": word}]}
        self.user = UserLists(data_dir / "lists.json")
        self.compose = Compose()
        self.trees = {}
        self.base = self._tree_spec(config["base"])
        self.base_default = self.base
        self.lists = {int(k): v for k, v in config.get("lists", {}).items()}
        self.device_cmds = {int(k): v for k, v in config.get("device", {}).items()}
        self.release_ms = int(config.get("release_ms", 150))
        self.spec = self.base                        # active tree spec (base or a list)
        w = settings.words if settings is not None else ""
        if w and w != self.base["tree"] and any(t["tree"] == w for t in self.word_trees()):
            self.base = self.spec = self._tree_spec(dict(self.base, tree=w, title=self._word_tree_title(w)))
        self.sel = HeldSelector(self._tree(self.base["tree"]), self.release_ms)
        self.mode = "library"                        # library | braille | browse
        self.down = set()                            # every key physically down
        self.gesture = None                          # {"thumbs": set, "dot": int|None} while a thumb leads
        self.swallow = False                         # ignore input until all keys are up
        self.pending_spoken = ""                     # Say/Save/Both waiting
        self.browse = None                           # {"name", "stack": [items...]}
        self.menu = None                             # see _open_menu(): {"level": list|adjust, "items", "i", "t", "stack", ...}
        self.status, self.last_spoken = "", ""
        self.history = []                            # (t, text)
        self.braille = None
        self.speller = None                          # spell.Speller while mode == "spell"
        self._spelldict = None                       # built once (the word index), shared by every Spell it
        self.edit = None                             # {"words": [...]} while mode == "edit"
        self.spell_target = None                     # Spell it typing into a Who I am field (name / email / about)
        self.spell_buf = []
        self.player = None                           # set by the front end (volume)
        self.keyboard = None                         # hidkbd.KeyboardClient, set by the front end: the USB keyboard
        self.enter_pending = False                   # an app sent its line: the keyboard presses Enter (see _type_sync)
        self.sent_text = None                        # what an app sent (host.send): typed in keyboard_send = select
        self.t_first = None                          # first press of the current selection
        self.log = None
        if log:
            day = time.strftime("%Y%m%d")
            self.log = open(data_dir / f"events-{day}.csv", "a", newline="")
            self.logw = csv.writer(self.log)
        self.app = None
        self.last_app = None                         # the app before Home (Home's left thumb goes back to it)
        want = getattr(settings, "app", None) or DEFAULT_APP
        if want not in APPS or APPS[want].placeholder:
            want = DEFAULT_APP
        self.switch_app(want, announce=False, store=False)

    def boot(self):
        """Power-on (the front end calls this once; the tests build a Device without it). T-Rex 2026-12-04,
        docs/HOME.md: the first power-on runs the tutorial; after that, Home, or the last app (start = last)."""
        s = self.settings
        if s is None:
            return
        if s.tutorial != "done":
            return self.switch_app("tutorial", announce=False, store=False)
        if s.start == "home" or not APPS[self.app.id].remember:
            return self.go_home()
        self.interrupt(); self._say_ui(self.app.name)

    # ---- apps ------------------------------------------------------------------------
    def switch_app(self, app_id, announce=True, store=True):
        if APPS[app_id].placeholder:                 # in the menu, not built (handoff 2026-11-30): say so, stay
            self.status = f"{APPS[app_id].name}: not built yet"
            self.interrupt(); self._say_ui(f"{APPS[app_id].name}, not built yet")
            return
        if self.app is not None:
            self.app.exit()
            if self.app.remember:
                self.last_app = self.app.id
        self.app = APPS[app_id](self)
        self.status = self.app.name
        if announce and app_id != "tutorial":
            self.interrupt(); self._say_ui(self.app.name)
        self.app.enter()
        if store and self.app.remember and self.settings is not None:
            self.settings.set("app", app_id)
        if announce and app_id != "tutorial":
            greeting = self.app.greeting()
            if greeting:
                self.prompt(greeting, interrupt=False)   # queued: "Chords ordered" then "Words: people, …"

    def go_home(self, first=None):
        """Home (apps.HomeApp): from the encoder menu's first item, the tutorial's end, or power-on."""
        if self.app is not None and self.app.id == "home":
            self.app.page, self.app.i = "top", -1
        else:
            if self.app is not None:
                self.app.exit()
                if self.app.remember:
                    self.last_app = self.app.id
            self.app = APPS["home"](self)
            self.app.enter()
        self.interrupt()
        self.app.announce(first or "Home")

    def open_settings(self):
        """Home > Settings: the encoder menu, opened on its Settings list (Back goes to the menu's top)."""
        if self.settings is None:
            return self._say_ui("No settings file")
        self._open_menu(quiet=True)
        top = self.menu["items"]
        i = next(j for j, it in enumerate(top) if it.get("label") == "Settings")
        self.menu["stack"].append((top, i))
        self.menu["items"], self.menu["i"] = self._settings_items(), 0
        self._say_ui(f"Settings, {self.menu['items'][0]['label']}. Turn the knob to move, press to choose.",
                     force=True)

    def phrase_sources(self):
        """(text, "user"|"library") for the phrases app: the user's saved Phrases, then every config tree."""
        out = [(t, "user") for t in self.user.items("Phrases")]
        names = [self.base["tree"]] + [v["tree"] for v in self.lists.values() if "tree" in v]
        for n in names:
            try:
                tree = self._tree(n)
            except (OSError, ValueError, KeyError):
                continue
            for node in tree.nodes.values():
                out.append((node.get("say") or node.get("text") or "", "library"))
        return out

    def interrupt(self):
        """Stop what is speaking and anything queued (a new key, a menu step)."""
        if self.speech:
            self.speech.stop()
        if self.player is not None and hasattr(self.player, "stop"):
            self.player.stop()
        self._log(now_ms(), self.mode, "stop")       # host time the output went quiet: press-to-silence = this - the key row

    @property
    def vi(self):
        """Visually impaired mode (setting, default on): continuous voice prompting. Off = the screen carries
        the prompts; what the user SAYS (enter, a phrase, the talker) is still spoken."""
        return True if self.settings is None else self.settings.visually_impaired

    def prompt(self, text, interrupt=True):
        """A spoken prompt (prediction): interrupts, and is not 'the last thing said' for repeat.
        interrupt=False queues it behind what is speaking (an app's greeting after its name)."""
        if interrupt:
            self.interrupt()
        spoken = bool(self.speech and text and self.vi)
        self._log(now_ms(), self.mode, "prompt", text, int(spoken))   # 2026-12-01: bench evidence (RESULTS) and latency
        if spoken:
            self.speech.say(text)

    def _say_ui(self, text, force=False):
        """Menu / system feedback: interrupts the previous step so fast turning stays current. Silent when
        visually impaired mode is off, unless force (the way back on, and the confirmation of the switch)."""
        spoken = bool(self.speech and text and (self.vi or force))
        if spoken:
            self.speech.stop()
            if self.player is not None and hasattr(self.player, "stop"):
                self.player.stop()
        self._log(now_ms(), self.mode, "ui", text, int(spoken))        # every encoder action, spoken or silent
        if spoken:
            self.speech.say(text)

    # ---- trees ---------------------------------------------------------------
    def _tree(self, name):
        if name not in self.trees:
            tree = load_tree(name, self.libdir)
            for a in self.additions.get(name, []):
                tree.add(self._word_node(a["path"], a["text"]))
            self.trees[name] = tree
        return self.trees[name]

    @staticmethod
    def _word_node(path, text):
        return {"path": path, "label": text, "say": text, "text": text, "kind": "word",
                "depth": path.count("-") + 1, "user": True}

    def _tree_spec(self, spec):
        spec = dict(spec); spec.setdefault("commit", "compose"); spec.setdefault("title", spec["tree"])
        self._tree(spec["tree"])
        return spec

    def open_tree(self, spec):
        self.spec = self._tree_spec(spec)
        self.sel = HeldSelector(self._tree(self.spec["tree"]), self.release_ms)
        self.mode, self.browse = "library", None
        self.status = f"{self.spec['title']} open — left thumb + 7 closes"

    def close_list(self):
        self.spec = self.base
        self.sel = HeldSelector(self._tree(self.base["tree"]), self.release_ms)
        self.mode, self.browse = "library", None
        self.status = f"back to {self.base['title']}"

    # ---- output --------------------------------------------------------------
    def say(self, text):
        text = (text or "").strip()
        if not text:
            return
        self.last_spoken = text
        self.history.append((time.time(), text))
        self._log(now_ms(), self.mode, "say", text)
        if self.speech:
            self.speech.say(text)

    def _log(self, *row):
        if self.log:
            self.logw.writerow(row); self.log.flush()

    # ---- input ---------------------------------------------------------------
    def key(self, k, pressed, t=None):
        return self._typing(self._key, k, pressed, t)

    def _key(self, k, pressed, t=None):
        t = now_ms() if t is None else t
        self._log(t, self.mode, k, int(pressed))
        if pressed:
            self.down.add(k)
        else:
            self.down.discard(k)
        self._activity(t)
        if self.menu:
            return self._menu_key(k, pressed)
        return self.app.key(k, pressed, t)

    # ---- the USB keyboard (setting `keyboard`, hidkbd.py; T-Rex 2026-12-02) -----------------------------
    def keyboard_on(self):
        return self.keyboard is not None and self.settings is not None and self.settings.keyboard

    def _typing(self, fn, *args):
        """Run an input handler; then type the change of the app's line into the computer. Diff-based, so
        grade-2 contractions, accepted predictions and backspaces all come out right: the computer's text equals
        the device's line after every event. A switch of app or an open menu never types (different lines)."""
        if not self.keyboard_on():
            try:
                return fn(*args)
            finally:
                self.enter_pending = False; self.sent_text = None
        app, before = self.app, (None if self.menu else self._line())
        try:
            return fn(*args)
        finally:
            if before is not None and self.app is app and not self.menu:
                self._type_sync(before, self._line())
            else:
                self.enter_pending = False; self.sent_text = None

    def _line(self):
        try:
            return self.app.line() or ""
        except Exception:                               # an app without a line (not built yet) types nothing
            return ""

    def keyboard_select(self):
        """keyboard_send = select (default) and the active app is not braille typing: nothing is typed until the
        app sends (T-Rex 2026-12-02: "it won't send chords until you press the last button ... one of the thumb
        buttons when not in Perkins Braille mode")."""
        mode = getattr(self.settings, "keyboard_send", "select") if self.settings is not None else "select"
        return mode == "select" and not self.app.types_as_you_go()

    def send(self, text):
        """An app sent `text` out (the right thumb spoke the line or a chosen item). With keyboard_send = select the
        USB keyboard types exactly this, then Enter; in immediate mode the line diff already typed it."""
        self.sent_text = text

    def _type_sync(self, before, after):
        enter, self.enter_pending = self.enter_pending, False
        sent, self.sent_text = self.sent_text, None
        if self.keyboard_select():
            if sent:
                self.keyboard.type(sent + "\n")
                self._log(now_ms(), self.mode, "type", sent + "⏎", len(sent) + 1)
            return
        if before == after and not enter:
            return
        if enter and not after:                           # the line was sent: Enter, not Backspace x n
            out = "\n"
        else:
            i = 0
            while i < min(len(before), len(after)) and before[i] == after[i]:
                i += 1
            out = "\b" * (len(before) - i) + after[i:] + ("\n" if enter else "")
        if out:
            self.keyboard.type(out)
            self._log(now_ms(), self.mode, "type", out.replace("\b", "⌫").replace("\n", "⏎"), len(out))

    def _legacy_key(self, k, pressed, t):
        """The Test Hardware App's keys: the 2026-11-27 library / browse / braille-mode behaviour."""
        if self.mode == "braille":
            return self._braille_key(k, pressed, t)
        if self.mode == "spell":
            return self._spell_events(self.speller.key(k, pressed, t))
        if self.mode == "edit":
            return self._edit_key(k, pressed, t)
        if self.mode == "browse":
            return self._browse_key(k, pressed)
        return self._library_key(k, pressed, t)

    def encoder(self, what, t=None):
        return self._typing(self._encoder, what, t)

    def _encoder(self, what, t=None):
        t = now_ms() if t is None else t
        self._activity(t)
        if not self.menu:
            if self.app.encoder(what, t):            # Home reads its items; the tutorial teaches the knob
                return
            if what == "ENC_PRESS":
                self._open_menu(t)
            return                                   # rotation outside the menu: nothing (user's spec)
        m = self.menu
        m["t"] = t
        d = {"ENC_UP": -1, "ENC_DOWN": +1}.get(what, 0)
        if m["level"] == "list":
            if d:
                m["i"] = (m["i"] + d) % len(m["items"])
                self._say_ui(m["items"][m["i"]]["label"])
            elif what == "ENC_PRESS":
                self._menu_select(t)
            return
        # adjust level: turn = change the candidate, press = set
        if d:
            self._menu_adjust(d, t)                  # clockwise (ENC_DOWN, bridge_keys) = louder / next option
        elif what == "ENC_PRESS":
            self._menu_set()

    def tick(self, t=None):
        if self.app is not None and self.app.types_on_tick:
            return self._typing(self._tick, t)
        return self._tick(t)

    def _tick(self, t=None):
        t = now_ms() if t is None else t
        if (self.settings is not None and self.settings.sleep_min and not self.asleep
                and t - self.last_input >= self.settings.sleep_min * 60_000):
            self._sleep(True)
        if self.menu and t - self.menu["t"] > MENU_TIMEOUT_MS:
            self._close_menu(discard=True, why="menu timed out, nothing changed")
        self.app.tick(t)

    def _legacy_tick(self, t):
        if self.mode == "spell":
            return self._spell_events(self.speller.tick(t))
        if self.mode == "edit":
            for ev in self.sel.tick(t):
                self._edit_sel(ev)
            return
        if self.mode == "library":
            for ev in self.sel.tick(t):
                self._sel_event(ev, t)

    # ---- library mode --------------------------------------------------------
    def _library_key(self, k, pressed, t):
        if self.swallow:
            if not self.down:
                self.swallow = False
            if k in DOTS and not pressed:
                self.sel.release(k, t)
            return
        if k in THUMBS:
            if pressed:
                if self.sel.active:                           # thumb during a sequence: cancel
                    for ev in self.sel.cancel():
                        self._sel_event(ev, t)
                    self.swallow = True
                    self.status = "cancelled"
                    return
                if self.gesture is None:
                    self.gesture = {"thumbs": set(), "dot": None}
                self.gesture["thumbs"].add(k)
            elif not self.down and self.gesture is not None:
                self._thumb_gesture(self.gesture); self.gesture = None
            return
        # dot keys
        if self.gesture is not None:                          # thumb leads: a dot names a list/command
            if pressed and self.gesture["dot"] is None:
                self.gesture["dot"] = k
            if not self.down:
                self._thumb_gesture(self.gesture); self.gesture = None
            return
        if self.compose.pending:                              # Say / Save / Both
            if not pressed and not self.down:
                self._choose(k)
            return
        if pressed:
            if not self.sel.active:
                self.t_first = t
            evs = self.sel.press(k, t)
        else:
            evs = self.sel.release(k, t)
        for ev in evs:
            self._sel_event(ev, t)

    def _sel_event(self, ev, t):
        kind, arg = ev
        tree = self.sel.tree
        if kind == "commit":
            node = tree.node(arg)
            if self.app.hybrid and tree.children.get(tuple(arg)):     # a category: open it (hybrid input)
                self._log(t, self.mode, "open", "-".join(map(str, arg)), node["label"],
                          t - (self.t_first or t), self.spec["tree"])
                self.sel.goto(arg)
                self._announce_menu()
                return
            self._log(t, self.mode, "commit", "-".join(map(str, arg)), node["label"],
                      t - (self.t_first or t), self.spec["tree"])
            if self.app.hybrid:
                self.sel.goto(())                                     # a word: added, back to the top
            self._commit(node)
        elif kind == "reject":
            self.status = f"key {arg}: nothing here"
        elif kind in ("enter", "back"):
            node = tree.node(arg) if arg else None
            self.status = node["label"] if node else ""

    def _commit(self, node):
        if node.get("kind") == "spell":
            return self.open_spell()
        say = node.get("say") or node["label"]
        if self.spec["commit"] == "speak":
            self.say(say)
            return
        text = node.get("text")
        if text is None:
            text = say
        if not text:                                          # a category head with no written form
            self.say(say); self.status = f"{node['label']} (category)"
            return
        kind = node.get("kind") or "word"
        self.compose.add(text, kind, spoken=say if say != text else "")
        if self.cfg.get("echo", True) and self.speech:
            self.speech.say(say)                              # echo, not history
        self.status = f"+ {text}"
        self.app.after_add()

    def _announce_menu(self):
        """An open category (hybrid input): where you are, and in voice-prompt mode the words on the keys."""
        tree, base = self.sel.tree, self.sel.base
        if not base:
            self.status = self.spec["title"]
            self.prompt("top")
            return
        self.status = tree.node(base)["label"]
        self.prompt(tree.menu_prompt(base, PLACE_ORDER))

    def _thumb_gesture(self, g):
        thumbs, dot = g["thumbs"], g["dot"]
        if dot is None and self.app.hybrid and self.sel.base and thumbs in ({"SL"}, {"SR"}):
            base = self.sel.base
            if thumbs == {"SR"}:                                      # select: the open category's own word
                node = self.sel.tree.node(base)
                self._log(now_ms(), self.mode, "select", "-".join(map(str, base)), node["label"], 0, self.spec["tree"])
                self.sel.goto(())
                self._commit(node)
            else:                                                     # back up one level
                self.sel.goto(base[:-1])
                self._announce_menu()
            return
        if dot is None:
            if thumbs == {"SL", "SR"}:
                self.compose = Compose(); self.status = "cleared"
                self.sel.goto(())
            elif thumbs == {"SL"}:
                self.compose.backspace(); self.status = "backspace"
            elif thumbs == {"SR"}:
                self.speak_compose()
            return
        if thumbs == {"SL"}:
            if dot == 7 and self.spec is not self.base:
                self.close_list(); return
            spec = self.lists.get(dot)
            if not spec:
                self.status = f"no list on left thumb + {dot}"; return
            if spec.get("spell"):
                self.open_spell()
            elif spec.get("user_list"):
                self.open_browse(spec["user_list"])
            else:
                self.open_tree(spec)
        elif thumbs == {"SR"}:
            self.device_command(self.device_cmds.get(dot, ""), dot)

    def speak_compose(self):
        if not self.compose.parts:
            if self.last_spoken:
                self.say(self.last_spoken); self.status = "repeat"
            return
        r = self.app.render(self.compose)                     # ASL test: the English the glosses make
        if r:                                                  # the USB keyboard types the English, then Enter
            self.enter_pending = True; self.send(r)
            self.say(r); self.compose = Compose(); self.status = f"said: {r}"
            return
        spoken = self.compose.spoken()
        if self.keyboard_on() and self.keyboard_select() and len(self.compose.parts) > 1:
            self.compose.pending = True                   # USB keyboard, select: the right thumb IS the send (T-Rex
            action, text = self.compose.choose(1)         # 2026-12-02 "the last button ... one of the thumb buttons"):
        else:                                             # Say at once, no Say/Save/Both step (right thumb + dot saves)
            action, text = self.compose.enter()
        if action == "say":
            self.enter_pending = True                     # the line went out: the keyboard presses Enter
            self.send(text)
            self.say(spoken)
        elif action == "choose":
            self.pending_spoken = spoken
            self.status = "1 Say · 4 Save · 2 Both"

    def _choose(self, k):
        spoken = self.pending_spoken
        action, text = self.compose.choose(k)
        if action in ("say", "save", "both"):
            self.enter_pending = True
        if action in ("say", "both"):
            self.send(text)                               # select mode types it now; saving alone sends nothing
        if action in ("say", "both"):
            self.say(spoken)
        if action in ("save", "both"):
            self.user.add("Phrases", text); self.status = f"saved: {text}"
        if action == "none":
            self.status = "1 Say · 4 Save · 2 Both"

    def device_command(self, cmd, dot=None):
        if cmd == "repeat":
            self.say(self.last_spoken)
        elif cmd == "stop":
            if self.speech: self.speech.stop()
            self.status = "stopped"
        elif cmd == "save":
            text = self.compose.text()
            if text:
                self.user.add("Phrases", text); self.status = f"saved: {text}"
        elif cmd == "braille":
            self.set_mode("braille")
        elif cmd in ("louder", "quieter"):
            if self.settings is not None and self.player:                    # same scale and file as the menu
                v = self.settings.set("volume", self.settings.volume + (5 if cmd == "louder" else -5))
                self.player.set_level(v); self.status = f"volume {v}"
            elif self.player:
                v = self.player.nudge(0.1 if cmd == "louder" else -0.1)
                self.status = f"volume {int(v * 100)} %"
        elif cmd == "help":
            self.say("Hold keys in order and let go to choose. Left thumb deletes. "
                     "Right thumb speaks. Thumb with a key opens a list.")
        else:
            self.status = f"no command on right thumb + {dot}"
        self.last_command = cmd

    # ---- browse mode (alphabetical user lists, aac/compose/blocks.py) ---------
    def open_browse(self, name):
        items = self.user.items(name)
        if not items:
            self.status = f"{name} is empty — right thumb + 3 saves the buffer"; return
        self.mode, self.browse = "browse", {"name": name, "stack": [items]}
        self.status = name

    def browse_blocks(self):
        return blocks(self.browse["stack"][-1]) if self.browse else []

    def _browse_key(self, k, pressed):
        if pressed:
            return
        if k == "SL" or (k == 7 and len(self.browse["stack"]) == 1):
            self.mode, self.browse = "library", None; self.status = "list closed"; return
        if k == 7:
            self.browse["stack"].pop(); return
        for key, label, sub in self.browse_blocks():
            if key == k:
                if len(sub) == 1:
                    self.compose.add(sub[0], "phrase")
                    self.user.used(self.browse["name"], sub[0])
                    self.mode, self.browse = "library", None
                    self.status = f"+ {sub[0]}"
                else:
                    self.browse["stack"].append(sub)
                return

    # ---- braille mode ---------------------------------------------------------
    def set_mode(self, mode):
        if mode == "braille":
            try:
                from chord import ChordResolver
                from engine import BrailleEditor
            except ImportError as e:               # liblouis missing
                self.status = f"braille unavailable: {e}"; return
            self.braille = {"res": ChordResolver(), "cells": [], "text": ""}
            b = self.braille

            def show(cells, text):
                b["cells"], b["text"] = list(cells), text
            b["ed"] = BrailleEditor(speak=self.say, show=show,
                                    save=lambda s: self.user.add("Phrases", s),
                                    grade=int(self.cfg.get("braille_grade", 2)))
            self.mode, self.status = "braille", "Braille — UEB grade 2"
        else:
            self.mode, self.braille = "library", None
            self.status = self.spec["title"]

    def _braille_key(self, k, pressed, t):
        kid = "S" if k in THUMBS else k
        ch = self.braille["res"].event(kid, pressed, t)
        if ch is not None:
            self.braille["ed"].chord(ch)

    # ---- Spell it ---------------------------------------------------------------
    def open_spell(self, target=None):
        """target None: words go to the compose buffer. "name" / "email" / "about": they go into that Who I am
        field, saved when Spell it is done (cancel or nothing typed = unchanged); an email teaches the word
        list nothing."""
        from spell import Speller, SpellDict
        from predict import WordPredictor
        c = self.cfg.get("spell", {})
        if self._spelldict is None:
            self._spelldict = SpellDict(WordPredictor(self.data_dir), skip_vowels=bool(c.get("skip_vowels", False)),
                                        adapt=bool(c.get("adapt", False)))
            # Tree words ("tree_words": keep | lower | hide; RESULTS 2026-12-03 "tree words"): kept by default since
            # 2026-12-10 -- with them lowered, "ho" put "how" on the 4th page at the bench (RESULTS 2026-12-10).
            self._spelldict.set_tree_words(self.tree_words(), c.get("tree_words", "keep"))
        sel = c.get("select", "SR")
        self.speller = Speller(self._spelldict, select=sel, back="SL" if sel == "SR" else "SR",
                               hold_ms=int(c.get("hold_ms", 350)), overlap_ms=int(c.get("overlap_ms", 120)),
                               learn=target != "email")
        self.mode, self.browse = "spell", None
        self.spell_target, self.spell_buf = target, []
        if target:
            self.status = f"{WHO_LABELS[target]}: spell it, left thumb when done"
            self._say_ui(f"{WHO_LABELS[target]}. Spell it, left thumb when done.")
        else:
            self.status = "Spell it: tap letters, right thumb = words, left = delete / done"
            self._say_ui("Spell it")

    def word_trees(self):
        """The word trees Settings > Word tree offers: the config's base tree, then the config's word_trees
        (2026-12-04: the audience research trees, AAC-Findability-Vocabulary-Research audiences/) whose built file exists."""
        out = [{"tree": self.base_default["tree"], "title": self.base_default.get("title", self.base_default["tree"])}]
        for t in self.cfg.get("word_trees", []):
            if t["tree"] != out[0]["tree"] and (self.libdir / "out" / f"{t['tree']}.json").exists():
                out.append({"tree": t["tree"], "title": t.get("title", t["tree"])})
        return out

    def _word_tree_title(self, name):
        return next((t["title"] for t in self.word_trees() if t["tree"] == name), name)

    def set_word_tree(self, name):
        """Use another word tree as the base layer, and remember it (config_chord.txt words =)."""
        if name == self.base_default["tree"]:
            new = self.base_default
        else:
            new = self._tree_spec(dict(self.base_default, tree=name, title=self._word_tree_title(name)))
        on_base = self.spec is self.base
        self.base = new
        if on_base:
            self.spec = self.base
            self.sel = HeldSelector(self._tree(self.base["tree"]), self.release_ms)
        self._spelldict = None                       # its tree words came from the old tree
        if self.settings is not None:
            self.settings.set("words", "" if name == self.base_default["tree"] else name)
        self.status = f"word tree: {self.base['title']}"

    def _next_word_tree(self):
        ts = [t["tree"] for t in self.word_trees()]
        i = ts.index(self.base["tree"]) if self.base["tree"] in ts else -1
        self.set_word_tree(ts[(i + 1) % len(ts)])

    def tree_words(self):
        """Single words the trees reach: the base tree and every list tree, with the user's placed words."""
        names = [self.base["tree"]] + [v["tree"] for v in self.lists.values() if "tree" in v]
        out = set()
        for n in names:
            try:
                tree = self._tree(n)
            except (OSError, ValueError, KeyError):
                continue
            for node in tree.nodes.values():
                t = (node.get("text") or node.get("label") or "").strip().lower()
                if t and " " not in t and t.replace("'", "").isalpha():
                    out.add(t)
        return out

    def _field_text(self):
        """The Who I am field being typed: an email joins with no spaces; punctuation joins its word."""
        if self.spell_target == "email":
            return "".join(t for t, _ in self.spell_buf)
        c = Compose()
        for t, kind in self.spell_buf:
            c.add(t[:1].upper() + t[1:] if self.spell_target == "name" else t, kind)
        return c.text()

    def _spell_events(self, evs):
        from spell import say_char
        for e in evs:
            kind = e[0]
            if kind == "word" and self.spell_target:
                self.spell_buf.append((e[1], e[2]))
                self.status = f"{WHO_LABELS[self.spell_target]}: {self._field_text()}"
                if self.cfg.get("echo", True) and self.speech:
                    self.interrupt(); self.speech.say(say_char(e[1]))
            elif kind == "word":
                self.compose.add(e[1], e[2])
                self.status = f"+ {e[1]}"
                if self.cfg.get("echo", True) and self.speech:
                    self.interrupt(); self.speech.say(say_char(e[1]))
                self.app.after_add()
            elif kind == "new":
                self.user.add(NEW_WORDS, e[1])
                self.status = f"+ {e[1]} (new word, kept for placing)"
            elif kind == "prompt":
                self.prompt(e[1])
            elif kind == "note":
                self.status = e[1]; self.prompt(e[1])
            elif kind in ("exit", "cancel") and self.spell_target:
                field, text = self.spell_target, self._field_text()
                self.mode, self.speller, self.spell_target, self.spell_buf = "library", None, None, []
                if kind == "exit" and text:
                    self.who.set(field, text)
                    said = f"{WHO_LABELS[field]} saved" + ("" if field == "email" else f": {text}")
                else:
                    said = f"{WHO_LABELS[field]} unchanged"
                self.status = said
                self._say_ui(said)
            elif kind in ("exit", "cancel"):
                if kind == "cancel":
                    for _ in range(min(e[1], len(self.compose.parts))):
                        self.compose.backspace()
                self.mode, self.speller = "library", None
                self.status = "Spell it cancelled" if kind == "cancel" else "Spell it done"
                self._say_ui(self.status)

    # ---- edit mode: place new words in the tree's categories -------------------------
    def new_words(self):
        return self.user.items(NEW_WORDS)

    def open_edit(self):
        words = self.new_words()
        if not words:
            self.status = "no new words: Spell it keeps the words you spell out"
            self._say_ui("No new words"); return
        self.spec = self.base
        self.sel = HeldSelector(self._tree(self.base["tree"]), self.release_ms)
        self.mode, self.browse, self.edit = "edit", None, {"words": words, "thumbs": set()}
        self._edit_prompt()

    def _edit_prompt(self):
        w = self.edit["words"][0]
        self.status = f"place “{w}”: hold to its category, release · right thumb skip · left done"
        self._say_ui(f"Place {w}. Hold keys to its category and let go.")

    def _edit_key(self, k, pressed, t):
        if self.swallow:
            if not self.down:
                self.swallow = False
            if k in DOTS and not pressed:
                self.sel.release(k, t)
            return
        if k in THUMBS:
            if pressed:
                if self.sel.active:                              # thumb during a sequence: cancel it
                    self.sel.cancel(); self.swallow = True; self.status = "cancelled"; return
                self.edit["thumbs"].add(k)
            elif not self.down & set(THUMBS):
                g, self.edit["thumbs"] = self.edit["thumbs"], set()
                w = self.edit["words"][0]
                if g == {"SL", "SR"}:
                    self.user.remove(NEW_WORDS, w)
                    self._edit_next(f"{w} dropped from new words")
                elif g == {"SR"}:
                    self.edit["words"].append(self.edit["words"].pop(0))
                    self._edit_next(f"{w} skipped", keep=True)
                elif g == {"SL"}:
                    self._edit_done()
            return
        evs = self.sel.press(k, t) if pressed else self.sel.release(k, t)
        for ev in evs:
            self._edit_sel(ev)

    def _edit_sel(self, ev):
        kind, arg = ev
        if kind == "commit":
            self._place(arg)
        elif kind == "reject":
            self.status = f"key {arg}: nothing here"
        elif kind in ("enter", "back"):
            node = self.sel.tree.node(arg) if arg else None
            self.status = node["label"] if node else ""

    def _place(self, path):
        tree, w = self.sel.tree, self.edit["words"][0]
        if (tree.node(path) or {}).get("kind") == "spell":       # Spell it opens a mode: nothing can live under it
            self.status = f"{w} can't go under Spell it"; self._say_ui(self.status); return
        kids = tree.children.get(tuple(path), {})
        here = " ".join(tree.labels(path))
        if any(tree.node(p)["label"].casefold() == w.casefold() for p in kids.values()):
            self.status = f"{w} is already under {here}"; self._say_ui(self.status); return
        free = [k for k in PLACE_ORDER if k not in kids]
        if not free:
            self.status = f"{here} is full: go one level deeper"; self._say_ui(self.status); return
        p = tuple(path) + (free[0],)
        tree.add(self._word_node("-".join(map(str, p)), w))
        self.additions.setdefault(self.base["tree"], []).append({"path": "-".join(map(str, p)), "text": w})
        tmp = self.data_dir / (ADDITIONS + ".tmp")
        tmp.write_text(json.dumps(self.additions, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.data_dir / ADDITIONS)
        self.user.remove(NEW_WORDS, w)
        if self._spelldict is not None:
            self._spelldict.tree.add(w.lower())                  # reachable by the tree now: lowered in Spell it
        self._edit_next(f"{w} placed under {tree.labels(path)[-1]}, keys {' '.join(map(str, p))}")

    def _edit_next(self, said, keep=False):
        if not keep:
            self.edit["words"].pop(0)
        if not self.edit["words"]:
            self._say_ui(said + ". No more new words.")
            return self._edit_done(silent=True, why=said)
        self.status = said
        w = self.edit["words"][0]
        self._say_ui(f"{said}. Place {w}.")
        self.status = f"place “{w}”: hold to its category, release · right thumb skip · left done"

    def _edit_done(self, silent=False, why="done placing words"):
        self.mode, self.edit = "library", None
        self.sel = HeldSelector(self._tree(self.base["tree"]), self.release_ms)
        self.status = why
        if not silent:
            self._say_ui("Done placing words")

    # ---- panel sleep ---------------------------------------------------------------
    def _activity(self, t):
        self.last_input = t
        if self.asleep:
            self._sleep(False)

    def _sleep(self, on):
        self.asleep = on
        fn = self.hooks.get("sleep")
        if fn:
            fn(on)
        if on:
            self.status = f"panel asleep after {sleep_label(self.settings.sleep_min)} idle"

    def wake(self, t=None):
        """Front end: the MCU rebooted (panel is awake again) or any other reason to restart the timer."""
        self.last_input = now_ms() if t is None else t
        self.asleep = False

    # ---- menu (encoder) ---------------------------------------------------------
    # Levels on a stack. "list": turn moves between items, press selects (an item opens a submenu, runs a
    # function, or starts adjusting a setting). "adjust" (Volume / Sleep / Screen): turn changes a candidate,
    # press stores it (settings.set -> config_chord.txt) and applies it. Volume is PREVIEWED live through the
    # player on every detent and spoken at that level; an exit without set (timeout, any key) puts the
    # player back to the stored value. Screen is applied only on set (a panel re-init per detent is noise).
    # Every action speaks (DECISIONS 2026-11-28): open, each detent, select, set, back, close, timeout.
    SETTING_NAMES = {"volume": "Volume", "sleep_min": "Sleep", "display": "Screen",
                     "visually_impaired": "Visually impaired", "keyboard": "Keyboard"}
    ONOFF_KEYS = ("visually_impaired", "keyboard")       # toggles: turn flips, press stores

    def _set_vi(self, on):
        self.settings.set("visually_impaired", "on" if on else "off")
        self.app.settings_changed()
        self.status = f"visually impaired {'on' if on else 'off'} saved"
        self._say_ui(f"Visually impaired {'on' if on else 'off'}", force=True)   # always heard: it changed

    def _settings_items(self):
        items = []
        if self.settings is not None:
            items.append({"label": f"Volume {self.settings.volume}", "tft": "Volume", "key": "volume"})
            items.append({"label": f"Sleep {self._sleep_words(self.settings.sleep_min)}", "tft": "Sleep", "key": "sleep_min"})
            items.append({"label": f"Screen {self.settings.display or 'auto'}", "tft": "Screen", "key": "display"})
            items.append({"label": f"Visually impaired {'on' if self.vi else 'off'}", "tft": "Vis.impaired",
                          "key": "visually_impaired"})
            items.append({"label": f"Keyboard {'on' if self.settings.keyboard else 'off'}", "tft": "Keyboard",
                          "key": "keyboard"})           # USB keyboard to the computer on the cable (hidkbd.py)
            st = self.settings
            items.append({"label": f"Start on {'Home' if st.start == 'home' else 'the last app used'}",
                          "tft": "Start on", "stay": lambda: st.set("start", "last" if st.start == "home" else "home"),
                          "rebuild": self._settings_items})
        if len(self.word_trees()) > 1:
            items.append({"label": f"Word tree, {self.base['title']}", "tft": "Word tree",
                          "stay": self._next_word_tree, "rebuild": self._settings_items})
        items.append({"label": "Who I am", "tft": "Who I am", "sub": self._who_items})
        return items + [{"label": "Back", "tft": "Back", "back": True}]

    def _who_items(self):
        """Settings > Who I am (T-Rex 2026-12-03). The email is never spoken here, only whether it is set."""
        w = self.who
        items = [{"label": f"Name, {w.get('name') or 'not set'}", "tft": "Name",
                  "fn": lambda: self.open_spell(target="name"), "say": False},
                 {"label": f"Email, {'set' if w.get('email') else 'not set'}", "tft": "Email",
                  "fn": lambda: self.open_spell(target="email"), "say": False},
                 {"label": f"About me, {'set' if w.get('about') else 'not set'}", "tft": "About me",
                  "fn": lambda: self.open_spell(target="about"), "say": False},
                 {"label": f"Share with others, {'on' if w.share else 'off'}", "tft": "Share",
                  "stay": lambda: w.set("share", not w.share), "rebuild": self._who_items},
                 {"label": "Read who I am", "tft": "Read it", "say": False,
                  "fn": lambda: self._say_ui(self.who.spoken())},
                 {"label": "Clear who I am", "tft": "Clear", "sub": lambda: [
                     {"label": "Yes, clear name, email and about me", "tft": "Yes, clear",
                      "stay": self.who.clear, "rebuild": self._who_items, "pop": True},
                     {"label": "No, keep them", "tft": "No", "back": True}]}]
        return items + [{"label": "Back", "tft": "Back", "back": True}]

    def _apps_items(self, group=None):
        """Apps submenu. Apps with a group (the three Perkins apps) sit in one entry that opens their own list
        (T-Rex 2026-11-28: "all under a Perkins top menu")."""
        items, groups = [], []
        for a in APPS.values():
            if not a.listed:
                continue
            if group is None and a.group:
                if a.group not in groups:
                    groups.append(a.group)
                    here = self.app and self.app.group == a.group
                    items.append({"label": a.group + (", current" if here else ""), "tft": a.group,
                                  "sub": (lambda g=a.group: self._apps_items(g))})
                continue
            if a.group != group:
                continue
            items.append({"label": a.name + (", current" if self.app and a.id == self.app.id else ""),
                          "tft": a.short, "app": a.id})
        return items + [{"label": "Back", "tft": "Back", "back": True}]

    def _top_items(self):
        items = []
        if not self.vi:                              # the way back for someone who cannot see the screen
            items.append({"label": "Visually impaired off, press to turn on", "tft": "VI off: on?", "vi_on": True})
        if self.app.id != "home":                    # press, press: Home from anywhere (2026-12-04)
            items.append({"label": "Home", "tft": "Home", "say": False, "fn": self.go_home})
        items.append({"label": "Apps", "tft": "Apps", "sub": self._apps_items})
        if self.settings is not None:
            items.append({"label": "Settings", "tft": "Settings", "sub": self._settings_items})
        items += self.app.menu_items()
        return items + [{"label": "Close menu", "tft": "Close", "close": True}]

    @staticmethod
    def _sleep_words(v):
        return "off" if not v else f"{v} minute{'s' if v != 1 else ''}"

    def _open_menu(self, t=None, quiet=False):
        items = self._top_items()
        self.menu = {"level": "list", "items": items, "i": 0, "t": now_ms() if t is None else t, "stack": [],
                     "key": None, "value": None, "orig": None}
        self.status = "menu: turn = move, press = select"
        if not quiet:
            self._say_ui(f"Menu, {items[0]['label']}", force=bool(items[0].get("vi_on")))

    def _menu_select(self, t):
        m = self.menu
        item = m["items"][m["i"]]
        if item.get("sub"):
            m["stack"].append((m["items"], m["i"]))
            m["items"], m["i"] = item["sub"](), 0
            self._say_ui(f"{item['label']}, {m['items'][0]['label']}")
            return
        if item.get("back"):
            if m["stack"]:
                m["items"], m["i"] = m["stack"].pop()
                self._say_ui(m["items"][m["i"]]["label"])
            return
        if item.get("close"):
            return self._close_menu(why="menu closed")
        if item.get("vi_on"):
            self.menu = None
            self._set_vi(True)
            return
        if item.get("stay"):                     # act and stay in the menu (a switch, a confirmed clear)
            item["stay"]()
            if item.get("pop") and m["stack"]:
                m["items"], m["i"] = m["stack"].pop()
            m["items"] = item["rebuild"]()
            m["i"] = min(m["i"], len(m["items"]) - 1)
            self._say_ui("Cleared. " + m["items"][m["i"]]["label"] if item.get("pop") else m["items"][m["i"]]["label"])
            return
        if "key" in item:
            m["level"], m["key"] = "adjust", item["key"]
            m["value"] = m["orig"] = getattr(self.settings, item["key"])
            self.status = {"volume": "volume: turn = change, press = set",
                           "sleep_min": "sleep: turn = change, press = set",
                           "keyboard": "keyboard: turn = choose, press = set"}.get(item["key"], "screen: turn = choose, press = set")
            self._say_ui(f"{self.SETTING_NAMES[item['key']]} {self._value_words(item['key'], m['value'])}, turn to change",
                         force=item["key"] == "visually_impaired")
            return
        self.menu = None
        if item.get("app"):
            if item["app"] == self.app.id:
                self._say_ui(f"{self.app.name}, already running")
            else:
                self.switch_app(item["app"])
            return
        if item.get("say", True):
            self._say_ui(item["label"])
        else:
            self.interrupt()                         # a silent item still cuts off the menu speech
        item["fn"]()

    def _value_words(self, key, v):
        if key in self.ONOFF_KEYS:
            return "on" if v in (True, "on") else "off"
        if key == "volume":
            return str(v)
        if key == "sleep_min":
            return self._sleep_words(v)
        return v or "auto"

    def _menu_adjust(self, d, t):
        m = self.menu
        if m["key"] == "volume":
            m["value"] = max(0, min(100, m["value"] + d))
            if self.player and hasattr(self.player, "set_level"):
                self.player.set_level(m["value"])                           # live preview: heard at that level
            self.status = f"volume {m['value']} (press to set)"
        elif m["key"] in self.ONOFF_KEYS:
            m["value"] = not m["value"]
            self.status = f"{self.SETTING_NAMES[m['key']].lower()} {'on' if m['value'] else 'off'} (press to set)"
            self._say_ui(self._value_words(m["key"], m["value"]), force=m["key"] == "visually_impaired")   # both values heard while choosing
            return
        elif m["key"] == "sleep_min":
            opts = list(SLEEP_OPTIONS)
            if m["value"] not in opts:                                      # a hand-edited value: step from the nearest option
                opts.append(m["value"]); opts.sort()
            m["value"] = opts[(opts.index(m["value"]) + d) % len(opts)]
            self.status = f"sleep {sleep_label(m['value'])} (press to set)"
        else:
            opts = list(DISPLAYS)
            m["value"] = opts[(opts.index(m["value"]) + d) % len(opts)]
            self.status = f"screen {m['value'] or 'auto'} (press to set)"
        self._say_ui(self._value_words(m["key"], m["value"]))

    def _menu_set(self):
        m = self.menu
        key, value = m["key"], m["value"]
        self.menu = None
        if key == "visually_impaired":
            return self._set_vi(bool(value))
        stored = self.settings.set(key, value)
        if key == "keyboard":
            self.status = f"keyboard {stored} saved"
        elif key == "volume":
            if self.player and hasattr(self.player, "set_level"):
                self.player.set_level(stored)
            self.status = f"volume {stored} saved"
        elif key == "sleep_min":
            self.status = f"sleep {sleep_label(stored)} saved"
        else:
            fn = self.hooks.get("display")
            if fn and stored:
                fn(stored)
            self.status = f"screen {stored or 'auto'} saved"
        self._say_ui(f"{self.SETTING_NAMES[key]} {self._value_words(key, stored)} saved")   # heard at the new volume

    def _close_menu(self, discard=False, why="menu closed"):
        m, self.menu = self.menu, None
        if m and discard and m["level"] == "adjust" and m["key"] == "volume" and m["orig"] is not None:
            if self.player and hasattr(self.player, "set_level"):
                self.player.set_level(m["orig"])                            # back to the stored volume
        self.status = why
        self._say_ui("Menu closed")

    def _rw(self, d):
        self.release_ms = max(40, min(600, self.release_ms + d))
        self.sel.release_ms = self.release_ms
        self.status = f"release window {self.release_ms} ms"

    def _menu_key(self, k, pressed):
        """Any key while the menu is open: close it, change nothing, and swallow the gesture."""
        if pressed and k in DOTS + THUMBS:
            self._close_menu(discard=True, why="menu closed, nothing changed")
            self.swallow = True

    def menu_view(self):
        """What a front end shows: {"items": [(label, selected)...], "i": int} or None."""
        m = self.menu
        if not m:
            return None
        if m["level"] == "adjust":
            shown = (m["value"] if m["key"] == "volume" else sleep_label(m["value"]) if m["key"] == "sleep_min"
                     else self._value_words(m["key"], m["value"]) if m["key"] in self.ONOFF_KEYS
                     else (m["value"] or "auto"))
            return {"items": [(f"{self.SETTING_NAMES[m['key']]}  ‹ {shown} ›   press to set", True)], "i": 0}
        return {"items": [(it["label"], i == m["i"]) for i, it in enumerate(m["items"])], "i": m["i"]}

    def menu_text(self):
        """Two short lines for the MCU's TFT (set_mode / set_status fields; the 128x160 panel fits
        ~10 and ~21 characters): None when the menu is closed."""
        m = self.menu
        if not m:
            return None
        if m["level"] == "adjust":
            if m["key"] == "volume":
                return (f"Volume {m['value']}", "turn adjust press set")
            if m["key"] == "sleep_min":
                return (f"Sleep {sleep_label(m['value'])}", "turn adjust press set")
            if m["key"] == "visually_impaired":
                return (f"VI {'on' if m['value'] else 'off'}", "turn choose press set")
            if m["key"] == "keyboard":
                return (f"Keyb {'on' if m['value'] else 'off'}", "turn choose press set")
            return (f"Scr {m['value'] or 'auto'}", "turn choose press set")
        return (m["items"][m["i"]]["tft"], f"menu {m['i'] + 1}/{len(m['items'])}  press=open")

    def tft_idle(self):
        """(mode, status or None) for the TFT when the menu is closed; None = the front end's default."""
        return self.app.tft_idle()

    # ---- view model for a front end ------------------------------------------------
    def view(self):
        tree = self.sel.tree
        path = list(self.sel.path)
        here = tree.node(path) if path else None
        kids = {k: tree.node(p) for k, p in self.sel.free_children().items()}
        return self.app.view({
            "mode": self.mode, "title": self.spec["title"], "base": self.base["title"],
            "nodes": len(tree), "path": path, "crumbs": tree.labels(path) if path else [],
            "here": here, "children": kids, "held": set(self.sel.held), "rejected": set(self.sel.rejected),
            "down": set(self.down), "compose": self.compose.text(), "pending": self.compose.pending,
            "status": self.status, "last": self.last_spoken, "release_ms": self.release_ms,
            "browse": self.browse_blocks() if self.mode == "browse" else None,
            "braille": self.braille, "menu": self.menu_view(),
            "spell": self.speller.view() if self.mode == "spell" and self.speller else None,
            "edit": self.edit["words"][0] if self.mode == "edit" and self.edit else None,
            "spell_target": (WHO_LABELS[self.spell_target], self._field_text()) if self.spell_target else None,
            "app": self.app.id, "app_name": self.app.name, "prompt": None,
        })
