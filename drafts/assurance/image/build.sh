#!/bin/sh
# Builds the gate image offline, as theseus-launcher (README, "Install", step 4).
#
#   build.sh <assurance-git-dir> <revision> <base>@sha256:<digest> <wheelhouse-dir>
#
# The Containerfile and lock are read from the approved revision's Git objects,
# never from working files. The wheelhouse must hold only regular *.whl files,
# each matching a hash in that lock. The base must already be present locally.
set -eu
[ "$#" -eq 4 ] || { echo "usage: build.sh <assurance-git-dir> <revision> <base@sha256:...> <wheelhouse>" >&2; exit 2; }
git_dir=$1 rev=$2 base=$3 wheels=$4
[ "$(id -un)" = theseus-launcher ] || { echo "run as theseus-launcher" >&2; exit 2; }
printf '%s\n' "$rev" | grep -Eqx '[0-9a-f]{40}' || { echo "revision must be a full commit ID" >&2; exit 2; }
printf '%s\n' "$base" | grep -Eqx '[a-z0-9][a-z0-9./_-]*@sha256:[0-9a-f]{64}' \
  || { echo "base must be pinned by @sha256 digest" >&2; exit 2; }

clean() { env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C XDG_RUNTIME_DIR="/run/user/$(id -u)" "$@"; }
g() { clean git --git-dir="$git_dir" -c core.hooksPath=/dev/null "$@"; }

ctx=$(mktemp -d)
trap 'rm -rf "$ctx"' EXIT
mkdir "$ctx/wheels"
[ "$(g cat-file -t "$rev:image/Containerfile")" = blob ] && [ "$(g cat-file -t "$rev:image/requirements.lock")" = blob ] \
  || { echo "Containerfile or lock missing from $rev" >&2; exit 1; }
g cat-file blob "$rev:image/Containerfile" > "$ctx/Containerfile"
g cat-file blob "$rev:image/requirements.lock" > "$ctx/requirements.lock"
cf_blob=$(g rev-parse "$rev:image/Containerfile")
lock_blob=$(g rev-parse "$rev:image/requirements.lock")

# Every wheelhouse entry: a regular file named *.whl whose sha256 is in the lock.
grep -Eo 'sha256:[0-9a-f]{64}' "$ctx/requirements.lock" | cut -d: -f2 | sort -u > "$ctx/allowed"
found=0
for entry in "$wheels"/* "$wheels"/.[!.]*; do
  [ -e "$entry" ] || [ -L "$entry" ] || continue
  name=$(basename "$entry")
  if [ -L "$entry" ] || [ ! -f "$entry" ]; then echo "refused: $name is not a regular file" >&2; exit 1; fi
  case "$name" in *.whl) ;; *) echo "refused: $name is not a wheel" >&2; exit 1 ;; esac
  sum=$(sha256sum "$entry" | cut -d' ' -f1)
  grep -qx "$sum" "$ctx/allowed" || { echo "refused: $name is not in the lock" >&2; exit 1; }
  cp "$entry" "$ctx/wheels/$name"
  found=$((found + 1))
done
[ "$found" -gt 0 ] || { echo "refused: empty wheelhouse" >&2; exit 1; }

clean podman image exists "$base" || { echo "base $base is not present; pull it first" >&2; exit 1; }
clean podman build --pull-never --network=none --no-cache \
  --build-arg "BASE=$base" \
  --label "theseus.revision=$rev" --label "theseus.containerfile=$cf_blob" \
  --label "theseus.lock=$lock_blob" --label "theseus.base=$base" --http-proxy=false \
  --iidfile "$ctx/iid" -f "$ctx/Containerfile" "$ctx" >&2
sed 's/^sha256://' "$ctx/iid"
