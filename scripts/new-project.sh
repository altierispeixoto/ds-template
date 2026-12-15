#!/usr/bin/env bash
# `ds new`: create a Data Science project on GitHub from the ds-template-project template,
# clone it, personalise it, install everything and push.
#
# Usage: ds new [name] [options]      (see ds new --help)
# Without a name (in a terminal) it asks for the name, description and visibility.
set -Eeuo pipefail

TEMPLATE_REPO=${DS_TEMPLATE_REPO:-altierispeixoto/ds-template-project}
VISIBILITY="private"
OWNER=""
DESCRIPTION=""
PARENT_DIR="$PWD"
VISIBILITY_SET=0
RUN_SETUP=1
RUN_PUSH=1
CREATED_REMOTE=0

usage() {
    cat <<EOF
Usage: ${DS_PROG:-$(basename "$0")} [name] [options]

Without a name, you are asked for the name, description and visibility.

Create a GitHub repository from the template, clone it and configure it:
  1. gh repo create <owner>/<name> --template $TEMPLATE_REPO
  2. clone it into <dir>/<name>
  3. just init   (project name, author and email from your git config; commits)
  4. just setup  (uv sync, dvc init, git hooks; commits DVC)
  5. git push    (triggers the CI workflow)

Options:
  -p, --public             Create a public repository
      --private            Create a private repository (default)
  -o, --owner OWNER        GitHub user or organisation (default: the authenticated user)
  -d, --description TEXT   Repository and pyproject.toml description
  -t, --template REPO      Template repository (default: \$DS_TEMPLATE_REPO or $TEMPLATE_REPO)
      --dir PATH           Parent directory for the clone (default: current directory)
      --no-setup           Skip 'just setup' (no dependency install, DVC or hooks)
      --no-push            Do not push the configuration commits
  -h, --help               Show this help
EOF
}

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok() { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
die() {
    printf '\033[1;31merror:\033[0m %s\n' "$*" >&2
    if [ "$CREATED_REMOTE" -eq 1 ]; then on_error; fi
    exit 1
}

# ---------------------------------------------------------------------------
# Arguments
# ---------------------------------------------------------------------------
NAME=""
while [ $# -gt 0 ]; do
    case "$1" in
        -p | --public) VISIBILITY="public"; VISIBILITY_SET=1 ;;
        --private) VISIBILITY="private"; VISIBILITY_SET=1 ;;
        -o | --owner) OWNER=${2:?"--owner requires a value"}; shift ;;
        -d | --description) DESCRIPTION=${2:?"--description requires a value"}; shift ;;
        -t | --template) TEMPLATE_REPO=${2:?"--template requires a value"}; shift ;;
        --dir) PARENT_DIR=${2:?"--dir requires a value"}; shift ;;
        --no-setup) RUN_SETUP=0 ;;
        --no-push) RUN_PUSH=0 ;;
        -h | --help) usage; exit 0 ;;
        -*) usage >&2; die "unknown option: $1" ;;
        *)
            [ -z "$NAME" ] || die "only one project name is allowed (got '$NAME' and '$1')"
            NAME="$1"
            ;;
    esac
    shift
done

valid_name() { [[ "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; }

# Interactive mode: no name given and attached to a terminal
INTERACTIVE=0
if [ -z "$NAME" ] && { [ -t 0 ] || [ "${DS_FORCE_INTERACTIVE:-0}" = 1 ]; }; then
    INTERACTIVE=1
    ask() { # ask <prompt> <default>: prints the answer (or the default)
        local answer
        read -r -p "$1${2:+ [$2]}: " answer || answer=""
        printf '%s' "${answer:-$2}"
    }
    while :; do
        NAME=$(ask "Project name" "")
        if [ -z "$NAME" ]; then
            echo "  A name is required." >&2
        elif ! valid_name "$NAME"; then
            echo "  Use letters, digits, '.', '-' or '_' (no spaces)." >&2
        else
            break
        fi
    done
    [ -n "$DESCRIPTION" ] || DESCRIPTION=$(ask "Description (optional)" "")
    if [ "$VISIBILITY_SET" -eq 0 ]; then
        while :; do
            VISIBILITY=$(ask "Visibility (private/public)" "private")
            case "$VISIBILITY" in
                private | public) break ;;
                *) echo "  Answer 'private' or 'public'." >&2 ;;
            esac
        done
    fi
fi

[ -n "$NAME" ] || { usage >&2; exit 1; }
valid_name "$NAME" || die "invalid name '$NAME': use letters, digits, '.', '-' or '_'"

# ---------------------------------------------------------------------------
# Pre-flight checks (nothing is created before all of them pass)
# ---------------------------------------------------------------------------
info "Checking prerequisites"
for tool in git gh just; do
    command -v "$tool" >/dev/null || die "'$tool' is not installed"
done
if [ "$RUN_SETUP" -eq 1 ]; then
    command -v uv >/dev/null || die "'uv' is not installed (or use --no-setup)"
fi
gh auth status >/dev/null 2>&1 || die "gh is not authenticated: run 'gh auth login'"
git config user.name >/dev/null || die "git user.name is not set: git config --global user.name 'Your Name'"
git config user.email >/dev/null || die "git user.email is not set: git config --global user.email you@example.com"

[ -n "$OWNER" ] || OWNER=$(gh api user --jq .login)
FULL_NAME="$OWNER/$NAME"
PARENT_DIR=$(cd "$PARENT_DIR" && pwd) || die "directory does not exist: $PARENT_DIR"
TARGET="$PARENT_DIR/$NAME"

[ ! -e "$TARGET" ] || die "$TARGET already exists"
if gh repo view "$FULL_NAME" >/dev/null 2>&1; then
    die "repository $FULL_NAME already exists on GitHub"
fi
gh repo view "$TEMPLATE_REPO" >/dev/null 2>&1 || die "template repository $TEMPLATE_REPO not found"
ok "Ready to create $FULL_NAME ($VISIBILITY) from $TEMPLATE_REPO"
if [ "$INTERACTIVE" -eq 1 ]; then
    echo "   Directory:   $TARGET"
    [ -z "$DESCRIPTION" ] || echo "   Description: $DESCRIPTION"
    read -r -p "Create it? [Y/n] " confirm || confirm="n"
    case "$confirm" in
        "" | [Yy] | [Yy][Ee][Ss]) ;;
        *) echo "Cancelled. Nothing was created."; exit 0 ;;
    esac
