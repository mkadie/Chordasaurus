"""The USB keyboard (aac/app/hidkbd.py) and its hook in the device host, without a board (T-Rex 2026-12-02).

What is pinned here: the FunctionFS descriptor blobs the kernel parses, the control-request answers a host sends
at enumeration, character -> report mapping, the daemon's enable/disable + typing path (through a plain file
standing in for ep1 and a real UDP socket on a free port), and device.py typing the DIFFERENCE of the app's line
after every key with Enter where the line is sent -- so the computer's text equals the device's line.
"""
import json, os, pathlib, socket, struct, sys, threading, time
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
import hidkbd                                   # noqa: E402
from hidkbd import (Control, Keyboard, KeyboardClient, REPORT_DESC, EV_BIND, EV_ENABLE, EV_DISABLE, EV_SETUP,
                    EV_UNBIND, descriptors, strings, parse_events, keycode, reports, percentiles)   # noqa: E402


# ---- descriptors ------------------------------------------------------------------------------------------
def test_descriptor_blob_has_the_v2_header_both_speeds_and_asks_for_the_interface_requests():
    d = descriptors()
    magic, length, flags, fs_count, hs_count = struct.unpack_from("<IIIII", d, 0)
    assert (magic, length) == (3, len(d)) and (fs_count, hs_count) == (3, 3)
    assert flags & 1 and flags & 2 and flags & 64          # FS, HS, ALL_CTRL_RECIP (GET_DESCRIPTOR(report) reaches us)
    body = d[20:]
    assert len(body) == 2 * (9 + 9 + 7)
    iface = body[:9]
    assert iface[1] == 0x04 and iface[4] == 1 and tuple(iface[5:8]) == (3, 1, 1)   # one endpoint; HID, boot, keyboard
    hid = body[9:18]
    assert hid[1] == 0x21 and struct.unpack_from("<H", hid, 7)[0] == len(REPORT_DESC)
    ep_fs, ep_hs = body[18:25], body[25 + 18:25 + 25]
    assert ep_fs[2] == 0x81 and ep_fs[3] == 0x03 and struct.unpack_from("<H", ep_fs, 4)[0] == 8   # IN 1, interrupt, 8 bytes
    assert ep_hs[6] == 7 and ep_fs[6] == 8                   # 2^(7-1) x 125 us = 8 ms; 8 ms


def test_strings_blob_is_one_english_string_and_the_report_descriptor_is_the_boot_keyboard():
    s = strings("kb")
    magic, length, n_str, n_lang = struct.unpack_from("<IIII", s, 0)
    assert (magic, length, n_str, n_lang) == (2, len(s), 1, 1) and struct.unpack_from("<H", s, 16)[0] == 0x0409
    assert s.endswith(b"kb\0")
    assert len(REPORT_DESC) == 63 and REPORT_DESC[:4] == bytes([0x05, 0x01, 0x09, 0x06]) and REPORT_DESC[-1] == 0xC0


def test_parse_events_splits_whole_events_and_decodes_setup_packets():
    setup = struct.pack("<BBHHH", 0x81, 0x06, 0x2200, 0, 63) + bytes([EV_SETUP, 0, 0, 0])
    enable = bytes(8) + bytes([EV_ENABLE, 0, 0, 0])
    evs = parse_events(enable + setup + b"\x00\x00\x00")       # a trailing partial read is ignored
    assert evs == [(EV_ENABLE, None), (EV_SETUP, (0x81, 0x06, 0x2200, 0, 63))]


