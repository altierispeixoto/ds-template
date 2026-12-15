# Data Science Template Generator

[![License](https://img.shields.io/github/license/altierispeixoto/ds-template)](LICENSE)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

A professional Data Science project template generator that sets up a standardized, production-ready project structure with best practices in mind.

## 🌟 Features

- ✨ Modern Python project structure
- 🐳 Docker containerization
- 📊 Data versioning with DVC
- 🔍 Code quality tools (Ruff, pre-commit)
- 📓 [marimo](https://marimo.io/) notebook template (reactive, git-friendly `.py` notebooks)
- 🗃️ Organized data directory structure
- 🧪 Testing framework setup
- 🔒 Environment management
- 📝 SQL linting configuration

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher (generated projects require 3.11+)
- [uv](https://github.com/astral-sh/uv) package manager
- [just](https://github.com/casey/just) task runner
- [gh](https://cli.github.com/) GitHub CLI (to create repositories)

### Installation

```bash
uv pip install git+ssh://git@github.com/altierispeixoto/ds-template.git
```

### Create a New Project

There are two ways to start a project:

**Option A: from the GitHub template, with the `ds` command**

```bash
# once per machine: put `ds` on your PATH (see "Setting Up a New Machine")
scripts/install.sh

ds new                                              # asks for name, description and visibility
ds new acme-churn -d "Customer churn model"         # private repo under your account
ds new acme-churn --public --owner my-org --dir ~/work
ds doctor                                           # check tools, logins and the template repository
ds help                                             # all commands; ds new --help for all options
```

`ds new` checks the prerequisites (`git`, `gh` authenticated, `just`, `uv`, git user/email) before creating
anything (and, when it asked for the details, confirms before creating), then creates the repository from the template, clones it, runs `just init` and `just setup`,
and pushes, which triggers CI. If a step fails after the repository was created, it prints how to
continue or start over. Set `DS_TEMPLATE_REPO=owner/repo` to use another template.

The same steps by hand:

```bash
gh repo create acme-churn --template altierispeixoto/ds-template-project --private --clone
cd acme-churn
just init    # renames the project after the folder, sets author/email from git config, commits
just setup   # installs dependencies, initialises DVC, installs the git hooks
git push
```

Projects created from the template use the fixed package name `core` (`src/core/`).

**Option B: with PyScaffold (custom package name)**

```bash
putup --ds-template my_awesome_project
cd my_awesome_project
just setup
just publish # optional: creates a private GitHub repository and pushes
```

## 📁 Project Structure

The generated project follows a well-organized structure:
```
.
├── .dockerignore
├── .env-template
├── .gitattributes
├── .github
│   └── workflows
│       └── ci.yml
├── .git
├── .gitignore
├── .pre-commit-config.yaml
├── CHANGELOG.rst
├── CONTRIBUTING.md
├── Dockerfile
├── LICENSE.txt
├── README.md
├── data
│   ├── .gitignore
│   ├── model_features
│   ├── processed
│   ├── raw
│   └── staging
├── justfile
├── notebooks
│   └── template.py
├── pyproject.toml
├── ruff.toml
├── sql
│   └── .sqlfluff
├── src
│   └── my_awesome_project
└── tests
    ├── __init__.py
    └── test_my_module.py
```

## 🛠️ Technologies Used

| Technology                            | Purpose                                    |
| ------------------------------------- | ------------------------------------------ |
| [uv](https://github.com/astral-sh/uv) | Fast Python package installer and resolver |
| [Docker](https://www.docker.com/)     | Application containerization               |
| [DVC](https://dvc.org/)               | Data & model versioning                    |
| [Ruff](https://beta.ruff.rs/docs/)    | Fast Python linter & formatter             |
| [Pre-commit](https://pre-commit.com/) | Git hooks for code quality                 |

## 🏁 Getting Started

After generating a project (it is already a git repository with an initial commit):

1. `just setup` installs the dependencies with uv, runs `dvc init` and commits it, and installs the
   pre-commit and pre-push hooks. It is safe to run again.
2. `just publish` creates a private GitHub repository with the `gh` CLI and pushes the project
   (`just publish public` for a public one).
3. Every push and pull request runs `.github/workflows/ci.yml` (pre-commit hooks and tests).

Run `just` in a generated project to list all recipes (`test`, `lint`, `notebook`, `pre-commit`, ...).

## 💻 Setting Up a New Machine

Everything needed to create projects lives on GitHub, so after a reinstall:

```bash
# 1. Tools: git and gh from your package manager, then uv and just
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install rust-just

# 2. Identity
gh auth login
git config --global user.name "Your Name"
git config --global user.email "you@example.com"

# 3. The ds command
gh repo clone altierispeixoto/ds-template ~/work/projects/ds-template
~/work/projects/ds-template/scripts/install.sh
```

`install.sh` links `ds` into `~/.local/bin`, adds that directory to the PATH (fish) or tells you how to
(bash/zsh), and runs `ds doctor` to list any missing prerequisite. It is safe to re-run.

Existing projects come back with `gh repo clone` + `just setup`. Their data comes back with `dvc pull`
only if a DVC remote was configured (`uv run dvc remote add -d storage s3://bucket/path && uv run dvc push`):
without one, data in `data/` exists only on the machine that created it.

## 🧩 Maintaining the GitHub Template

The template repository is generated from this extension, so change templates here and rebuild it:

```bash
ds template rebuild                                       # renders the project into ../ds-template-project, locks dependencies, stages changes
git -C ../ds-template-project diff --cached                 # review
git -C ../ds-template-project commit -m "chore: update template"
git -C ../ds-template-project push
```

The script renders the project with placeholder values (`my-ds-project`, `Your Name`, `you@example.com`)
that `just init` replaces. Files are synced with `rsync --delete`, so do not edit the template repository by hand.

The first time, create the GitHub repository and mark it as a template:

```bash
cd ../ds-template-project
git commit -m "chore: initial template"
gh repo create altierispeixoto/ds-template-project --public --source . --push
gh repo edit altierispeixoto/ds-template-project --template
```

## 🧹 Code Quality Tools

### Pre-commit Hooks

The template comes with pre-configured git hooks using pre-commit. To set up:

1. Install pre-commit in your environment:
   ```bash
   uv pip install pre-commit
   ```

2. Install the git hooks:
   ```bash
   pre-commit install
   ```

Now, pre-commit will automatically run on every commit. You can also run it manually:
```bash
pre-commit run --all-files
```

### Ruff (Linter & Formatter)

Ruff is configured and ready to use in your project. To run:

1. Check code style:
   ```bash
   ruff check .
   ```

2. Auto-fix issues:
   ```bash
   ruff check --fix .
   ```

3. Format code:
   ```bash
   ruff format .
   ```

The configuration for Ruff is in `ruff.toml`. Key features enabled:
- Code formatting (replacement for black)
- Import sorting (replacement for isort)
- Code linting (replacement for flake8)
- Type checking
- Best practices enforcement

3. Set up your environment:
   ```bash
   # Copy environment template
   cp .env-template .env

   # Edit .env with your configurations
   ```

## 📚 Documentation

- See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines
- Check [CHANGELOG.rst](CHANGELOG.rst) for version history
- Review [justfile](justfile) for common commands

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Inspired by best practices from the data science community
- Built with modern Python tooling
- Designed for scalability and reproducibility
