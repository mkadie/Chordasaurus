"""The encoder menu (device.py) and the settings file it writes (settings.py). 2026-11-21, user's spec:
press to enter, press to select, turn to change, press to set and store in config_chord.txt (screen
selection in the same file); 10 s without the encoder, or any key, exits without changing anything.
2026-11-28 (DECISIONS "Apps and the encoder"): the top level is Apps, Settings (Volume, Sleep, Screen,
Back), the app's items, Close -- and every encoder action is spoken (tests/test_apps.py checks that). And the volume scale behind it (speech.volume_params):
70 = today's EQ 1.0, 80 / 90 / 100 = EQ 0.5 / 0.25 / 0 with the limiter at +4 dB, below 70 -0.5 dB
per step -- measured RESULTS 2026-11-21 14:20-15:05. No pygame, no hardware."""
import json, math, pathlib, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
from device import Device, MENU_TIMEOUT_MS   # noqa: E402
from settings import Settings, FILENAME, DISPLAYS, SLEEP_OPTIONS   # noqa: E402
from speech import volume_params, shape, Player               # noqa: E402

CFG = json.loads((pathlib.Path(__file__).parent.parent / "aac" / "app" / "configs" / "hs10k.json").read_text())


class Rec:
    def __init__(self):
        self.said, self.stops = [], 0

    def say(self, t):
        self.said.append(t)

    def stop(self):
        self.stops += 1


class FakePlayer:
    def __init__(self):
        self.levels = []

    def set_level(self, v):
        self.levels.append(v)
        return volume_params(v)


def make(tmp_path, volume=None):
    st = Settings(tmp_path / FILENAME)
    if volume is not None:
        st.set("volume", volume)
    d = Device(CFG, speech=Rec(), data_dir=tmp_path, log=False, settings=st)
    d.player = FakePlayer()
    return d, st


def settings_menu(d, t):
    """Press (menu opens on Home), turn past Apps to Settings, press: the settings submenu, on Volume."""
    d.encoder("ENC_PRESS", t); turn(d, 2, t); d.encoder("ENC_PRESS", t)
    assert d.menu["items"][0]["key"] == "volume"


def turn(d, n, t):
    for _ in range(abs(n)):
        d.encoder("ENC_DOWN" if n > 0 else "ENC_UP", t)      # clockwise = ENC_DOWN (bridge_keys), = louder in Volume


# ---- settings file -----------------------------------------------------------------------------

def test_settings_defaults_first_run_and_round_trip(tmp_path):
    st = Settings(tmp_path / FILENAME)
    assert st.first_run and st.volume == 90 and st.display == ""
    assert not (tmp_path / FILENAME).exists()                 # nothing written until asked
    st.set("volume", 73); st.set("display", "st7735g")
    again = Settings(tmp_path / FILENAME)
    assert not again.first_run and again.volume == 73 and again.display == "ST7735G"
    text = (tmp_path / FILENAME).read_text()
    assert "volume = 73" in text and "display = ST7735G" in text and text.startswith("#")


def test_settings_tolerate_hand_edits_and_keep_unknown_keys(tmp_path):
    p = tmp_path / FILENAME
    p.write_text("volume=140\n# a note\ndisplay = nonsense\nfavourite_colour = blue\n")
    st = Settings(p)
    assert st.volume == 100 and st.display == ""               # clamped, cleaned
    st.set("volume", -3)
    assert st.volume == 0
    assert "favourite_colour = blue" in p.read_text()           # survived the rewrite
    p.write_text("volume = abc\n")
    assert Settings(p).volume == 90                             # garbage -> default, never a crash


# ---- the volume scale ----------------------------------------------------------------------------

def test_volume_anchors_match_the_measured_scale():
    assert volume_params(70) == {"eq": 1.0, "limiter_db": 4.0, "atten_db": 0.0, "player_volume": 0.8}
    assert volume_params(80)["eq"] == 0.5 and volume_params(90)["eq"] == 0.25 and volume_params(100)["eq"] == 0.0
    assert volume_params(75)["eq"] == 0.75 and volume_params(95)["eq"] == 0.125
    p60 = volume_params(60)
    assert p60["eq"] == 1.0 and p60["atten_db"] == 5.0
    assert abs(p60["player_volume"] - 0.8 * 10 ** (-5 / 20)) < 1e-3
    assert volume_params(0)["atten_db"] == 35.0 and volume_params(150)["eq"] == 0.0 and volume_params(-5)["atten_db"] == 35.0


