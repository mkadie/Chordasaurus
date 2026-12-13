"""chord_braille App Lab app, Linux side: relays the STM32's key/encoder events to the desktop
app over UDP and relays its commands back over the Bridge.

Events out (UDP to relay_net.events_addr(): the container's host, or CHORD_BRAILLE_EVENTS),
one JSON object per datagram:
    {"ev": "key", "set": 0|1, "dot": 1-10, "pressed": bool, "t_ms": int, "t_host": float}
    {"ev": "encoder", "steps": int, "t_ms": int, "t_host": float}
    {"ev": "encoder_sw", "pressed": bool, "t_ms": int, "t_host": float}
    {"ev": "boot", "t_ms": int, "haptics": bool, "t_host": float}              # from the MCU at its reset...
    {"ev": "boot", "t_ms": int, "haptics": bool, "src": "relay", "t_host": float}  # ...and once from here when the relay reaches it
    {"ev": "hello", "mcu_seen": bool, "mcu_age_ms": int|null, "t_host": float}   # idle heartbeat
    {"ev": "info", "text": "fw=... display=... id=... haptics=0|1 clear_ms=N", "t_host": float}  # answer to get_info
Commands in: datagrams sent back to this socket (the desktop replies to the sender of the events;
CHORD_BRAILLE_CMDS=host:port binds it to a fixed address instead):
    {"cmd": "set_status"|"set_mode"|"haptic"|"backlight"|"flip"|"bottom_enable"|"haptic_autocal"|"amp_enable"|"set_display"|"tft_cmd"|"tft_slow", "args": [...]}
    {"cmd": "get_info"}      # answered with an "info" event (a Bridge.call, so it is not fire-and-forget)

Why UDP: App Lab runs this file in a container; the pygame front end runs on the desktop session.
Datagrams are the smallest thing that crosses that boundary, and the fake-bridge test
(tests/test_bridge_keys.py) speaks the same datagrams. See relay_net.py for the addressing.
"""
import json, os, socket, threading, time
from arduino.app_utils import App, Bridge, Logger
from relay_net import events_addr, HELLO_S

log = Logger("chord_braille")
EV_ADDR = events_addr()
BIND = tuple(os.environ.get("CHORD_BRAILLE_CMDS", "0.0.0.0:0").rsplit(":", 1))
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((BIND[0], int(BIND[1])))
last = {"emit": 0.0, "mcu": None}            # monotonic time of the last datagram / last MCU event


def emit(**ev):
    now = time.monotonic()
    ev["t_host"] = now
    last["emit"] = now
    try:
        sock.sendto(json.dumps(ev).encode(), EV_ADDR)
    except OSError as e:                      # no desktop listening is not an error for the relay
        log.debug(f"emit failed: {e}")


def mcu_event(**ev):
    last["mcu"] = time.monotonic()
    emit(**ev)


def on_key(kset: int, dot: int, pressed: bool, t_ms: int):
    mcu_event(ev="key", set=kset, dot=dot, pressed=pressed, t_ms=t_ms)


def on_encoder(steps: int, t_ms: int):
    mcu_event(ev="encoder", steps=steps, t_ms=t_ms)


def on_encoder_sw(pressed: bool, t_ms: int):
    mcu_event(ev="encoder_sw", pressed=pressed, t_ms=t_ms)


def on_boot(t_ms: int, haptics: bool):
    log.info(f"STM32 booted: t_ms={t_ms} haptics={haptics}")
    mcu_event(ev="boot", t_ms=t_ms, haptics=haptics)


Bridge.provide("key", on_key)
Bridge.provide("encoder", on_encoder)
Bridge.provide("encoder_sw", on_encoder_sw)
Bridge.provide("boot", on_boot)

CMDS = {"set_status", "set_mode", "screen", "haptic", "backlight", "flip", "bottom_enable", "haptic_autocal", "amp_enable", "set_display", "tft_cmd", "tft_slow"}


def cmd_loop():
    while True:
        data, _ = sock.recvfrom(4096)
        try:
            m = json.loads(data)
            if m.get("cmd") == "get_info":
                emit(ev="info", text=Bridge.call("get_info"))
            elif m.get("cmd") in CMDS:
                Bridge.notify(m["cmd"], *m.get("args", []))
            else:
                log.warning(f"unknown cmd {m}")
        except Exception as e:                    # a bad datagram must not kill the relay
            log.warning(f"bad cmd {data!r}: {e}")


def version_probe():
    """Ask the STM32 what it runs and what it found; logged once so `app logs` answers "what is
    flashed, which display, is the haptic driver there?". The "boot" notify cannot answer that:
    the MCU sends it seconds before this process exists."""
    for attempt in range(10):
        time.sleep(2.0)
        try:
            uptime, info = Bridge.call('get_uptime'), Bridge.call('get_info')
            log.info(f"STM32 firmware {Bridge.call('get_version')} (uptime {uptime} ms): {info}")
            # The MCU's own "boot" notify left before this process existed, so say it again on its
            # behalf: the desktop app re-pushes status and amp_enable on a boot (relay or MCU restart).
            mcu_event(ev="boot", t_ms=int(uptime), haptics="haptics=1" in str(info), src="relay")
            return
        except Exception as e:                    # Bridge not up yet, or an older sketch without get_version
            if attempt == 9:
                log.warning(f"get_version failed: {e}")


def hello_loop():
    while True:
        time.sleep(HELLO_S)
        if time.monotonic() - last["emit"] >= HELLO_S:
            age = None if last["mcu"] is None else int((time.monotonic() - last["mcu"]) * 1000)
            emit(ev="hello", mcu_seen=last["mcu"] is not None, mcu_age_ms=age)


threading.Thread(target=cmd_loop, daemon=True).start()
threading.Thread(target=hello_loop, daemon=True).start()
threading.Thread(target=version_probe, daemon=True).start()
log.info(f"relay up: events -> {EV_ADDR}, commands <- {sock.getsockname()} (replies to the event receiver)")
App.run()
