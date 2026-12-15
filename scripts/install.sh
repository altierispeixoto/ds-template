#!/usr/bin/env bash
# Install the `new-ds-project` command on this machine (safe to re-run).
#
#   gh repo clone altierispeixoto/ds-template ~/work/projects/ds-template
#   ~/work/projects/ds-template/scripts/install.sh
#
# Links scripts/new-ds-project.sh into ~/.local/bin, makes sure that directory is on
# the PATH and reports any missing prerequisite (git, gh, uv, just).
set -euo pipefail

BIN_DIR="$HOME/.local/bin"
COMMAND="new-ds-project"
SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/new-ds-project.sh"
LINK="$BIN_DIR/$COMMAND"

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok() { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!\033[0m %s\n' "$*"; }

# ---------------------------------------------------------------------------
# 1. Link the command
# ---------------------------------------------------------------------------
info "Installing $COMMAND"
mkdir -p "$BIN_DIR"
if [ -e "$LINK" ] && [ ! -L "$LINK" ]; then
    mv "$LINK" "$LINK.backup"
    warn "Existing $LINK was not a link: moved it to $LINK.backup"
fi
ln -sfn "$SCRIPT" "$LINK"
ok "$LINK -> $SCRIPT"

# ---------------------------------------------------------------------------
# 2. Make sure ~/.local/bin is on the PATH
# ---------------------------------------------------------------------------
case ":$PATH:" in
    *":$BIN_DIR:"*) ok "$BIN_DIR is on your PATH" ;;
    *)
        case "$(basename "${SHELL:-}")" in
            fish)
                fish -c "fish_add_path --universal '$BIN_DIR'"
                ok "Added $BIN_DIR to the fish PATH (open a new terminal)"
                ;;
            zsh) warn "Add to ~/.zshrc, then open a new terminal:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
            *) warn "Add to ~/.bashrc, then open a new terminal:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
        esac
        ;;
esac

# ---------------------------------------------------------------------------
# 3. Check prerequisites
# ---------------------------------------------------------------------------
info "Checking prerequisites"
missing=0
check() {
    if command -v "$1" >/dev/null; then
        ok "$1"
    else
        warn "$1 is missing: $2"
        missing=1
    fi
}
check git "install it with your package manager"
check gh "https://cli.github.com/ (then: gh auth login)"
check uv "curl -LsSf https://astral.sh/uv/install.sh | sh"
check just "uv tool install rust-just"

if command -v gh >/dev/null && ! gh auth status >/dev/null 2>&1; then
    warn "gh is not authenticated: run 'gh auth login'"
    missing=1
fi
if ! git config user.name >/dev/null 2>&1 || ! git config user.email >/dev/null 2>&1; then
    warn "git identity is not set: git config --global user.name '...' && git config --global user.email '...'"
    missing=1
fi

echo
if [ "$missing" -eq 0 ]; then
    ok "All set. Create a project with: $COMMAND <name>   ($COMMAND --help)"
else
    warn "$COMMAND is installed; fix the items above before using it."
fi
