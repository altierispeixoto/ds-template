"""PyScaffold extension that scaffolds a Data Science project."""

from functools import partial

from pyscaffold.actions import Action, ActionParams, ScaffoldOpts, Structure
from pyscaffold.extensions import Extension, include
from pyscaffold.extensions.no_skeleton import NoSkeleton
from pyscaffold.operations import no_overwrite
from pyscaffold.templates import get_template
from pyscaffold.templates import license as license_template

from . import templates

NO_OVERWRITE = no_overwrite()

template = partial(get_template, relative_to=templates)

DATA_FOLDERS = ("raw", "staging", "processed", "model_features")
"""Sub-folders created inside ``data/`` (contents ignored by git, tracked by DVC)"""


class NamespaceError(RuntimeError):
    """No namespace is allowed"""

    DEFAULT_MESSAGE = "It's not possible to define a custom namespace when using ``--ds-template``."

    def __init__(self, message=DEFAULT_MESSAGE, *args, **kwargs):
        super().__init__(message, *args, **kwargs)


class CustomExtension(Extension):
    """Generate a Data Science project (uv, DVC, Docker, Ruff, marimo, pre-commit, just)"""

    def augment_cli(self, parser):
        """Add the ``--ds-template`` flag, which also activates ``--no-skeleton``."""
        parser.add_argument(
            self.flag,
            help=self.help_text,
            nargs=0,
            action=include(NoSkeleton(), self),
        )
        return self

    def activate(self, actions: list[Action]) -> list[Action]:
        """Activate extension, see :obj:`~pyscaffold.extension.Extension.activate`."""
        actions = self.register(actions, process_options, after="get_default_options")
        actions = self.register(actions, add_files)
        return actions


def process_options(struct: Structure, opts: ScaffoldOpts) -> ActionParams:
    """Enforce the policies of the extension. See :obj:`pyscaffold.actions.Action`.

    Namespaces are not supported because the generated ``pyproject.toml`` expects
    the package to live directly under ``src/``.
    """
    if opts.get("namespace"):
        raise NamespaceError()
    return struct, opts


def add_files(struct: Structure, opts: ScaffoldOpts) -> ActionParams:
    """Replace PyScaffold's default structure (setup.cfg, tox, sphinx docs, ...)
    with the Data Science layout. See :obj:`pyscaffold.actions.Action`.
    """
    data_subfolder_gitignore = (template("gitignore_all"), NO_OVERWRITE)

    files: Structure = {
        # Tools
        ".gitignore": (get_template("gitignore"), NO_OVERWRITE),
        ".gitattributes": (template("gitattributes"), NO_OVERWRITE),
        ".github": {"workflows": {"ci.yml": (template("ci_yml"), NO_OVERWRITE)}},
        "ruff.toml": (template("ruff_toml"), NO_OVERWRITE),
        ".env-template": (template("env"), NO_OVERWRITE),
        "Dockerfile": (template("dockerfile"), NO_OVERWRITE),
        ".dockerignore": (template("dockerignore"), NO_OVERWRITE),
        "justfile": (template("justfile"), NO_OVERWRITE),
        ".pre-commit-config.yaml": (template("pre-commit-config"), NO_OVERWRITE),
        # Project configuration
        "pyproject.toml": (template("pyproject_toml"), NO_OVERWRITE),
        # Essential docs
        "README.md": (template("readme_md"), NO_OVERWRITE),
        "LICENSE.txt": (license_template, NO_OVERWRITE),
        "CHANGELOG.rst": (get_template("changelog"), NO_OVERWRITE),
        "CONTRIBUTING.md": (template("contributing"), NO_OVERWRITE),
        # Code
        "src": {opts["package"]: {"__init__.py": ("", NO_OVERWRITE)}},
        "sql": {".sqlfluff": (template("sqlfluff"), NO_OVERWRITE)},
        "notebooks": {"template.py": (template("notebook_py"), NO_OVERWRITE)},
        "data": {
            ".gitignore": (template("gitignore_data"), NO_OVERWRITE),
            **{folder: {".gitignore": data_subfolder_gitignore} for folder in DATA_FOLDERS},
        },
        # Tests
        "tests": {
            "__init__.py": ("", NO_OVERWRITE),
            "test_my_module.py": (template("pytest"), NO_OVERWRITE),
        },
    }

    return files, opts
