#!/bin/sh
# Builds the trial's games into build/playtest/games: clean (as it is in HEAD), a, b and c (with planted bugs).
# The bugs are put into temporary git worktrees, never into your own files.
set -eu
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
games="$PWD/build/playtest/games"
trees=$(mktemp -d)
trap 'for v in clean a b c; do git worktree remove --force "$trees/$v" 2>/dev/null || true; done; rmdir "$trees"' EXIT
mkdir -p "$games"
for v in clean a b c; do
    git worktree add --quiet --detach "$trees/$v" HEAD
    if [ "$v" != clean ]; then git -C "$trees/$v" apply "$PWD/tools/playtest/trial/bugs-$v.patch"; fi
    echo "Building $v..."
    (cd "$trees/$v" && ./gradlew html:dist --quiet --console=plain >"$trees/$v.log" 2>&1) || { cat "$trees/$v.log"; exit 1; }
    rm -f "$trees/$v.log"
    rm -rf "${games:?}/$v"
    cp -R "$trees/$v/html/build/dist" "$games/$v"
done
echo "Ready in $games"