def test_the_scale_is_monotonic_and_never_passes_the_ceiling():
    """A speech-shaped signal (a quiet 400 Hz body with loud 1.5 / 2.5 kHz bursts -- the EQ-cut band where
    the 23 mm driver is ~20 dB more sensitive) through the real pipeline at every menu step. Below 70 the
    level moves in exact 0.5 dB steps; from 70 up the 1-3 kHz band (what the measurement found carries the
    loudness, RESULTS 2026-11-21 15:05) rises with every step while the limiter holds the digital peak under
    its -3 dBFS ceiling (times pygame's 0.8) -- the clipping guarantee. A steady full-scale tone would NOT
    show this (the limiter would eat the EQ gain): the body-under-the-peaks shape is the point."""
    rate = 22050
    t = np.arange(int(rate * 0.6)) / rate
    burst = ((t % 0.2) < 0.05).astype(float)
    x = (4000 * np.sin(2 * math.pi * 400 * t)
         + burst * (14000 * np.sin(2 * math.pi * 1500 * t) + 12000 * np.sin(2 * math.pi * 2500 * t))).astype(np.int16)

    def band_db(y, lo, hi):
        S = np.abs(np.fft.rfft(y)); f = np.fft.rfftfreq(len(y), 1 / rate); m = (f >= lo) & (f <= hi)
        return 20 * math.log10(np.sqrt(np.mean(S[m] ** 2)) + 1e-9)

    rms, band = [], []
    for v in range(0, 101, 5):
        p = volume_params(v)
        y = shape(x, rate, lowpass_hz=0, lead_ms=0, eq=p["eq"], limiter_db=p["limiter_db"]).astype(float) * p["player_volume"]
        rms.append(20 * math.log10(np.sqrt(np.mean(y ** 2))))
        band.append(band_db(y, 1000, 3000))
        assert np.abs(y).max() <= 32767 * 10 ** (-3 / 20) * 0.8 + 1, v   # ceiling, then pygame's 0.8 (or less)
    assert all(b > a for a, b in zip(band, band[1:])), band             # louder at every step
    assert all(b >= a - 0.05 for a, b in zip(rms, rms[1:])), rms          # never quieter overall
    steps = [b - a for a, b in zip(rms, rms[1:14])]                      # 0..65: five menu steps = 2.5 dB each
    assert all(abs(d - 2.5) < 0.05 for d in steps), steps
    assert band[-1] - band[14] > 10                                       # 100 vs 70: the measured +16 dB lever


def test_player_level_sets_the_per_word_params_without_a_mixer():
    pl = Player(use_pygame=False)
    assert pl.level is None and pl.params == {} and pl.volume == 0.8
    p = pl.set_level(90)
    assert pl.level == 90 and p["eq"] == 0.25 and pl.params is p and pl.volume == 0.8
    pl.set_level(50)
    assert pl.volume < 0.3 and pl.params["eq"] == 1.0


# ---- the menu state machine -----------------------------------------------------------------------

