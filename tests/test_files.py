from pathlib import Path

import pytest
import tomlkit
import yaml
from pyscaffold import cli

from pyscaffoldext.ds_template.extension import DATA_FOLDERS, NamespaceError

PROJECT = "my_project"

EXPECTED_FILES = (
    ".gitignore",
    ".gitattributes",
    ".github/workflows/ci.yml",
    ".dockerignore",
    ".env-template",
    ".pre-commit-config.yaml",
    "CHANGELOG.rst",
    "CONTRIBUTING.md",
    "Dockerfile",
    "LICENSE.txt",
    "README.md",
    "justfile",
    "pyproject.toml",
    "ruff.toml",
    "data/.gitignore",
    *(f"data/{folder}/.gitignore" for folder in DATA_FOLDERS),
    "notebooks/template.py",
    "sql/.sqlfluff",
    f"src/{PROJECT}/__init__.py",
    "tests/__init__.py",
    "tests/test_my_module.py",
)

UNWANTED_FILES = (
    "setup.cfg",
    "setup.py",
    "tox.ini",
    "README.rst",
    "AUTHORS.rst",
    "docs",
    f"src/{PROJECT}/skeleton.py",
    "tests/test_skeleton.py",
)


@pytest.fixture
def project(tmpfolder):
    # --no-config: avoid extra config from dev's machine interference
    cli.main(["--no-config", "--ds-template", PROJECT])
    return Path(PROJECT)


def test_expected_files(project):
    missing = [f for f in EXPECTED_FILES if not (project / f).exists()]
    assert not missing


def test_default_pyscaffold_files_are_removed(project):
    present = [f for f in UNWANTED_FILES if (project / f).exists()]
    assert not present


def test_placeholders_are_rendered(project):
    readme = (project / "README.md").read_text()
    assert readme.startswith(f"# {PROJECT}\n")
    assert "====" not in readme  # PyScaffold's RST ${title} must not leak into markdown

    for path in project.rglob("*"):
        if path.is_file() and ".git" not in path.parts:
            for placeholder in ("${name}", "${package}", "${title}", "${license}", "${author}"):
                assert placeholder not in path.read_text(), f"{placeholder} left in {path}"


def test_config_files_are_valid(project):
    pyproject = tomlkit.parse((project / "pyproject.toml").read_text())
    assert pyproject["project"]["name"] == PROJECT
    assert pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == [f"src/{PROJECT}"]
    assert "pytest" in " ".join(pyproject["dependency-groups"]["dev"])

    ruff = tomlkit.parse((project / "ruff.toml").read_text())
    assert ruff["lint"]["isort"]["known-first-party"] == [PROJECT]

    pre_commit = yaml.safe_load((project / ".pre-commit-config.yaml").read_text())
    assert pre_commit["repos"]

    ci = yaml.safe_load((project / ".github/workflows/ci.yml").read_text())
    steps = " ".join(step.get("run", "") for step in ci["jobs"]["checks"]["steps"])
    assert "pre-commit run --all-files" in steps
    assert "pytest" in steps

    notebook = (project / "notebooks/template.py").read_text()
    compile(notebook, "template.py", "exec")  # valid Python
    assert "app = marimo.App(" in notebook
    assert f"    import {PROJECT}\n" in notebook
    assert "marimo" in " ".join(pyproject["dependency-groups"]["dev"])


def test_package_name_differs_from_project_name(tmpfolder):
    cli.main(["--no-config", "--ds-template", "my-ds-project"])
    project = Path("my-ds-project")
    assert (project / "src/my_ds_project/__init__.py").exists()
    pyproject = tomlkit.parse((project / "pyproject.toml").read_text())
    assert pyproject["project"]["name"] == "my-ds-project"
    assert pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] == ["src/my_ds_project"]


def test_pretend(tmpfolder):
    cli.main(["--no-config", "--pretend", "--ds-template", PROJECT])
    assert not Path(PROJECT).exists()


def test_namespace_is_rejected(tmpfolder):
    with pytest.raises(NamespaceError):
        cli.main(["--no-config", "--namespace", "test", "--ds-template", PROJECT])
