#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs
exec 9>runs/publish.lock
flock -n 9 || exit 0
exec >>runs/publish.log 2>&1
log() { echo "$(date -Is) $*"; }
stop() { log "$*"; exit 1; }

git fetch -q --no-tags origin || stop "fetch failed"
tip=$(git rev-parse refs/heads/develop)
remote=refs/remotes/origin/develop
if git show-ref --verify --quiet "$remote"; then
    git merge-base --is-ancestor "$remote" "$tip" || stop "develop behind or diverged"
fi
git push -q origin "$tip:refs/heads/develop" || stop "develop push failed"

base=$(git rev-parse refs/remotes/origin/main)
local_main=$(git rev-parse refs/heads/main)
git merge-base --is-ancestor "$base" "$tip" || stop "main diverged from develop"
git merge-base --is-ancestor "$local_main" "$tip" || stop "local main diverged"
[ "$base" != "$tip" ] || exit 0
reviewer=$(git log -1 --format='%(trailers:key=Reviewed-By,valueonly)' "$tip")
case "$reviewer" in
    codex|gemini|claude|qwen-local) ;;
    *) log "waiting for a single known reviewer"; exit 0 ;;
esac
seen=false
commits=$(git rev-list "$base..$tip")
for commit in $commits; do
    coder=$(git log -1 --format='%(trailers:key=Coded-By,valueonly)' "$commit")
    case "$coder" in
        "") continue ;;
        "$reviewer") log "refused self-review"; exit 0 ;;
        codex|gemini|claude|qwen-local) seen=true ;;
        *) log "unknown coder"; exit 0 ;;
    esac
done
$seen || { log "missing coder"; exit 0; }

tmp=$(mktemp -d)
cleanup() {
    git worktree remove --force "$tmp/check" || true
    rmdir "$tmp"
}
trap cleanup EXIT
git worktree add -q --detach "$tmp/check" "$tip"
if [ -d .venv ]; then
    ln -s "$PWD/.venv" "$tmp/check/.venv"
fi
log "checking $tip"
make -C "$tmp/check" check || stop "check failed $tip"
log "check passed $tip"
worktrees=$(git worktree list --porcelain)
if grep -qx "branch refs/heads/main" <<<"$worktrees"; then
    stop "main is checked out"
fi
git update-ref refs/heads/main "$tip" "$local_main" || stop "cannot advance main"
git push -q origin "$tip:refs/heads/main" || stop "main push failed"
log "pushed $tip reviewed by $reviewer"
