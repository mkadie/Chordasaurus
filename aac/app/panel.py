"""The TFT panel's sleep and wake sequences, sent through the firmware's raw tft_cmd (no firmware change).

Asleep = DISPOFF (28h) + SLPIN (10h) + backlight off; the frame memory survives sleep-in. Awake = backlight on,
SLPOUT (11h), the datasheet's 120 ms, DISPON (29h). wake() is also sent at EVERY link (2026-11-24, device 3):
a service restart while the panel slept used to leave it dark for good (the new process starts "awake" and
sends nothing), and the firmware's set_display re-init brings the controller back but never touches the
backlight the sleep turned off. One idempotent wake at link covers both: on a panel that is already awake
with the backlight on, every step is a no-op.

REST (2026-12-01, T-Rex: "send the rejuvenate sequence to the ribbon cable screens on sleep"). The ribbon panel
(HS20HS072RX, ST7789T3) polarises under a static picture and the image sticks (RESULTS 2026-11-24/25, PR #12/13/15).
Measured there: a LIT BLACK FILL clears the ghost like a true rest, backlight-off alone and the complement image do
not (protocol A, RESTART 2026-11-25 05:10); 10 min of rest cleared 5 min of stress (RESULTS 2026-11-25 01:08).
So on a ribbon panel sleep is two phases: REST = `fill 0000` with the backlight ON for REST_S (default 10 min,
CHORD_BRAILLE_REST_MIN), then DARK = the DISPOFF + SLPIN + backlight-off sleep above. The fill wipes the frame, so
the wake after a rest redraws the UI (`tft_slow 0` = the firmware's redraw_all; it also leaves slow_n at 0, which is
the running value on every unit). The through-hole ST7735 module (no sticking measured, RESULTS 2026-11-24 03:25)
keeps the plain sleep.
"""
import os, time

SLEEP = (("tft_cmd", "28"), ("tft_cmd", "10"), ("backlight", False))
REST = (("tft_cmd", "fill 0000"), ("backlight", True))          # lit black: the measured rejuvenation
WAKE_BEFORE = (("backlight", True), ("tft_cmd", "11"))
WAKE_AFTER = (("tft_cmd", "29"),)
REDRAW = (("tft_slow", 0),)                                      # redraw_all after a fill wiped the frame
SLPOUT_SETTLE_S = 0.15                       # ST7789/ST7735: 120 ms after SLPOUT before the next command
REST_S = float(os.environ.get("CHORD_BRAILLE_REST_MIN", "10") or 0) * 60
RIBBON = ("", "ST7789", "ST7789G")           # settings.display values that mean the FPC panel ("" = the build default)


def is_ribbon(display):
    """True for the ribbon (FPC, ST7789) panel: the one that sticks. ST7735*/ILI9341 = the through-hole module."""
    return (display or "").upper() in RIBBON


def sleep(bridge, ribbon=False):
    """Put the panel to sleep. Ribbon: the lit black REST first (then dark() after REST_S, the caller's timer);
    module: straight to dark. Returns "rest" or "dark". bridge.send(name, arg) -> bool."""
    if ribbon and REST_S > 0:
        for name, arg in REST:
            bridge.send(name, arg)
        return "rest"
    dark(bridge)
    return "dark"


def dark(bridge):
    """DISPOFF + SLPIN + backlight off (the end of the rest, or the whole sleep on the module)."""
    for name, arg in SLEEP:
        bridge.send(name, arg)


def wake(bridge, settle=time.sleep, redraw=False):
    """Wake the panel (idempotent). `settle` is the wait after SLPOUT, injectable for tests. `redraw` after a
    rest (the fill wiped the frame) or at a link that sent no set_display re-init."""
    for name, arg in WAKE_BEFORE:
        bridge.send(name, arg)
    settle(SLPOUT_SETTLE_S)
    for name, arg in WAKE_AFTER:
        bridge.send(name, arg)
    if redraw:
        for name, arg in REDRAW:
            bridge.send(name, arg)
