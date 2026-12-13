"""The UNO Q audio watchdog's decision logic, fed from saved /proc/asound status files.

No hardware: `setup/unoq/audio-watchdog.sh --check A B [C ...]` applies the same `judge` and
`decide` functions the board-side loop uses to a sequence of status snapshots and prints the
debounced outcome. The fixtures are real captures: `running_t0`/`running_t3_advancing` were taken
3 s apart on UNO Q 1 on 2026-11-21 17:52 (hw_ptr +132 608 frames = 3.0 s at 44.1 kHz) and
`running_frozen` is the 08:06 wedge from RESULTS (RUNNING, hw_ptr stuck at 19 889 664,
appl_ptr = hw_ptr + buffer). Note appl_ptr - hw_ptr == buffer_size in BOTH captures, so the only
wedge marker is a hw_ptr that does not move while the state says RUNNING.
"""

import os
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "setup" / "unoq" / "audio-watchdog.sh"
FIX = ROOT / "tests" / "fixtures" / "alsa_status"


def check(*names):
    paths = [str(FIX / n) for n in names]
    r = subprocess.run([str(SCRIPT), "--check", *paths], capture_output=True, text=True, timeout=10)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_script_is_executable_and_valid_bash():
    assert SCRIPT.stat().st_mode & 0o111
    r = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_running_and_advancing_is_healthy():
    assert check("running_t0.txt", "running_t3_advancing.txt") == "advancing"


def test_running_with_frozen_hw_ptr_is_frozen_but_one_observation_does_not_recover():
    # two samples 3 s apart with the same hw_ptr: frozen, but debounced -> no recovery yet
    assert check("running_frozen.txt", "running_frozen.txt") == "frozen"


def test_two_consecutive_frozen_observations_recover():
    # three samples = two consecutive frozen pairs (>= 6 s) -> recover
    assert check("running_frozen.txt", "running_frozen.txt", "running_frozen.txt") == "recover"


def test_a_reopened_stream_with_the_same_hw_ptr_is_not_frozen():
    # new owner / trigger_time between samples: a fresh stream, even if hw_ptr coincides
    assert check("running_frozen.txt", "running_frozen.txt", "running_reopened.txt") == "advancing"


def test_closed_stream_is_not_a_trigger():
    assert check("running_t0.txt", "closed.txt") == "closed"
    assert check("closed.txt", "closed.txt", "closed.txt") == "closed"


def test_a_stream_opening_after_closed_or_missing_is_advancing():
    # MEASURED 2026-11-22 17:49: closed -> RUNNING crashed judge ("$2: unbound variable") on the board
    # because the previous sample had one field. A just-opened stream is healthy by definition.
    assert check("closed.txt", "running_t0.txt") == "advancing"
    assert check("no_such_card.txt", "running_t0.txt") == "advancing"
    assert check("paused.txt", "running_t0.txt") == "advancing"


def test_debounce_is_configurable():
    env = dict(os.environ, CHORD_BRAILLE_AUDIO_DEBOUNCE="3")
    paths = [str(FIX / "running_frozen.txt")] * 3
    r = subprocess.run([str(SCRIPT), "--check", *paths], capture_output=True, text=True, env=env)
    assert r.stdout.strip() == "frozen"            # two observations are not enough at 3
    paths.append(paths[0])
    r = subprocess.run([str(SCRIPT), "--check", *paths], capture_output=True, text=True, env=env)
    assert r.stdout.strip() == "recover"


def fn(*args):
    r = subprocess.run([str(SCRIPT), "--fn", *args], capture_output=True, text=True, timeout=10)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_kernel_error_arms_and_only_recovers_if_the_stream_stays_down():
    assert fn("kernel_decide", "0", "frozen") == "0 wait"        # not armed: nothing
    assert fn("kernel_decide", "4", "closed") == "3 wait"        # counting down
    assert fn("kernel_decide", "1", "closed") == "0 recover"     # ran out without an advancing stream
    assert fn("kernel_decide", "3", "advancing") == "0 wait"     # stream advancing disarms


def test_paused_but_open_stream_is_idle_not_frozen():
    # hw_ptr stands still legitimately while PAUSED: must never count toward recovery
    assert check("running_t0.txt", "paused.txt", "paused.txt", "paused.txt") == "idle"


def test_card_missing_is_reported_and_debounced():
    assert check("running_t0.txt", "no_such_card.txt") == "missing"
    assert check("running_t0.txt", "no_such_card.txt", "no_such_card.txt") == "recover"


def test_healthy_sample_resets_the_debounce():
    # frozen once, then the pointer moves, then frozen once more: never two in a row -> no recovery
    assert check("running_frozen.txt", "running_frozen.txt", "running_t3_advancing.txt",
                 "running_frozen.txt", "running_frozen.txt") == "frozen"


@pytest.mark.parametrize("fixture,expected", [("journal_wedged.txt", "wedged"),
                                              ("journal_clean.txt", "clean")])
def test_kernel_journal_trigger(fixture, expected):
    r = subprocess.run([str(SCRIPT), "--check-journal", str(FIX / fixture)],
                       capture_output=True, text=True, timeout=10)
    assert r.returncode == 0 and r.stdout.strip() == expected


def test_service_unit_is_long_running_and_restarts():
    unit = (ROOT / "setup" / "unoq" / "chord-braille-audio-watchdog.service").read_text()
    assert "Type=simple" in unit and "Restart=on-failure" in unit
    assert "audio-watchdog.sh" in unit


def test_default_runtime_recovery_is_a_controlled_reboot_not_an_adsp_stop():
    # RESULTS 2026-11-22: `echo stop > remoteproc/state` with the card bound reset the board
    src = SCRIPT.read_text()
    assert 'RECOVERY=${CHORD_BRAILLE_AUDIO_RECOVERY:-reboot}' in src
    assert "systemctl reboot" in src
