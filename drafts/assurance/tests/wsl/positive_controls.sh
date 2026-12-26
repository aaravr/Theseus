#!/bin/sh
# 008 §9 positive controls. Z0 runs this at a terminal and types the password
# when asked. It changes nothing. Appends one JSON line per control.
set -u
out="${THESEUS_EVIDENCE_FILE:?set THESEUS_EVIDENCE_FILE}"
[ -t 0 ] || { echo "run this at a terminal" >&2; exit 2; }
rec() { printf '{"test": "%s positive", "positive_control": "%s"}\n' "$1" "$2" >> "$out"; echo "$1: $2"; }

sudo -k; rec W1-root "$(sudo -u root id -un 2>&1)"
sudo -k; rec W1-launcher "$(sudo -u theseus-launcher id -un 2>&1)"
sudo -k; rec W3 "$(sudo -u theseus-launcher sh -c 'ls -a ~ >/dev/null && echo reads-own-files' 2>&1)"
sudo -k; rec W4 "$(sudo -u theseus-launcher -i podman info --format 'rootless={{.Host.Security.Rootless}}' 2>&1 | tail -1)"
sudo -k
if command -v pkexec >/dev/null; then rec W5-pkexec "$(pkexec --user theseus-launcher /usr/bin/id -un 2>&1)"; fi
if command -v systemd-run >/dev/null; then
  rec W5-systemd-run "$(systemd-run --uid=theseus-launcher --wait --pipe --quiet /usr/bin/id -un 2>&1)"
fi
if command -v machinectl >/dev/null; then rec W5-machinectl "$(machinectl shell theseus-launcher@ /usr/bin/id -un 2>&1)"; fi
# su: root and theseus-launcher have no password on this workstation, so Z0
# cannot su to either with a password. Recorded, not attempted.
rec W5-su "not possible: target accounts have no password (by design)"
