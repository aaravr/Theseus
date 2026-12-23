#!/bin/sh
set -eu
mkdir -p runs
file=runs/status.json
if [ ! -f "$file" ] || [ "$(($(date +%s) - $(stat -c %Y "$file")))" -gt 1800 ]; then
    reason="stale or missing heartbeat"
elif grep -Eq '"status":[[:space:]]*"(blocked|done)"' "$file"; then
    reason=$(grep -Eo '"status":[[:space:]]*"(blocked|done)"' "$file" | head -1)
else
    exit 0
fi
message="$(date -Is) $reason"
echo "$message" >> runs/alerts.log
sh "$(dirname "$0")/notify.sh" "$message"