def test_press_opens_the_menu_on_apps_then_settings_holds_volume_sleep_screen(tmp_path):
    d, st = make(tmp_path)
    turn(d, 3, 0)
    assert d.menu is None and d.player.levels == [] and d.speech.said == []   # rotation outside the menu: nothing
    d.encoder("ENC_PRESS", 100)
    assert d.menu and d.menu["level"] == "list" and d.menu["i"] == 0
    assert [it["label"] for it in d.menu["items"][:3]] == ["Home", "Apps", "Settings"]   # 2026-12-04: + Home
    assert d.menu_text() == ("Home", "menu 1/11  press=open")   # 2026-12-03: + Spell it, Place new words
    assert d.speech.said[-1] == "Menu, Home"
    turn(d, 2, 200)
    assert d.menu_text()[0] == "Settings" and d.speech.said[-1] == "Settings"
    d.encoder("ENC_PRESS", 250)
    assert [it.get("key") for it in d.menu["items"]] == ["volume", "sleep_min", "display", "visually_impaired",
                                                         "keyboard", None, None, None, None]
    assert d.menu["items"][5]["label"] == "Start on Home"               # 2026-12-04
    assert d.menu["items"][6]["label"] == "Word tree, High school words"   # 2026-12-04: hs10k has word_trees
    assert d.menu["items"][7]["label"] == "Who I am"                    # 2026-12-03
    assert d.menu_view()["items"][0] == ("Volume 90", True)
    assert d.menu_text() == ("Volume", "menu 1/9  press=open")
    assert d.speech.said[-1] == "Settings, Volume 90"
    turn(d, 1, 300); assert d.menu_text()[0] == "Sleep"
    turn(d, 1, 310); assert d.menu_text()[0] == "Screen"
    turn(d, 1, 315); assert d.menu_text()[0] == "Vis.impaired"
    turn(d, 1, 316); assert d.menu_text()[0] == "Keyboard" and d.speech.said[-1] == "Keyboard off"   # USB keyboard, 2026-12-02
    turn(d, 1, 317); assert d.menu_text()[0] == "Start on"
    turn(d, 1, 318); assert d.menu_text()[0] == "Word tree"
    turn(d, 1, 319); assert d.menu_text()[0] == "Who I am"
    turn(d, 1, 320); assert d.menu_text()[0] == "Back" and d.speech.said[-1] == "Back"
    d.encoder("ENC_PRESS", 330)                                 # Back: the top level again, on Settings
    assert d.menu_text()[0] == "Settings" and d.speech.said[-1] == "Settings"


def test_select_adjust_set_stores_and_speaks(tmp_path):
    d, st = make(tmp_path)
    settings_menu(d, 0)
    d.encoder("ENC_PRESS", 100)                                 # select Volume
    assert d.menu["level"] == "adjust" and d.menu["value"] == 90
    assert d.menu_text() == ("Volume 90", "turn adjust press set")
    assert d.speech.said[-1] == "Volume 90, turn to change"
    turn(d, 3, 200)                                             # clockwise: louder
    assert d.menu["value"] == 93 and d.player.levels == [91, 92, 93]    # previewed live on every detent
    assert d.speech.said[-3:] == ["91", "92", "93"]            # and spoken at that level, every detent
    assert d.menu_text()[0] == "Volume 93"
    turn(d, -5, 300)
    assert d.menu["value"] == 88 and d.speech.said[-1] == "88"
    d.encoder("ENC_PRESS", 400)                                 # set
    assert d.menu is None
    assert st.volume == 88 and Settings(tmp_path / FILENAME).volume == 88
    assert d.player.levels[-1] == 88
    assert d.speech.said[-1] == "Volume 88 saved" and "saved" in d.status
    assert d.view()["menu"] is None


def test_clamped_at_0_and_100(tmp_path):
    d, st = make(tmp_path, volume=99)
    settings_menu(d, 0); d.encoder("ENC_PRESS", 1)
    turn(d, 5, 2)
    assert d.menu["value"] == 100
    turn(d, -200, 3)
    assert d.menu["value"] == 0 and d.player.levels[-1] == 0


def test_ten_seconds_without_the_encoder_exits_and_discards(tmp_path):
    d, st = make(tmp_path)
    settings_menu(d, 0); d.encoder("ENC_PRESS", 100)
    turn(d, 4, 1000)                                            # candidate 94, previewed
    d.tick(1000 + MENU_TIMEOUT_MS)                              # exactly the limit: still open
    assert d.menu is not None
    d.tick(1000 + MENU_TIMEOUT_MS + 1)
    assert d.menu is None
    assert st.volume == 90 and not (tmp_path / FILENAME).exists()   # nothing stored
    assert d.player.levels[-1] == 90                            # the preview is undone
    assert "nothing changed" in d.status
    assert not any("saved" in x for x in d.speech.said) and d.speech.said[-1] == "Menu closed"


