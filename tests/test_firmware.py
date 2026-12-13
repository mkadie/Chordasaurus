"""The firmware's pin table is generated from the schematic; its Bridge contract is shared with
the Python relay and the desktop key source; its debounce is part of the latency budget.
None of this needs a board. The compile check needs arduino-cli + the UNO Q core and is opt-in."""
import os, pathlib, re, shutil, subprocess, sys
import pytest

ROOT = pathlib.Path(__file__).parent.parent
APP = ROOT / "app" / "chord-braille"
SK = ROOT / "firmware" / "chord-braille"     # moved out of the App Lab app 2026-11-19: the daemon must not reflash it (RESULTS 14:03)
sys.path.insert(0, str(ROOT / "hw"))
try:
    import gen_pins_h                                       # noqa: E402  (not in the public repository)
except ImportError:
    gen_pins_h = None


@pytest.mark.skipif(gen_pins_h is None, reason="the pin generator is in the development repository only")
def test_pins_h_is_generated_from_the_pinmap():
    assert (SK / "pins.h").read_text() == gen_pins_h.render(), "run hw/gen_pins_h.py"


def test_firmware_uses_no_literal_pin_numbers():
    """Every pin reference in the sketch goes through pins.h, so the schematic stays the truth."""
    for f in SK.glob("*.h"):
        if f.name in ("pins.h", "font5x7.h"):
            continue
        src = f.read_text()
        assert not re.search(r"\b(pinMode|digitalWrite|digitalRead|attachInterrupt)\s*\(\s*D\d+", src), f.name
    src = (SK / "chord-braille.ino").read_text()
    assert not re.search(r"\b(pinMode|digitalWrite|digitalRead)\s*\(\s*D\d+", src)


def test_debounce_is_within_the_latency_budget():
    """DEBOUNCE_MS consecutive 1 ms samples. The board RC already costs ~12 ms on release; the
    software must not add more than 5 ms (PLAN.md 'Latency'). Change this number consciously."""
    m = re.search(r"#define DEBOUNCE_MS (\d+)", (SK / "keys.h").read_text())
    assert m and 1 <= int(m.group(1)) <= 5, m


def test_bridge_contract_is_the_same_on_all_three_sides():
    """Names the sketch notifies == names python/main.py provides; names python/main.py accepts
    as commands == names the sketch provides == names bridge_keys may send."""
    ino = (SK / "chord-braille.ino").read_text()
    relay = (APP / "python" / "main.py").read_text()
    notified = set(re.findall(r'(?:Bridge\.notify|BNOTIFY)\("(\w+)"', ino))   # BNOTIFY: guarded notify, firmware 0.2.0
    provided_by_relay = set(re.findall(r'Bridge\.provide\("(\w+)"', relay))
    assert notified == provided_by_relay == {"key", "encoder", "encoder_sw", "boot"}
    provided_by_fw = set(re.findall(r'(?:Bridge\.provide(?:_safe)?|BIND)\("(\w+)"', ino))   # BIND: verified bind, firmware 0.3.1
    relay_cmds = set(re.findall(r'"(\w+)"', re.search(r"CMDS = \{([^}]*)\}", relay).group(1)))
    assert relay_cmds <= provided_by_fw, provided_by_fw - relay_cmds
    assert {"set_status", "set_mode", "haptic", "backlight", "flip", "bottom_enable", "amp_enable"} <= relay_cmds
    assert 'Bridge.call("get_info")' in relay and ('Bridge.provide_safe("get_info"' in ino or 'BIND("get_info"' in ino)   # boardcheck relies on it


def test_bridge_handlers_only_file_requests_for_loop():
    """Bridge handlers run on the RouterBridge update thread (its update() fetches every request
    untagged; the zephyr core never calls update_safe()), so a handler that draws, or assigns the
    strings loop() is drawing, races the loop. MEASURED 2026-11-21 23:20 / 2026-11-22: garbled and
    skipped redraws while the encoder menu sent a set_mode per detent. Firmware 0.3.1 rule: a handler
    only records a request under req_lock; loop()'s apply_requests() does the work."""
    ino = (SK / "chord-braille.ino").read_text()
    block = ino[ino.index("// ---- Bridge handlers"):ino.index("static void redraw_all()")]
    assert "k_mutex_lock(&req_lock" in block
    forbidden = re.compile(r"draw_static|draw_dynamic|draw_keys|st7789::(reinit|set_rotation|raw|fill_rect|clear|draw_)"
                           r"|drv2605::play|\b(mode_text|status_text|last_event)\s*=")
    assert not forbidden.search(block), forbidden.search(block).group(0)
    # and the loop thread really applies them
    loop = ino[ino.index("void loop()"):]
    assert "apply_requests();" in loop and "if (dirty) { draw_dynamic(); dirty = false; }" in loop


def test_bridge_handshake_is_guarded():
    """MEASURED 2026-11-22/23 (RESULTS): two cold boots lost $/reset and Bridge.begin() hung for the
    whole boot. The handshake must start only after a settle delay and be covered by a reset timer."""
    ino = (SK / "chord-braille.ino").read_text()
    entry = ino[ino.index("static void bridge_entry("):ino.index("static void mco1_off()")]
    assert "k_msleep(LINUX_READY_SETTLE_MS)" in entry
    assert entry.index("hs_started_ms = millis()") < entry.index("Bridge.begin()")
    assert "atomic_set(&bridge_up, 1)" in entry
    loop = ino[ino.index("void loop()"):]
    assert "hs_started_ms && !bridge_ready()" in loop and "NVIC_SystemReset()" in loop


def test_key_table_covers_all_eighteen_keys_once():
    src = (SK / "pins.h").read_text()
    rows = re.findall(r"\{\s*(\d+),\s*(D\d+)\s*,\s*KEY_SET_(TOP|BOT),\s*(\d+),", src)
    assert len(rows) == 18 and len({r[1] for r in rows}) == 18
    assert sorted(int(r[3]) for r in rows if r[2] == "TOP") == list(range(1, 11))
    assert sorted(int(r[3]) for r in rows if r[2] == "BOT") == list(range(1, 9))


def test_sketch_profile_targets_the_uno_q():
    y = (SK / "sketch.yaml").read_text()
    assert "fqbn: arduino:zephyr:unoq" in y and "arduino:zephyr" in y


@pytest.mark.skipif(not (shutil.which("arduino-cli") and os.environ.get("CHORD_BRAILLE_COMPILE")),
                    reason="set CHORD_BRAILLE_COMPILE=1 with arduino-cli + the UNO Q core installed")
def test_firmware_compiles_for_the_uno_q():
    libs = pathlib.Path.home() / "Arduino" / "libraries"
    cmd = ["arduino-cli", "compile", "--fqbn", "arduino:zephyr:unoq"]
    for l in ("Arduino_RouterBridge", "Arduino_RPClite", "MsgPack", "ArxContainer", "ArxTypeTraits", "DebugLog"):
        cmd += ["--library", str(libs / l)]
    r = subprocess.run(cmd + [str(SK)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
