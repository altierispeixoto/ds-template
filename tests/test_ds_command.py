"""The `ds` command dispatcher."""

import subprocess
from pathlib import Path

import pytest

DS = Path(__file__).parent.parent / "scripts" / "ds"

pytestmark = pytest.mark.system


def ds(*args):
    return subprocess.run([str(DS), *args], capture_output=True, text=True, check=False)


@pytest.mark.parametrize("args", [[], ["help"], ["--help"], ["-h"]])
def test_help_lists_commands(args):
    result = ds(*args)
    assert result.returncode == 0
    for command in ("new [name]", "doctor", "template rebuild"):
        assert command in result.stdout


def test_help_for_new():
    for args in (["help", "new"], ["new", "--help"]):
        result = ds(*args)
        assert result.returncode == 0
        assert result.stdout.startswith("Usage: ds new [name] [options]")


def test_unknown_command():
    result = ds("bogus")
    assert result.returncode == 1
    assert "unknown command 'bogus'" in result.stderr


def test_template_requires_subcommand():
    result = ds("template")
    assert result.returncode == 1
    assert "ds template rebuild" in result.stderr


def test_new_without_name_outside_a_terminal_prints_usage():
    result = subprocess.run(
        [str(DS), "new"], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL
    )
    assert result.returncode == 1
    assert "Usage: ds new" in result.stderr
