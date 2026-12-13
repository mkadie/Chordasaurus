"""Project hygiene: the invariants that make this project workable at all.

These are not application tests -- there is no application yet. They pin the
conventions in CONVENTIONS.md that are easy to break silently and expensive to
discover later, and they are modelled on the sibling project's habit of writing
a test whose only job is to fail when someone does the tempting wrong thing.

The load-bearing one is `test_nothing_imports_hardware_at_import_time`. "Tests
must run without hardware" is the convention that lets you iterate on a laptop
and verify on the board, and it dies the first time a module opens a device in
its import path -- at which point the whole suite stops running anywhere but on
the board, and nobody notices until they are away from it.
"""

import ast
import os
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Modules that would claim a device, or need one present, merely by being
# imported. A module may USE these -- inside a function, on the board -- but
# importing it must stay free.
HARDWARE_IMPORTS = {"serial", "smbus", "smbus2", "spidev", "gpiod",
                    "RPi", "periphery", "evdev", "usb"}


def _python_sources():
    """Every Python file in the project, including the extension-less bin/ ones."""
    out = []
    for p in sorted(ROOT.rglob("*.py")):
        if ".git" in p.parts or "__pycache__" in p.parts:
            continue
        out.append(p)
    for p in sorted((ROOT / "bin").glob("*")):
        if p.is_file() and p.read_bytes()[:21].startswith(b"#!/usr/bin/env python"):
            out.append(p)
    return out


def test_every_python_source_parses():
    """Including bin/, which pytest would otherwise never look at."""
    for p in _python_sources():
        ast.parse(p.read_text(), filename=str(p))


_NO_HIL = pytest.mark.skipif(not (pathlib.Path(__file__).resolve().parent.parent / "hil").exists(),
                             reason="hil (dev-machine driver) is in the development repository only")


@_NO_HIL
def test_hil_is_executable_and_valid_bash():
    hil = ROOT / "hil"
    assert hil.exists(), "hil is how this project reaches the board"
    assert os.access(hil, os.X_OK), "hil must be executable"
    r = subprocess.run(["bash", "-n", str(hil)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_bin_entries_are_executable():
    """A bin/ script that is not +x fails only on the board, at the worst moment."""
    for p in sorted((ROOT / "bin").iterdir()):
        if p.is_file() and not p.name.startswith("."):
            assert os.access(p, os.X_OK), "%s is not executable" % p.name


def test_nothing_imports_hardware_at_import_time():
    """The convention that keeps the suite runnable away from the board.

    Checks top-level imports only: an import inside a function is exactly the
    allowed pattern, because it is not paid until the board is actually there.
    """
    offenders = []
    for p in _python_sources():
        tree = ast.parse(p.read_text(), filename=str(p))
        for node in tree.body:                      # top level ONLY
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for n in names:
                if n.split(".")[0] in HARDWARE_IMPORTS:
                    offenders.append("%s: %s" % (p.name, n))
    assert not offenders, (
        "hardware imported at module scope, so the suite now needs the board: %s"
        % offenders)


def test_the_docs_the_readme_promises_exist():
    """README.md and CONVENTIONS.md point at these; a dangling pointer is worse than none. (The private working
    files, CLAUDE.md and RESTART.md, are left out of the public repository by bin/publish-public.)"""
    for name in ("CONVENTIONS.md", "README.md", "PLAN.md", "RESULTS.md"):
        assert (ROOT / name).exists(), "%s is referenced but missing" % name


def test_plan_still_marks_the_unknowns_as_unknown():
    """Guards against the sibling project's most expensive habit.

    An unlabelled inference becomes an unchallengeable fact. If the UNKNOWN
    block is ever deleted wholesale rather than answered in RESULTS.md, this
    fails and asks why.
    """
    plan = (ROOT / "PLAN.md").read_text()
    assert "UNKNOWN" in plan, (
        "PLAN.md no longer marks anything unknown. If the unknowns were "
        "ANSWERED, record each answer and its date in RESULTS.md and update "
        "this test deliberately.")


@_NO_HIL
def test_hil_targets_its_own_remote_dir():
    """Both projects share one board. A collided REMOTE_DIR overwrites the other."""
    hil = (ROOT / "hil").read_text()
    assert "chord_braille" in hil, "hil must push to this project's own remote dir"
    assert "unoq-gaze-spike}" not in hil, (
        "hil still defaults to the sibling project's remote dir -- a push would "
        "overwrite it")
