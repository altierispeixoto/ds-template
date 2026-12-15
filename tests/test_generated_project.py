"""Run real tools against a freshly generated project."""

import shutil
from pathlib import Path
from subprocess import CalledProcessError

import pytest
from pyscaffold import cli

from .helpers import run

PROJECT = "my_project"

pytestmark = [pytest.mark.slow, pytest.mark.system]


@pytest.fixture
def project(tmpfolder):
    cli.main(["--no-config", "--ds-template", PROJECT])
    return Path(PROJECT).resolve()


def test_generated_code_passes_ruff(project):
    ruff = shutil.which("ruff")
    if not ruff:
        pytest.skip("ruff is not installed")
    run(ruff, "check", ".", cwd=project)
    run(ruff, "format", "--check", ".", cwd=project)


def test_data_folders_are_committed_but_data_is_ignored(project):
    git = shutil.which("git")
    if not git or not (project / ".git").exists():
        pytest.skip("git is not available")

    tracked = run(git, "ls-files", "data", cwd=project).split()
    assert "data/.gitignore" in tracked
    assert "data/raw/.gitignore" in tracked
    assert "data/model_features/.gitignore" in tracked

    def is_ignored(path):
        try:
            run(git, "check-ignore", "-q", path, cwd=project)
        except CalledProcessError:  # non-zero exit means "not ignored"
            return False
        return True

    assert is_ignored("data/raw/dataset.csv")
    assert is_ignored("data/stray_file.csv")
    assert not is_ignored("data/raw/dataset.csv.dvc")


def _prepare_init(project):
    just, git = shutil.which("just"), shutil.which("git")
    if not just or not git or not (project / ".git").exists():
        pytest.skip("just and git are required")
    run(git, "config", "user.name", "Test User", cwd=project)
    run(git, "config", "user.email", "test@example.com", cwd=project)
    return just, git


def _assert_committed_and_idempotent(project, just, git):
    log = run(git, "log", "--format=%s", "-1", cwd=project)
    assert log.strip() == "chore: initialize project from template"
    assert run(git, "status", "--porcelain", cwd=project).strip() == ""
    assert "Nothing to change" in run(just, "init", "renamed-project", cwd=project)


def test_just_init_on_github_template_layout(tmpfolder):
    """Template layout: project name differs from the fixed package name."""
    cli.main(["--no-config", "--ds-template", "--name", "my-ds-project", "--package", "core", "tpl"])
    project = Path("tpl").resolve()
    just, git = _prepare_init(project)

    assert "Committed" in run(just, "init", "renamed-project", cwd=project)

    pyproject = (project / "pyproject.toml").read_text()
    assert 'name = "renamed-project"' in pyproject
    assert 'authors = [{ name = "Test User", email = "test@example.com" }]' in pyproject
    assert 'packages = ["src/core"]' in pyproject
    assert "Test User" in (project / "LICENSE.txt").read_text()
    assert (project / "README.md").read_text().startswith("# renamed-project\n")
    assert "MLFLOW_EXPERIMENT_NAME=renamed-project" in (project / ".env-template").read_text()
    dockerfile = (project / "Dockerfile").read_text()
    assert "import core" in dockerfile
    assert "renamed-project is ready" in dockerfile
    for path in ("pyproject.toml", "README.md", "CONTRIBUTING.md", "Dockerfile", ".env-template"):
        assert "my-ds-project" not in (project / path).read_text(), path

    _assert_committed_and_idempotent(project, just, git)


def test_just_init_keeps_package_when_it_matches_the_name(project):
    """putup layout: project and package share the same name."""
    just, git = _prepare_init(project)

    assert "Committed" in run(just, "init", "renamed-project", cwd=project)

    pyproject = (project / "pyproject.toml").read_text()
    assert 'name = "renamed-project"' in pyproject
    assert f'packages = ["src/{PROJECT}"]' in pyproject
    readme = (project / "README.md").read_text()
    assert readme.startswith("# renamed-project\n")
    assert f"src/{PROJECT}/" in readme
    assert f"import {PROJECT}" in (project / "Dockerfile").read_text()

    _assert_committed_and_idempotent(project, just, git)
