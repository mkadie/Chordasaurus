"""Where the relay's datagrams go. Stdlib only, so the tests can import it without arduino.app_utils.

MEASURED 2026-11-16 on the UNO Q: App Lab runs python/main.py in a Docker container on its own
bridge network (container 172.18.0.2, no published ports), so 127.0.0.1 there is the container's
loopback, not the board's -- events sent to loopback never reach the desktop app. The board is
always the container's default gateway (172.18.0.1), and a UDP datagram to it arrives with a
sender address the desktop can reply to (1.2 ms round trip). So: events go to the gateway, the
desktop answers the sender, nothing is published or configured per unit.
"""
import os, socket, struct

EVENTS_PORT = 5058
HELLO_S = 1.0        # idle heartbeat, so the desktop learns the relay's address before the first key


def default_gateway(route_text):
    """IPv4 default gateway from /proc/net/route text, or None."""
    for line in route_text.splitlines()[1:]:
        f = line.split()
        if len(f) >= 3 and f[1] == "00000000":
            return socket.inet_ntoa(struct.pack("<L", int(f[2], 16)))
    return None


def in_container(env, dockerenv="/.dockerenv"):
    return os.path.exists(dockerenv) or "APP_HOME" in env


def events_addr(env=None, route_path="/proc/net/route", dockerenv="/.dockerenv"):
    """(host, port) the relay sends events to.
    CHORD_BRAILLE_EVENTS=host:port wins; in a container it is the default gateway (the board);
    on a plain host it is loopback (desktop app and relay on the same machine)."""
    env = os.environ if env is None else env
    spec = env.get("CHORD_BRAILLE_EVENTS")
    if spec:
        host, port = spec.rsplit(":", 1)
        return host, int(port)
    if in_container(env, dockerenv):
        try:
            with open(route_path) as f:
                gw = default_gateway(f.read())
        except OSError:
            gw = None
        if gw:
            return gw, EVENTS_PORT
    return "127.0.0.1", EVENTS_PORT
