#!/bin/sh
# Usage, as theseus-launcher:  build.sh <base-image>@sha256:<digest>
# 1. pulls the base by digest; 2. downloads hash-locked wheels with only the
# package index reachable; 3. builds with --network=none from a context that
# holds only the lock and the wheels; 4. prints the image ID for runner.json.
set -eu
base="$1"
case "$base" in
  *@sha256:????????????????????????????????????????????????????????????????) ;;
  *) echo "base must be pinned by @sha256 digest" >&2; exit 2 ;;
esac
[ "$(id -un)" = theseus-launcher ] || { echo "run as theseus-launcher" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
[ -f "$here/requirements.lock" ] || { echo "requirements.lock missing" >&2; exit 2; }
ctx=$(mktemp -d)
trap 'rm -rf "$ctx"' EXIT
mkdir "$ctx/wheels"
cp "$here/Containerfile" "$here/requirements.lock" "$ctx/"
podman pull "$base"
podman run --rm --pull=never --cap-drop=ALL --security-opt=no-new-privileges \
  --env HOME=/tmp --env PIP_NO_INPUT=1 \
  --mount "type=bind,source=$ctx/requirements.lock,destination=/lock,ro=true" \
  --mount "type=bind,source=$ctx/wheels,destination=/wheels" \
  "$base" python -m pip download --no-cache-dir --require-hashes --no-deps \
  --only-binary=:all: -r /lock -d /wheels
podman build --pull=never --network=none --no-cache --build-arg "BASE=$base" \
  --iidfile "$ctx/iid" -f "$ctx/Containerfile" "$ctx"
sed 's/^sha256://' "$ctx/iid"