fi

# From here on, explain how to recover if anything fails
on_error() {
    printf '\n\033[1;31mFailed.\033[0m ' >&2
    if [ "$CREATED_REMOTE" -eq 1 ]; then
        cat >&2 <<EOF
The repository $FULL_NAME was created. You can either:
  - fix the problem and continue inside $TARGET (just init / just setup / git push), or
  - start over: gh repo delete $FULL_NAME --yes && rm -rf "$TARGET"
EOF
    else
        echo "Nothing was created." >&2
    fi
}
trap on_error ERR

# ---------------------------------------------------------------------------
# 1. Create the repository from the template
# ---------------------------------------------------------------------------
info "Creating $FULL_NAME"
create_args=("$FULL_NAME" --template "$TEMPLATE_REPO" "--$VISIBILITY")
[ -z "$DESCRIPTION" ] || create_args+=(--description "$DESCRIPTION")
gh repo create "${create_args[@]}" >/dev/null
CREATED_REMOTE=1

# GitHub copies the template asynchronously: wait until the default branch exists
for _ in $(seq 1 30); do
    branches=$(gh api "repos/$FULL_NAME/branches" --jq length 2>/dev/null || echo 0)
    [ "$branches" -gt 0 ] && break
    sleep 2
done
[ "$branches" -gt 0 ] || die "timed out waiting for GitHub to populate $FULL_NAME"
ok "Repository created"

# ---------------------------------------------------------------------------
# 2. Clone
# ---------------------------------------------------------------------------
info "Cloning into $TARGET"
gh repo clone "$FULL_NAME" "$TARGET" -- --quiet
cd "$TARGET"

# ---------------------------------------------------------------------------
# 3. Personalise (name, author, email, description) and commit
# ---------------------------------------------------------------------------
if [ -n "$DESCRIPTION" ]; then
    escaped=${DESCRIPTION//\\/\\\\}
    escaped=${escaped//\"/\\\"}
    DESC_TOML="$escaped" awk '
        !done && /^description = "/ { print "description = \"" ENVIRON["DESC_TOML"] "\""; done = 1; next }
        { print }
    ' pyproject.toml >pyproject.toml.tmp && mv pyproject.toml.tmp pyproject.toml
fi

info "Personalising the project (just init)"
just init "$NAME"

# ---------------------------------------------------------------------------
# 4. Install dependencies, DVC and git hooks
# ---------------------------------------------------------------------------
if [ "$RUN_SETUP" -eq 1 ]; then
    info "Installing dependencies, DVC and git hooks (just setup)"
    just setup
fi

# ---------------------------------------------------------------------------
# 5. Push
# ---------------------------------------------------------------------------
if [ "$RUN_PUSH" -eq 1 ]; then
    info "Pushing configuration commits"
    git push --quiet origin HEAD
fi

trap - ERR
echo
ok "Project ready: $TARGET"
echo "   GitHub: https://github.com/$FULL_NAME"
[ "$RUN_PUSH" -eq 1 ] || echo "   Push when ready: git -C \"$TARGET\" push"
[ "$RUN_SETUP" -eq 1 ] || echo "   Then run: cd \"$TARGET\" && just setup"
echo "   Next: cd \"$TARGET\" && just notebook"
