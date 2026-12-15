#!/usr/bin/env bash
# `ds doctor`: check that everything `ds new` needs is installed and configured.
# Exits non-zero when something is missing.
set -uo pipefail

TEMPLATE_REPO=${DS_TEMPLATE_REPO:-altierispeixoto/ds-template-project}

ok() { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
bad() {
    printf '\033[1;31m✗\033[0m %s\n' "$*"
    problems=$((problems + 1))
}
problems=0

check_tool() {
    if command -v "$1" >/dev/null; then ok "$1 ($("$1" --version 2>/dev/null | head -n 1))"; else bad "$1 is missing: $2"; fi
}
check_tool git "install it with your package manager"
check_tool gh "https://cli.github.com/"
check_tool uv "curl -LsSf https://astral.sh/uv/install.sh | sh"
check_tool just "uv tool install rust-just"

if command -v gh >/dev/null; then
    if gh auth status >/dev/null 2>&1; then
        ok "gh is authenticated as $(gh api user --jq .login 2>/dev/null || echo '?')"
        if gh repo view "$TEMPLATE_REPO" >/dev/null 2>&1; then
            ok "template $TEMPLATE_REPO is reachable"
        else
            bad "template $TEMPLATE_REPO not found (publish it or set DS_TEMPLATE_REPO)"
        fi
    else
        bad "gh is not authenticated: run 'gh auth login'"
    fi
fi

if git config user.name >/dev/null 2>&1 && git config user.email >/dev/null 2>&1; then
    ok "git identity: $(git config user.name) <$(git config user.email)>"
else
    bad "git identity is not set: git config --global user.name '...' && git config --global user.email '...'"
fi

case ":$PATH:" in
    *":$HOME/.local/bin:"*) ok "$HOME/.local/bin is on your PATH" ;;
    *) bad "$HOME/.local/bin is not on your PATH (run scripts/install.sh)" ;;
esac

echo
if [ "$problems" -eq 0 ]; then
    ok "Ready: ds new <name>"
else
    printf '\033[1;31m%s problem(s) found.\033[0m\n' "$problems"
    exit 1
fi
