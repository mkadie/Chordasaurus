"""Panel sleep/wake sequences (aac/app/panel.py), 2026-11-24: the wake is also sent at every link."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "aac" / "app"))
import panel                                  # noqa: E402


class FakeBridge:
    def __init__(self):
        self.sent = []

    def send(self, name, arg):
        self.sent.append((name, arg)); return True


def test_sleep_is_dispoff_slpin_then_backlight_off():
    b = FakeBridge(); assert panel.sleep(b) == "dark"
    assert b.sent == [("tft_cmd", "28"), ("tft_cmd", "10"), ("backlight", False)]


def test_ribbon_panel_rests_lit_black_first_then_goes_dark_and_the_wake_redraws():
    """2026-12-01 (T-Rex): the rejuvenate sequence on sleep for the ribbon screens. Measured 2026-11-25: a lit
    black fill clears the ghost like a true rest; backlight off alone does not. 10 min rest cleared 5 min stress."""
    assert panel.is_ribbon("") and panel.is_ribbon("ST7789") and panel.is_ribbon("st7789g")
    assert not panel.is_ribbon("ST7735") and not panel.is_ribbon("ST7735G") and not panel.is_ribbon("ILI9341")
    assert panel.REST_S == 10 * 60
    b = FakeBridge(); assert panel.sleep(b, ribbon=True) == "rest"
    assert b.sent == [("tft_cmd", "fill 0000"), ("backlight", True)]          # black, lit: nothing turned off yet
    panel.dark(b)
    assert b.sent[2:] == [("tft_cmd", "28"), ("tft_cmd", "10"), ("backlight", False)]
    b = FakeBridge(); panel.wake(b, settle=lambda s: None, redraw=True)
    assert b.sent == [("backlight", True), ("tft_cmd", "11"), ("tft_cmd", "29"), ("tft_slow", 0)]   # the fill wiped the frame
    b = FakeBridge(); assert panel.sleep(b, ribbon=False) == "dark" and len(b.sent) == 3                # the module: as before


def test_main_runs_the_rest_timer_from_its_loop_and_redraws_at_a_link_without_set_display():
    src = (pathlib.Path(__file__).parent.parent / "aac" / "app" / "main.py").read_text()
    assert "panel.sleep(bridge, ribbon=panel.is_ribbon(settings.display))" in src
    assert "panel.wake(bridge, redraw=rest[\"filled\"])" in src
    loop = src[src.index("dev.tick()"):]
    assert "panel.dark(bridge)" in loop[:600]                                  # the dark phase is driven by the loop, right after tick
    assert "panel.wake(bridge, redraw=not settings.display)" in src


def test_wake_lights_the_backlight_first_then_slpout_settles_120ms_then_dispon():
    b = FakeBridge(); waits = []
    panel.wake(b, settle=waits.append)
    assert b.sent == [("backlight", True), ("tft_cmd", "11"), ("tft_cmd", "29")]
    assert waits == [panel.SLPOUT_SETTLE_S] and panel.SLPOUT_SETTLE_S >= 0.12       # ST7789 datasheet: 120 ms after SLPOUT


def test_the_link_block_in_main_wakes_the_panel_after_the_display_reinit():
    """main.py is a loop, not a unit; pin the order by text: set_display -> panel.wake -> dev.wake -> set_status.
    The re-init never restores a backlight the sleep turned off, and a restarted service starts 'awake'."""
    src = (pathlib.Path(__file__).parent.parent / "aac" / "app" / "main.py").read_text()
    link = src[src.index('bridge.send("set_display", settings.display)'):]
    i_wake, i_dev, i_status = link.index("panel.wake(bridge"), link.index("dev.wake(t)"), link.index('bridge.send("set_status", "Speech ready"')
    assert i_wake < i_dev < i_status