def test_the_timeout_counts_from_the_last_encoder_activity(tmp_path):
    d, st = make(tmp_path)
    d.encoder("ENC_PRESS", 0)
    d.tick(9_000); turn(d, 1, 9_000)
    d.tick(18_000)
    assert d.menu is not None                                   # 9 s + 9 s, never 10 s idle
    d.tick(19_001)
    assert d.menu is None


def test_any_key_exits_without_change_and_the_key_does_not_act(tmp_path):
    for key in (1, 7, "SL", "SR"):
        d, st = make(tmp_path / str(key))
        settings_menu(d, 0); d.encoder("ENC_PRESS", 1)
        turn(d, 2, 2)
        d.key(key, True, 10)
        assert d.menu is None and st.volume == 90 and not (tmp_path / str(key) / FILENAME).exists()
        assert d.player.levels[-1] == 90
        assert d.speech.said[-1] == "Menu closed"
        n = len(d.speech.said)
        d.key(key, False, 90)
        assert d.compose.text() == "" and len(d.speech.said) == n   # the exit press is swallowed, not a word or a command
        assert not d.sel.active and d.swallow is False


def test_screen_selection_lives_in_the_same_file_and_reaches_the_display_hook(tmp_path):
    d, st = make(tmp_path)
    sent = []
    d.hooks["display"] = sent.append
    settings_menu(d, 0)
    turn(d, 2, 1)                                               # Screen (third in Settings)
    d.encoder("ENC_PRESS", 2)
    assert d.menu["level"] == "adjust" and d.menu["value"] == ""
    turn(d, 2, 3)
    assert d.menu["value"] == DISPLAYS[2] == "ST7735"
    assert d.menu_text() == ("Scr ST7735", "turn choose press set")
    assert sent == []                                           # applied on set, not per detent
    d.encoder("ENC_PRESS", 4)
    assert sent == ["ST7735"] and st.display == "ST7735"
    text = (tmp_path / FILENAME).read_text()
    assert "display = ST7735" in text and "volume = 90" in text   # both settings, one file
    assert Settings(tmp_path / FILENAME).display == "ST7735"
    settings_menu(d, 5); turn(d, 2, 6); d.encoder("ENC_PRESS", 7)   # Screen is third in Settings
    turn(d, -2, 8)                                              # back to auto
    d.encoder("ENC_PRESS", 9)
    assert st.display == "" and sent == ["ST7735"]              # auto: nothing to send, the firmware default stands


def test_persisted_volume_is_what_a_new_device_starts_with(tmp_path):
    d, st = make(tmp_path)
    settings_menu(d, 0); d.encoder("ENC_PRESS", 1); turn(d, -20, 2); d.encoder("ENC_PRESS", 3)
    assert st.volume == 70
    st2 = Settings(tmp_path / FILENAME)
    assert not st2.first_run and st2.volume == 70
    pl = Player(use_pygame=False); pl.set_level(st2.volume)
    assert pl.params["eq"] == 1.0


def test_test_hardware_items_follow_apps_and_settings(tmp_path):
    d, st = make(tmp_path)
    d.encoder("ENC_PRESS", 0)
    labels = [it["label"] for it in d.menu["items"]]
    assert labels[:3] == ["Home", "Apps", "Settings"] and labels[3].startswith("Library") and labels[-1] == "Close menu"
    turn(d, 5, 1)                                               # Release window -25
    d.encoder("ENC_PRESS", 2)
    assert d.menu is None and d.release_ms == 275               # config 300 (2026-12-10) - 25


def test_louder_quieter_device_commands_use_the_same_scale_and_file(tmp_path):
    d, st = make(tmp_path)
    d.device_command("louder")
    assert st.volume == 95 and d.player.levels[-1] == 95 and Settings(tmp_path / FILENAME).volume == 95
    d.device_command("quieter"); d.device_command("quieter")
    assert st.volume == 85


# ---- panel sleep (2026-11-24): menu item Sleep after Volume, default 5 min, any input wakes -----------