# ---- control requests -------------------------------------------------------------------------------------
def test_control_answers_what_a_host_asks_at_enumeration():
    c = Control()
    assert c.setup(0x81, 0x06, 0x2200, 0, 63) == ("write", REPORT_DESC)          # GET_DESCRIPTOR(report)
    assert c.setup(0x81, 0x06, 0x2200, 0, 20) == ("write", REPORT_DESC[:20])     # short read honoured
    assert c.setup(0x81, 0x06, 0x2100, 0, 9) == ("write", hidkbd.hid_descriptor())
    assert c.setup(0x21, 0x0A, 0x0000, 0, 0) == ("read", 0) and c.idle == 0     # SET_IDLE: acknowledge
    assert c.setup(0x21, 0x0B, 0x0000, 0, 0) == ("read", 0) and c.protocol == 0  # SET_PROTOCOL boot
    assert c.setup(0xA1, 0x03, 0, 0, 1) == ("write", b"\x00")                    # GET_PROTOCOL reports it
    assert c.setup(0xA1, 0x01, 0x0100, 0, 8) == ("write", bytes(8))              # GET_REPORT: all keys up
    assert c.setup(0x21, 0x09, 0x0200, 0, 1) == ("read", 1)                      # SET_REPORT: the LED byte
    c.received(0x09, b"\x02"); assert c.leds == 2                                # Caps Lock lit on the host
    assert c.setup(0x81, 0x06, 0x0300, 0, 4) == ("stall",)                       # a string descriptor is not ours
    assert c.setup(0xA1, 0x07, 0, 0, 1) == ("stall",)                            # unknown class request
    assert c.setup(0x01, 0x0B, 0, 0, 0) == ("stall",)                            # standard OUT to the interface


# ---- characters -> reports ----------------------------------------------------------------------------------
def test_keycodes_follow_the_us_boot_layout():
    assert keycode("a") == (0, 4) and keycode("z") == (0, 29) and keycode("A") == (2, 4)
    assert keycode("1") == (0, 30) and keycode("0") == (0, 39) and keycode("!") == (2, 30)
    assert keycode(" ") == (0, 44) and keycode("\n") == (0, 40) and keycode("\b") == (0, 42) and keycode("\t") == (0, 43)
    assert keycode("'") == (0, 52) and keycode('"') == (2, 52) and keycode("?") == (2, 56)
    assert keycode("é") is None and keycode("⠁") is None


def test_reports_press_then_release_every_character_and_count_what_cannot_be_typed():
    reps, skipped = reports("Hi!\n")
    assert len(reps) == 8 and skipped == []
    assert reps[0] == bytes([2, 0, 11, 0, 0, 0, 0, 0]) and reps[1] == bytes(8)    # Shift+h, release
    assert reps[2] == bytes([0, 0, 12, 0, 0, 0, 0, 0])                           # i
    assert reps[4] == bytes([2, 0, 30, 0, 0, 0, 0, 0]) and reps[6] == bytes([0, 0, 40, 0, 0, 0, 0, 0])
    reps, _ = reports("ll")
    assert len(reps) == 4 and reps[0] == reps[2]                                 # a release between: two letters
    reps, skipped = reports("café ’x…")
    assert skipped == ["é"] and len(reps) // 2 == len("caf 'x...")           # look-alikes typed, é skipped


def test_percentiles_are_order_statistics_not_means():
    assert percentiles([1, 1, 1, 1, 1, 1, 1, 1, 1, 100]) == {"p50": 1, "p95": 100}
    assert percentiles([]) == {"p50": None, "p95": None}


# ---- the daemon, with a file for ep1 and a real UDP socket -------------------------------------------------
def _free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]; s.close()
    return port


