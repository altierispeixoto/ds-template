"""Run scripts/install.sh against a temporary HOME."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parent.parent / "scripts"

pytestmark = pytest.mark.system


def install(home, path=None):
    env = {
        **os.environ,
        "HOME": str(home),
        "SHELL": "/bin/bash",
        "PATH": path or os.environ["PATH"],
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    return subprocess.run(
        [str(SCRIPTS / "install.sh")], env=env, capture_output=True, text=True, check=True
    ).stdout


def test_links_command_and_is_idempotent(tmp_path):
    link = tmp_path / ".local/bin/new-ds-project"

    out = install(tmp_path)
    assert link.is_symlink()
    assert link.resolve() == (SCRIPTS / "new-ds-project.sh").resolve()
    assert "export PATH=" in out  # ~/.local/bin of the fake HOME is not on PATH

    install(tmp_path)  # re-running keeps a single valid link
    assert link.resolve() == (SCRIPTS / "new-ds-project.sh").resolve()


def test_backs_up_existing_file(tmp_path):
    bin_dir = tmp_path / ".local/bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "new-ds-project").write_text("old")

    install(tmp_path)
    assert (bin_dir / "new-ds-project").is_symlink()
    assert (bin_dir / "new-ds-project.backup").read_text() == "old"


def test_detects_bin_dir_on_path(tmp_path):
    bin_dir = tmp_path / ".local/bin"
    out = install(tmp_path, path=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    assert "is on your PATH" in out