def test_sleep_setting_defaults_to_5_min_and_round_trips(tmp_path):
    st = Settings(tmp_path / FILENAME)
    assert st.sleep_min == 5
    st.set("sleep_min", "30"); assert Settings(tmp_path / FILENAME).sleep_min == 30
    st.set("sleep_min", "junk"); assert st.sleep_min == 5                       # bad hand edit -> default
    st.set("sleep_min", -3); assert st.sleep_min == 0                           # clamped: 0 = never
    (tmp_path / FILENAME).write_text("volume = 90\ndisplay =\nsleep_min = 7\n")
    assert Settings(tmp_path / FILENAME).sleep_min == 7                         # any minute count from a hand edit


def test_sleep_item_is_second_adjusts_through_the_options_and_set_persists_and_speaks(tmp_path):
    d, st = make(tmp_path)
    settings_menu(d, 0)
    turn(d, 1, 1)                                               # Sleep
    assert d.menu_text() == ("Sleep", "menu 2/9  press=open")
    assert d.menu_view()["items"][1] == ("Sleep 5 minutes", True)
    d.encoder("ENC_PRESS", 2)
    assert d.menu["level"] == "adjust" and d.menu["key"] == "sleep_min" and d.menu["value"] == 5
    assert d.menu_text() == ("Sleep 5 min", "turn adjust press set")
    turn(d, 1, 3); assert d.menu["value"] == 10                 # clockwise = next option
    turn(d, 1, 4); assert d.menu["value"] == 30
    turn(d, 1, 5); assert d.menu["value"] == 0                  # wraps to "never"
    assert d.menu_text()[0] == "Sleep off" and d.menu_view()["items"][0][0].startswith("Sleep  ‹ off ›")
    turn(d, -2, 6); assert d.menu["value"] == 10
    assert st.sleep_min == 5                                    # nothing stored until set
    d.encoder("ENC_PRESS", 7)
    assert d.menu is None and st.sleep_min == 10 and Settings(tmp_path / FILENAME).sleep_min == 10
    assert d.speech.said[-1] == "Sleep 10 minutes saved" and d.status == "sleep 10 min saved"
    assert list(SLEEP_OPTIONS) == [0, 1, 2, 5, 10, 30]


def test_hand_edited_sleep_value_steps_to_the_neighbouring_options(tmp_path):
    d, st = make(tmp_path)
    st.set("sleep_min", 7)
    settings_menu(d, 0); turn(d, 1, 1); d.encoder("ENC_PRESS", 2)
    assert d.menu["value"] == 7
    turn(d, 1, 3); assert d.menu["value"] == 10
    turn(d, -1, 4); assert d.menu["value"] == 5                  # once stepped, the standard options


def test_idle_for_sleep_min_calls_the_sleep_hook_and_any_input_wakes_and_still_acts(tmp_path):
    d, st = make(tmp_path)
    calls = []
    d.hooks["sleep"] = calls.append
    st.set("sleep_min", 1)
    d.key(1, True, 1_000); d.key(1, False, 1_100)              # last input at t = 1.1 s
    d.tick(1_100 + 59_999)
    assert calls == [] and not d.asleep
    d.tick(1_100 + 60_000)
    assert calls == [True] and d.asleep and "asleep" in d.status
    d.tick(1_100 + 120_000)
    assert calls == [True]                                      # once, not every tick
    d.key(4, True, 200_000)                                     # a dot press wakes ...
    assert calls == [True, False] and not d.asleep
    assert 4 in d.down                                          # ... and is still processed, not swallowed
    d.key(4, False, 200_100)
    d.tick(200_100 + 60_000)
    assert calls == [True, False, True]                         # timer restarted from the wake
    d.encoder("ENC_PRESS", 300_000)                             # the knob wakes too (and opens the menu as usual)
    assert calls[-1] is False and d.menu is not None


def test_sleep_off_never_sleeps_and_wake_restarts_the_timer(tmp_path):
    d, st = make(tmp_path)
    calls = []
    d.hooks["sleep"] = calls.append
    st.set("sleep_min", 0)
    d.tick(10 ** 9)
    assert calls == [] and not d.asleep
    st.set("sleep_min", 2)
    d.wake(5_000)                                               # e.g. the MCU rebooted
    d.tick(5_000 + 119_999); assert calls == []
    d.tick(5_000 + 120_000); assert calls == [True]