def test_daemon_types_only_while_enabled_and_answers_ping(tmp_path):
    (tmp_path / "ep1").write_bytes(b"")
    kb = Keyboard(mount=str(tmp_path), port=_free_port(), log=lambda s: None)
    threading.Thread(target=kb._udp_loop, daemon=True).start()
    threading.Thread(target=kb._typist_loop, daemon=True).start()
    c = KeyboardClient(kb.port)
    deadline = time.time() + 3
    while c.status() is None and time.time() < deadline:
        time.sleep(0.05)
    st = c.status()
    assert st and st["enabled"] is False and st["bound"] is False
    c.type("abc")                                                 # no computer: dropped, counted, never typed later
    time.sleep(0.2)
    assert c.status()["dropped"] == 3 and (tmp_path / "ep1").read_bytes() == b""
    assert kb.handle_event(EV_BIND, None) == "bind" and kb.handle_event(EV_ENABLE, None) == "enable"
    assert kb.enabled and kb.ep1 is not None
    c.type("Hi\n")
    deadline = time.time() + 3
    while c.status()["typed"] < 3 and time.time() < deadline:
        time.sleep(0.05)
    st = c.status()
    assert st["typed"] == 3 and st["n"] == 1 and st["lat_ms"]["p50"] is not None
    assert (tmp_path / "ep1").read_bytes() == b"".join(reports("Hi\n")[0])
    kb.handle_event(EV_DISABLE, None)
    assert not kb.enabled and kb.ep1 is None
    kb.handle_event(EV_ENABLE, None); kb.handle_event(EV_UNBIND, None)
    assert not kb.bound and kb.ep1 is None
    kb.stop.set()


# ---- the device host: typing the difference -----------------------------------------------------------------
pytest.importorskip("louis")
from device import Device                      # noqa: E402
from settings import Settings, FILENAME        # noqa: E402

CFG = json.loads((pathlib.Path(__file__).parent.parent / "aac" / "app" / "configs" / "hs10k.json").read_text())
LETTER = {"c": (1, 4), "a": (1,), "t": (2, 3, 4, 5), "s": (2, 3, 4), "h": (1, 2, 5), "e": (1, 5)}


class Rec:
    def __init__(self):
        self.said, self.log = [], []

    def say(self, t):
        self.said.append(t); self.log.append(("say", t))

    def stop(self):
        self.log.append(("stop", None))


class FakeKeyboard:
    def __init__(self):
        self.typed = []

    def type(self, text):
        self.typed.append(text)

    def screen(self):
        """What the computer shows after everything typed so far."""
        out = ""
        for s in self.typed:
            for ch in s:
                out = out[:-1] if ch == "\b" else out + ch
        return out


def make(tmp_path, app="perkins", keyboard="on", send="select"):
    st = Settings(tmp_path / FILENAME)
    st.set("app", app); st.set("keyboard", keyboard); st.set("keyboard_send", send)
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=st)
    d.keyboard = FakeKeyboard()
    return d, st


class Clock:
    def __init__(self):
        self.t = 1000

    def __call__(self, dt=20):
        self.t += dt
        return self.t


def chord(d, keys, clk):
    for k in keys:
        d.key(k, True, clk())
    for k in keys:
        d.key(k, False, clk())


def test_perkins_types_the_line_as_it_grows_with_backspace_and_enter(tmp_path):
    d, st = make(tmp_path)
    clk = Clock()
    for ch in "cat":
        chord(d, LETTER[ch], clk)
    assert d.keyboard.screen() == d.app.line() == "cat"
    chord(d, ("SL",), clk)                              # space
    assert d.keyboard.screen() == d.app.line() == "cat "
    chord(d, (7,), clk)                                 # backspace: the computer gets Backspace, not a retype
    assert d.keyboard.typed[-1] == "\b" and d.keyboard.screen() == "cat"
    chord(d, (8,), clk)                                 # enter: the line is spoken and sent; the computer gets Enter
    assert d.keyboard.typed[-1] == "\n" and d.app.line() == "" and d.keyboard.screen() == "cat\n"
    assert not d.enter_pending


def test_grade_two_contractions_come_out_right_because_the_difference_is_typed(tmp_path):
    """Grade 2: ⠉ alone back-translates to "can"; adding ⠁⠞ makes it "cat". The computer must end with "cat"."""
    d, st = make(tmp_path)
    clk = Clock()
    chord(d, LETTER["c"], clk)
    first = d.app.line()
    assert d.keyboard.screen() == first
    for ch in "at":
        chord(d, LETTER[ch], clk)
    assert d.keyboard.screen() == d.app.line() == "cat"


