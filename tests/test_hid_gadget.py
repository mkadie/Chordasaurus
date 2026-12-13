"""setup/unoq/hid-gadget.sh against a fake configfs tree (no hardware, no root).

Pins the 2026-12-03 rebuild: the keyboard joins adb's gadget inside adbd's own lifecycle (prepare after adbd's
setup, activate binds both at once, reset unlinks the keyboard before adbd's reset), because adbd exits whenever
its gadget is unbound. The watcher restarts adbd only when, with a UDC present, the gadget stays wrong.
"""
import os, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup" / "unoq" / "hid-gadget.sh"


def rig(tmp, udc=True, g1=True):
    g = tmp / "g1"
    (tmp / "udc").mkdir()
    if udc:
        (tmp / "udc" / "4e00000.usb").mkdir()
    if g1:
        (g / "configs" / "c.1").mkdir(parents=True)
        (g / "functions" / "ffs.adb").mkdir(parents=True)
        (g / "UDC").write_text("\n")
    (tmp / "adb").mkdir()
    (tmp / "hid").mkdir()
    calls = tmp / "calls.log"
    fake_sc = tmp / "systemctl"
    fake_sc.write_text(f'#!/bin/sh\necho "systemctl $*" >> {calls}\n'
                       f'[ "$1" = is-active ] && cat {tmp}/adbd_state 2>/dev/null\nexit 0\n')
    fake_sc.chmod(0o755)
    (tmp / "adbd_state").write_text("active\n")
    fake_reset = tmp / "adbd-usb-gadget"
    fake_reset.write_text(f'#!/bin/sh\necho "adbd-usb-gadget $*" >> {calls}\n'
                          f'[ -e {g}/configs/c.1/ffs.hid0 ] && exit 1\nexit 0\n')
    fake_reset.chmod(0o755)
    env = dict(os.environ,
               CHORD_BRAILLE_HID_GADGET=str(g), CHORD_BRAILLE_HID_UDC_DIR=str(tmp / "udc"),
               CHORD_BRAILLE_HID_MOUNT=str(tmp / "hid"), CHORD_BRAILLE_ADB_MOUNT=str(tmp / "adb"),
               CHORD_BRAILLE_ADBD_GADGET=str(fake_reset), CHORD_BRAILLE_SYSTEMCTL=str(fake_sc),
               CHORD_BRAILLE_HID_NOMOUNT="1", CHORD_BRAILLE_ADB_WAIT_S="0", CHORD_BRAILLE_HID_WAIT_S="0",
               CHORD_BRAILLE_HID_ONCE="1", CHORD_BRAILLE_HID_NO_G1_S="0", CHORD_BRAILLE_HID_WRONG_S="0")
    return g, env, calls


def run(env, *args):
    return subprocess.run(["sh", str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=20)


def link(g):
    return g / "configs" / "c.1" / "ffs.hid0"


def calls_of(calls):
    return calls.read_text().splitlines() if calls.exists() else []


def test_prepare_links_keyboard_beside_adb(tmp_path):
    g, env, _ = rig(tmp_path)
    r = run(env, "prepare")
    assert r.returncode == 0, r.stderr
    assert link(g).is_symlink() and (g / "functions" / "ffs.hid0").is_dir()


def test_prepare_does_nothing_in_host_role(tmp_path):
    g, env, _ = rig(tmp_path, udc=False)
    assert run(env, "prepare").returncode == 0
    assert not link(g).is_symlink()


def test_activate_binds_adb_and_keyboard_together(tmp_path):
    g, env, _ = rig(tmp_path)
    run(env, "prepare")
    (tmp_path / "adb" / "ep1").touch(); (tmp_path / "hid" / "ep1").touch()
    r = run(env, "activate")
    assert r.returncode == 0 and "adb + keyboard" in r.stdout
    assert (g / "UDC").read_text().strip() == "4e00000.usb" and link(g).is_symlink()


def test_activate_without_keyboard_daemon_binds_adb_alone(tmp_path):
    g, env, _ = rig(tmp_path)
    run(env, "prepare")
    (tmp_path / "adb" / "ep1").touch()                       # daemon never wrote its descriptors
    r = run(env, "activate")
    assert r.returncode == 0 and "adb alone" in r.stdout
    assert (g / "UDC").read_text().strip() == "4e00000.usb" and not link(g).is_symlink()


def test_activate_leaves_a_bound_gadget_alone(tmp_path):
    g, env, _ = rig(tmp_path)
    (g / "UDC").write_text("4e00000.usb\n")
    assert run(env, "activate").returncode == 0
    assert (g / "UDC").read_text().strip() == "4e00000.usb"


def test_reset_unlinks_keyboard_before_adbds_reset_and_never_fails(tmp_path):
    g, env, calls = rig(tmp_path)
    run(env, "prepare"); (g / "UDC").write_text("4e00000.usb\n")
    r = run(env, "reset")
    assert r.returncode == 0
    assert (g / "UDC").read_text().strip() == "" and not link(g).is_symlink()
    assert "adbd-usb-gadget reset" in calls_of(calls)
    assert "exit 0" in r.stdout                              # the fake reset fails if ffs.hid0 were still linked


def test_watch_restarts_adbd_when_a_udc_has_no_gadget(tmp_path):
    _, env, calls = rig(tmp_path, g1=False)
    run(env, "watch")
    assert "systemctl restart adbd.service" in calls_of(calls)


def test_watch_restarts_adbd_when_keyboard_is_ready_but_not_linked(tmp_path):
    g, env, calls = rig(tmp_path)
    (g / "UDC").write_text("4e00000.usb\n"); (tmp_path / "hid" / "ep1").touch()
    r = run(env, "watch")
    assert "systemctl restart adbd.service" in calls_of(calls) and "not in g1" in r.stdout


def test_watch_leaves_a_good_gadget_alone(tmp_path):
    g, env, calls = rig(tmp_path)
    run(env, "prepare"); (g / "UDC").write_text("4e00000.usb\n"); (tmp_path / "hid" / "ep1").touch()
    run(env, "watch")
    assert not any("restart" in c for c in calls_of(calls))


def test_watch_idle_in_host_role(tmp_path):
    _, env, calls = rig(tmp_path, udc=False, g1=False)
    run(env, "watch")
    assert not any("restart" in c for c in calls_of(calls))


def test_dropin_replaces_adbds_activate_and_reset():
    conf = (ROOT / "setup" / "unoq" / "adbd-chord-braille-hid.conf").read_text().splitlines()
    assert "ExecStartPost=" in conf and "ExecStopPost=" in conf      # empty assignments clear adbd's own
    assert any(l.startswith("ExecStartPre=") and l.endswith("hid-gadget.sh prepare") for l in conf)
    assert any(l.endswith("hid-gadget.sh activate") for l in conf)
    assert any(l.startswith("ExecStopPost=-") and l.endswith("hid-gadget.sh reset") for l in conf)
