"""Relay addressing (app/chord-braille/python/relay_net.py): in the App Lab container the desktop
is the default gateway; on a plain host it is loopback; an env override wins. No hardware."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "app" / "chord-braille" / "python"))
import relay_net as R        # noqa: E402

ROUTE = """Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
eth0\t00000000\t010012AC\t0003\t0\t0\t0\t00000000\t0\t0\t0
eth0\t000012AC\t00000000\t0001\t0\t0\t0\t0000FFFF\t0\t0\t0
"""


def test_default_gateway_is_parsed_from_proc_net_route():
    assert R.default_gateway(ROUTE) == "172.18.0.1"          # MEASURED on the UNO Q, 2026-11-16
    assert R.default_gateway("Iface\tDestination\n") is None


def test_in_container_events_go_to_the_gateway(tmp_path):
    route = tmp_path / "route"; route.write_text(ROUTE)
    dockerenv = tmp_path / ".dockerenv"; dockerenv.write_text("")
    assert R.events_addr({}, route_path=str(route), dockerenv=str(dockerenv)) == ("172.18.0.1", R.EVENTS_PORT)
    # App Lab's compose sets APP_HOME even if /.dockerenv were missing
    assert R.events_addr({"APP_HOME": "/app"}, route_path=str(route), dockerenv=str(tmp_path / "nope")) == ("172.18.0.1", R.EVENTS_PORT)


def test_on_a_plain_host_events_stay_on_loopback(tmp_path):
    route = tmp_path / "route"; route.write_text(ROUTE)       # a LAN router is NOT where events go
    assert R.events_addr({}, route_path=str(route), dockerenv=str(tmp_path / "nope")) == ("127.0.0.1", R.EVENTS_PORT)


def test_env_override_wins():
    assert R.events_addr({"CHORD_BRAILLE_EVENTS": "10.1.2.3:6000", "APP_HOME": "/app"}) == ("10.1.2.3", 6000)