def test_keyboard_off_types_nothing_and_the_setting_defaults_off(tmp_path):
    d, st = make(tmp_path, keyboard="off")
    assert Settings(tmp_path / FILENAME).keyboard is False
    clk = Clock()
    for ch in "cat":
        chord(d, LETTER[ch], clk)
    chord(d, (8,), clk)
    assert d.keyboard.typed == [] and not d.enter_pending
    assert Settings(tmp_path / "other" / FILENAME).keyboard is False     # first run: off


def test_switching_app_from_the_menu_never_types_the_other_apps_line(tmp_path):
    d, st = make(tmp_path)
    clk = Clock()
    for ch in "cat":
        chord(d, LETTER[ch], clk)
    typed = list(d.keyboard.typed)
    d.encoder("ENC_PRESS", clk())                        # menu open (Home first since 2026-12-04)
    while d.menu["items"][d.menu["i"]]["label"] != "Apps":
        d.encoder("ENC_DOWN", clk())
    d.encoder("ENC_PRESS", clk())                        # Apps list ... pick Test Hardware App instead
    items = [it["label"] for it in d.menu["items"]]
    while not d.menu["items"][d.menu["i"]]["label"].startswith("Test Hardware"):
        d.encoder("ENC_DOWN", clk())
    d.encoder("ENC_PRESS", clk())
    assert d.app.id == "test_hardware" and d.keyboard.typed == typed, items


def test_immediate_send_types_each_committed_word_and_sending_presses_enter(tmp_path):
    d, st = make(tmp_path, app="test_hardware", send="immediate")
    d._typing(lambda: d.compose.add("hello"))
    d._typing(lambda: d.compose.add("world"))
    assert d.keyboard.typed == ["hello", " world"]
    d._typing(d.speak_compose)                           # two parts: Say / Save / Both pending -> nothing yet
    assert d.keyboard.typed == ["hello", " world"] and d.compose.pending
    d._typing(lambda: d._choose(1))                      # Say
    assert d.keyboard.typed[-1] == "\n" and d.keyboard.screen() == "hello world\n"


def test_the_keyboard_setting_is_in_the_settings_menu_and_round_trips(tmp_path):
    d, st = make(tmp_path, keyboard="off")
    t = 0
    d.encoder("ENC_PRESS", t)
    while not d.menu["items"][d.menu["i"]]["label"].startswith("Settings"):
        d.encoder("ENC_DOWN", t)
    d.encoder("ENC_PRESS", t)
    keys = [it.get("key") for it in d.menu["items"]]          # Start on / Word tree / Who I am follow (2026-12-04)
    assert keys[keys.index("visually_impaired") + 1] == "keyboard" and d.menu["items"][-1]["label"] == "Back"
    while not d.menu["items"][d.menu["i"]]["label"].startswith("Keyboard"):
        d.encoder("ENC_DOWN", t)
    assert d.speech.said[-1] == "Keyboard off"
    d.encoder("ENC_PRESS", t)
    assert d.menu["level"] == "adjust" and d.speech.said[-1] == "Keyboard off, turn to change"
    assert d.menu_text() == ("Keyb off", "turn choose press set")
    d.encoder("ENC_DOWN", t)
    assert d.speech.said[-1] == "on" and d.menu_view()["items"][0][0].startswith("Keyboard  ‹ on ›")
    d.encoder("ENC_PRESS", t)
    assert d.menu is None and d.speech.said[-1] == "Keyboard on saved"
    assert st.keyboard is True and Settings(tmp_path / FILENAME).keyboard is True and d.keyboard_on()
    assert "keyboard = on" in (tmp_path / FILENAME).read_text()


# ---- keyboard_send = select (the default): outside Perkins / braille mode only the right thumb sends -------------
# T-Rex 2026-12-02: "it won't send chords until you press the last button which should be one of the thumb buttons
# when not in Perkins Braille mode".

