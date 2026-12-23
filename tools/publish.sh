#!/usr/bin/env bash
# Push main when its last commit carries a Reviewed-By trailer from a provider other than its Coded-By.
# Run from cron. Plain shell, no model involved. Writes one line per run to runs/publish.log.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs
log() { echo "$(date -Is) $*" >> runs/publish.log; }
git fetch -q origin main || { log "fetch failed"; exit 0; }
[ "$(git rev-parse main)" = "$(git rev-parse origin/main)" ] && exit 0
reviewer=$(git log -1 --format='%(trailers:key=Reviewed-By,valueonly)' main | tr -d '[:space:]')
coder=$(git log -1 --format='%(trailers:key=Coded-By,valueonly)' main | tr -d '[:space:]')
if [ -z "$reviewer" ]; then log "waiting: last commit not reviewed"; exit 0; fi
if [ -n "$coder" ] && [ "$coder" = "$reviewer" ]; then log "refused: self-review by $coder"; exit 0; fi
git push -q origin main && log "pushed $(git rev-parse --short main) reviewed by $reviewer" || log "push failed"
