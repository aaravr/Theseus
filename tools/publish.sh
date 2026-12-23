#!/usr/bin/env bash
# Push main when its last commit carries a Reviewed-By trailer from a provider other than its Coded-By.
# Run from cron. Plain shell, no model involved. Writes one line per run to runs/publish.log.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs
log() { echo "$(date -Is) $*" >> runs/publish.log; }
git fetch -q origin main || { log "fetch failed"; exit 0; }
tip=$(git rev-parse refs/heads/main)
base=$(git rev-parse refs/remotes/origin/main)
[ "$tip" = "$base" ] && exit 0
git merge-base --is-ancestor "$base" "$tip" || { log "diverged"; exit 1; }
reviewer=$(git log -1 --format='%(trailers:key=Reviewed-By,valueonly)' "$tip")
case "$reviewer" in
    codex|gemini|claude|qwen-local) ;;
    *) log "waiting for a single known reviewer"; exit 0 ;;
esac
# Include all coding rounds since the preceding review.
seen=false
for commit in $(git rev-list --first-parent "$base..$tip"); do
    if [ "$commit" != "$tip" ] && [ -n "$(git log -1 --format='%(trailers:key=Reviewed-By,valueonly)' "$commit")" ]; then
        break
    fi
    coder=$(git log -1 --format='%(trailers:key=Coded-By,valueonly)' "$commit")
    case "$coder" in
        "") continue ;;
        "$reviewer") log "refused self-review"; exit 0 ;;
        codex|gemini|claude|qwen-local) seen=true ;;
        *) log "unknown coder"; exit 0 ;;
    esac
done
$seen || { log "missing coder"; exit 0; }
git push -q origin "$tip:refs/heads/main" && log "pushed $tip reviewed by $reviewer" || log "push failed"