def test_select_is_the_default_and_junk_falls_back_to_it(tmp_path):
    assert Settings(tmp_path / "fresh" / FILENAME).keyboard_send == "select"
    (tmp_path / "junk").mkdir()
    (tmp_path / "junk" / FILENAME).write_text("keyboard_send = sometimes\n")
    assert Settings(tmp_path / "junk" / FILENAME).keyboard_send == "select"
    make(tmp_path)                                      # make() saves the settings file
    assert "keyboard_send = select" in (tmp_path / FILENAME).read_text()


def test_select_types_nothing_until_the_right_thumb_then_the_whole_line_and_enter(tmp_path):
    d, st = make(tmp_path, app="test_hardware")
    clk = Clock()
    d._typing(lambda: d.compose.add("hello"))
    d._typing(lambda: d.compose.add("world"))
    assert d.keyboard.typed == []                       # chosen words wait on the device
    chord(d, ("SL",), clk)                              # left thumb: backspace on the device only
    assert d.keyboard.typed == [] and d.compose.text() == "hello"
    d._typing(lambda: d.compose.add("there"))
    chord(d, ("SR",), clk)                              # right thumb: the last button -- spoken AND sent
    assert d.keyboard.typed == ["hello there\n"] and d.keyboard.screen() == "hello there\n"
    assert d.speech.said[-1] == "hello there" and not d.compose.parts and not d.compose.pending
    assert not d.enter_pending and d.sent_text is None


def test_select_single_word_sends_on_the_right_thumb(tmp_path):
    d, st = make(tmp_path, app="test_hardware")
    clk = Clock()
    d._typing(lambda: d.compose.add("school"))
    assert d.keyboard.typed == []
    chord(d, ("SR",), clk)
    assert d.keyboard.typed == ["school\n"]


def test_select_clearing_with_both_thumbs_sends_nothing(tmp_path):
    d, st = make(tmp_path, app="test_hardware")
    clk = Clock()
    d._typing(lambda: d.compose.add("oops"))
    d.key("SL", True, clk()); d.key("SR", True, clk()); d.key("SL", False, clk()); d.key("SR", False, clk())
    assert d.keyboard.typed == [] and not d.compose.parts


def test_select_keeps_perkins_and_braille_mode_typing_as_you_go(tmp_path):
    d, st = make(tmp_path)                              # perkins, keyboard_send = select
    clk = Clock()
    for ch in "cat":
        chord(d, LETTER[ch], clk)
    assert d.keyboard.screen() == "cat"
    (tmp_path / "b").mkdir()
    d2, _ = make(tmp_path / "b", app="test_hardware")
    d2.set_mode("braille")
    assert d2.app.types_as_you_go() and not d2.keyboard_select()
    d2.set_mode("library")
    assert d2.keyboard_select()


def test_select_chords_ordered_types_what_the_right_thumb_executes(tmp_path):
    d, st = make(tmp_path, app="chords_ordered")
    clk = Clock()
    d.key(1, True, clk()); d.key(1, False, clk())      # pick group 1: nothing typed
    assert d.keyboard.typed == []
    while d.app.node.kids:                              # down to a leaf, still nothing typed
        d.key(1, True, clk()); d.key(1, False, clk())
    assert d.keyboard.typed == []
    word = d.app.node.text
    chord(d, ("SR",), clk)                              # execute: spoken and sent
    assert d.keyboard.typed == [word + "\n"] and d.speech.said[-1] == word


def test_immediate_chords_ordered_still_types_nothing_extra(tmp_path):
    d, st = make(tmp_path, app="chords_ordered", send="immediate")
    clk = Clock()
    d.key(1, True, clk()); d.key(1, False, clk())
    chord(d, ("SR",), clk)
    assert d.keyboard.typed == []                       # immediate types the line diff; this app has no line
