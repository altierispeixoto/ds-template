"""Run `ds new` end-to-end against a fake ``gh`` backed by local git repos."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from pyscaffold import cli

DS = Path(__file__).parent.parent / "scripts" / "ds"
TEMPLATE = "tester/ds-template-project"

FAKE_GH = r"""#!/usr/bin/env bash
# Minimal stand-in for the GitHub CLI: "remote" repositories are bare repos in $FAKE_GH_ROOT
set -euo pipefail
echo "gh $*" >> "$FAKE_GH_ROOT/calls.log"
bare() { echo "$FAKE_GH_ROOT/${1//\//__}.git"; }
case "$1 $2" in
  "auth status") exit 0 ;;
  "api user") echo tester ;;
  "repo view")
    [ "$3" = "$FAKE_GH_TEMPLATE_NAME" ] && exit 0
    [ -d "$(bare "$3")" ] ;;
  "repo create")
    work=$(mktemp -d)
    cp -a "$FAKE_GH_TEMPLATE_DIR/." "$work/"
    rm -rf "$work/.git"
    git -C "$work" init --quiet --initial-branch main
    git -C "$work" add -A
    git -C "$work" commit --quiet -m "Initial commit"
    git clone --quiet --bare "$work" "$(bare "$3")"
    rm -rf "$work" ;;
  "api repos/"*)
    repo=${2#repos/}; repo=${repo%/branches}
    git -C "$(bare "$repo")" branch | wc -l ;;
  "repo clone") git clone --quiet "$(bare "$3")" "$4" ;;
  *) echo "fake gh: unsupported: $*" >&2; exit 2 ;;
esac
"""

pytestmark = [pytest.mark.slow, pytest.mark.system]


@pytest.fixture
def env(tmpfolder):
    if not shutil.which("just") or not shutil.which("git"):
        pytest.skip("just and git are required")

    cli.main(["--no-config", "--ds-template", "--name", "my-ds-project", "--package", "core", "template"])

    root = tmpfolder / "fake_github"
    bin_dir = tmpfolder / "bin"
    root.mkdir()
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)

    gitconfig = tmpfolder / "gitconfig"
    gitconfig.write_text("[user]\n    name = Test User\n    email = test@example.com\n")

    return {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GIT_CONFIG_GLOBAL": str(gitconfig),
        "GIT_CONFIG_NOSYSTEM": "1",
        "FAKE_GH_ROOT": str(root),
        "FAKE_GH_TEMPLATE_DIR": str(tmpfolder / "template"),
        "FAKE_GH_TEMPLATE_NAME": TEMPLATE,
        "DS_TEMPLATE_REPO": TEMPLATE,
    }


def run_script(env, *args, stdin=None):
    return subprocess.run(
        [str(DS), "new", *args],
        env=env,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
        cwd=os.getcwd(),
    )


def run_interactive(env, answers, *args):
    return run_script({**env, "DS_FORCE_INTERACTIVE": "1"}, *args, stdin="\n".join(answers) + "\n")


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def test_creates_configures_and_pushes_a_project(env, tmpfolder):
    description = 'Churn "prediction" model'
    result = run_script(env, "acme-churn", "--no-setup", "--description", description)
    assert result.returncode == 0, result.stdout + result.stderr

    project = tmpfolder / "acme-churn"
    pyproject = (project / "pyproject.toml").read_text()
    assert 'name = "acme-churn"' in pyproject
    assert 'description = "Churn \\"prediction\\" model"' in pyproject
    assert 'authors = [{ name = "Test User", email = "test@example.com" }]' in pyproject
    assert 'packages = ["src/core"]' in pyproject

    calls = (tmpfolder / "fake_github" / "calls.log").read_text()
    assert (
        f"gh repo create tester/acme-churn --template {TEMPLATE} --private --description {description}"
        in calls
    )

    # the personalisation commit was pushed to the "remote"
    remote_log = git("log", "--format=%s", "main", cwd=tmpfolder / "fake_github" / "tester__acme-churn.git")
    assert remote_log.splitlines() == ["chore: initialize project from template", "Initial commit"]
    assert git("status", "--porcelain", cwd=project) == ""


def test_public_and_no_push(env, tmpfolder):
    result = run_script(env, "acme-public", "--no-setup", "--no-push", "--public")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--public" in (tmpfolder / "fake_github" / "calls.log").read_text()

    remote_log = git("log", "--format=%s", "main", cwd=tmpfolder / "fake_github" / "tester__acme-public.git")
    assert remote_log.splitlines() == ["Initial commit"]


def test_refuses_existing_directory_without_creating_anything(env, tmpfolder):
    (tmpfolder / "taken").mkdir()
    result = run_script(env, "taken", "--no-setup")
    assert result.returncode != 0
    assert "already exists" in result.stderr
    assert not list((tmpfolder / "fake_github").glob("*.git"))


def test_refuses_existing_remote_repository(env, tmpfolder):
    assert run_script(env, "dup", "--no-setup").returncode == 0
    shutil.rmtree(tmpfolder / "dup")
    result = run_script(env, "dup", "--no-setup")
    assert result.returncode != 0
    assert "already exists on GitHub" in result.stderr


@pytest.mark.parametrize("args", [[], ["bad name"], ["a", "b"], ["x", "--bogus"]])
def test_invalid_arguments(env, args):
    assert run_script(env, *args).returncode != 0


def test_interactive_prompts(env, tmpfolder):
    # invalid name first, then valid answers; empty visibility answer keeps the default (private)
    result = run_interactive(env, ["bad name", "acme-int", "Interactive project", "", "y"], "--no-setup")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "no spaces" in result.stderr

    pyproject = (tmpfolder / "acme-int" / "pyproject.toml").read_text()
    assert 'name = "acme-int"' in pyproject
    assert 'description = "Interactive project"' in pyproject
    calls = (tmpfolder / "fake_github" / "calls.log").read_text()
    assert "gh repo create tester/acme-int --template" in calls
    assert "--private" in calls


def test_interactive_public_and_flags_skip_prompts(env, tmpfolder):
    # --description is given, so only name, visibility and confirmation are asked
    result = run_interactive(env, ["acme-pub", "public", "y"], "--no-setup", "-d", "From flag")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--public --description From flag" in (tmpfolder / "fake_github" / "calls.log").read_text()


def test_interactive_cancel_creates_nothing(env, tmpfolder):
    result = run_interactive(env, ["acme-no", "", "", "n"], "--no-setup")
    assert result.returncode == 0
    assert "Cancelled" in result.stdout
    assert not (tmpfolder / "acme-no").exists()
    assert not list((tmpfolder / "fake_github").glob("*.git"))
