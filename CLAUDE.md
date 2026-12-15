# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Is

A PyScaffold extension (`ds-template`) that generates production-ready Data Science project scaffolding. When run as `putup --ds-template my_project`, it creates a full DS project with DVC, Docker, Ruff, pre-commit, Hydra, a marimo notebook template, and a justfile task runner.

The extension is registered via entry point `pyscaffoldext.ds_template.extension:CustomExtension`.

## Commands

```bash
# Install dependencies
uv sync

# Run tests (coverage enabled by default via pyproject.toml)
pytest

# Run a single test file
pytest tests/test_files.py

# Lint and format
ruff check .
ruff check --fix .
ruff format .

# Pre-commit (run manually without committing)
pre-commit run --all-files
```

## Architecture

**`src/pyscaffoldext/ds_template/extension.py`** — Core logic. `CustomExtension` hooks into PyScaffold's pipeline to inject template files, add dependencies, and enforce namespace conventions.

**`src/pyscaffoldext/ds_template/templates/`** — Jinja-style template files rendered into the generated project. Each `.template` file maps to a file in the output project (e.g., `dockerfile.template` → `Dockerfile`, `justfile.template` → `justfile`).

**`tests/`** — Tests validate that:
- The `--ds-template` entry point and flag are registered (`test_entry_points.py`)
- The generated structure, rendered placeholders and config files are correct, `--pretend` works and `--namespace` is rejected (`test_files.py`)
- The generated project passes `ruff check`/`ruff format --check` and its data `.gitignore` rules work with git (`test_generated_project.py`, marked `slow`/`system`)

**`scripts/build_github_template.sh`** — Renders the extension output (placeholder name `my-ds-project`, fixed package `core`) into the GitHub template repository (`../ds-template-project`). Change templates here, never in the template repo.

**`scripts/ds`** — The `ds` CLI (`ds new`, `ds doctor`, `ds template rebuild`) dispatching to the scripts below; resolves its own symlink to find them (`tests/test_ds_command.py`).

**`scripts/new-project.sh`** — `ds new`: project creation from the GitHub template (gh repo create → clone → `just init` → `just setup` → push), interactive prompts when no name is given in a terminal (`DS_FORCE_INTERACTIVE=1` forces them in tests). Tested end-to-end against a fake `gh` in `tests/test_new_project_script.py`.

**`scripts/doctor.sh`** — `ds doctor`: checks tools, gh login, template reachability, git identity and PATH.

**`scripts/install.sh`** — Links `ds` into `~/.local/bin`, removes the old `new-ds-project` link and runs `ds doctor` (tested with a fake HOME in `tests/test_install_script.py`).

**`conftest.py` / `helpers.py`** — Shared test fixtures and utilities for spinning up a temporary PyScaffold project environment.

## Key Patterns

- Adding a new file to the generated output means creating a `name.template` in `templates/` and registering it in `extension.py`'s structure update.
- Templates use Python string formatting compatible with PyScaffold's rendering pipeline.
- PyScaffold renders templates with `string.Template.safe_substitute`: in shell/just code avoid `$name`, `$package`, `$author`, `$email`, `$license`, `$year` (or escape as `$$`).
- Tests that invoke the extension typically use `putup` within a temp directory via helpers in `conftest.py`.
