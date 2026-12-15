#!/usr/bin/env bash
# Build (or refresh) the GitHub template repository from this extension's output.
#
# Usage: scripts/build_github_template.sh <target-dir>
#
# The project is rendered with placeholder values (name, author, email) and a fixed
# package name, so the repository can be used as a GitHub template as-is; `just init`
# personalises a project created from it. Re-running the script on an existing
# template repository replaces its files (keeping .git) and stages the changes for review.
set -euo pipefail

TEMPLATE_NAME="my-ds-project"
PACKAGE="core"
AUTHOR="Your Name"
EMAIL="you@example.com"
DESCRIPTION="A data science project"

target=${1:?"usage: $0 <target-dir>"}
repo_root=$(cd "$(dirname "$0")/.." && pwd)
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT

# PyScaffold reads the author/email from git config: use an isolated one with placeholders
cat > "$workdir/gitconfig" <<GITCONFIG
[user]
    name = $AUTHOR
    email = $EMAIL
[init]
    defaultBranch = main
GITCONFIG

echo "Rendering template..."
(
    cd "$workdir"
    GIT_CONFIG_GLOBAL="$workdir/gitconfig" GIT_CONFIG_NOSYSTEM=1 \
        uv run --project "$repo_root" --quiet putup --no-config --ds-template \
        --name "$TEMPLATE_NAME" --package "$PACKAGE" --description "$DESCRIPTION" \
        project
)

echo "Locking dependencies..."
(cd "$workdir/project" && uv lock --quiet)

mkdir -p "$target"
rsync -a --delete --exclude .git "$workdir/project/" "$target/"

if [ ! -d "$target/.git" ]; then
    git -C "$target" init --quiet --initial-branch main
fi
git -C "$target" add -A

echo
echo "Template written to $target (changes staged, not committed)."
echo "Review:  git -C $target status"
echo "Commit:  git -C $target commit -m 'chore: update template'"
