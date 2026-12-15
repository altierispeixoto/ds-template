#!/usr/bin/env bash
# Install the `ds` command on this machine (safe to re-run).
#
#   gh repo clone altierispeixoto/ds-template ~/work/projects/ds-template
#   ~/work/projects/ds-template/scripts/install.sh
#
# Links scripts/ds into ~/.local/bin, makes sure that directory is on the PATH
# and runs `ds doctor` to report any missing prerequisite.
set -euo pipefail

BIN_DIR="$HOME/.local/bin"
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LINK="$BIN_DIR/ds"

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok() { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!\033[0m %s\n' "$*"; }

# ---------------------------------------------------------------------------
# 1. Link the command
# ---------------------------------------------------------------------------
info "Installing ds"
mkdir -p "$BIN_DIR"
if [ -e "$LINK" ] && [ ! -L "$LINK" ]; then
    mv "$LINK" "$LINK.backup"
    warn "Existing $LINK was not a link: moved it to $LINK.backup"
fi
ln -sfn "$SCRIPTS_DIR/ds" "$LINK"
ok "$LINK -> $SCRIPTS_DIR/ds"

# Remove the link of the previous command name (only if it points into this repository)
OLD_LINK="$BIN_DIR/new-ds-project"
if [ -L "$OLD_LINK" ] && [[ "$(readlink "$OLD_LINK")" == "$SCRIPTS_DIR/"* ]]; then
    rm "$OLD_LINK"
    ok "Removed the old new-ds-project command (use: ds new)"
fi

# ---------------------------------------------------------------------------
# 2. Make sure ~/.local/bin is on the PATH
# ---------------------------------------------------------------------------
case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *)
        case "$(basename "${SHELL:-}")" in
            fish)
                fish -c "fish_add_path --universal '$BIN_DIR'"
                ok "Added $BIN_DIR to the fish PATH (open a new terminal)"
                PATH="$BIN_DIR:$PATH"
                ;;
            zsh) warn "Add to ~/.zshrc, then open a new terminal:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
            *) warn "Add to ~/.bashrc, then open a new terminal:  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
        esac
        ;;
esac

# ---------------------------------------------------------------------------
# 3. Check prerequisites
# ---------------------------------------------------------------------------
info "Checking prerequisites (ds doctor)"
"$SCRIPTS_DIR/doctor.sh" || warn "ds is installed; fix the items above before running 'ds new'."
