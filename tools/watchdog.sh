#!/bin/sh
set -eu
mkdir -p runs
file=runs/status.json
if [ ! -f "$file" ] || [ "$(($(date +%s) - $(stat -c %Y "$file")))" -gt 1800 ]; then
    reason="stale or missing heartbeat"
elif grep -Eq '"status":[[:space:]]*"(blocked|done)"' "$file"; then
    reason=$(grep -Eo '"status":[[:space:]]*"(blocked|done)"' "$file" | head -1)
elif grep -Eq '"result":[[:space:]]*"(check failed|crash|timeout|no eligible provider)"' "$file"; then
    reason=$(grep -Eo '"result":[[:space:]]*"[^"]*"' "$file" | head -1)
else
    rm -f runs/watchdog.last
    exit 0
fi
if [ -f runs/watchdog.last ] && [ "$(cat runs/watchdog.last)" = "$reason" ]; then
    exit 0
fi
message="$(date -Is) $reason"
echo "$message" >> runs/alerts.log
sh "$(dirname "$0")/notify.sh" "$message"
printf '%s\n' "$reason" > runs/watchdog.last
