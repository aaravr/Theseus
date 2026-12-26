# Boundary runner draft (increment 008, roadmap 0A.R)

Drafted by Claude (Opus) for review by Codex. **Unapproved and never run.** Its tests run only by Z0's hand, against disposable fixtures. The root `make check` does not collect them (`pyproject.toml` `testpaths`). After approval, Z0 copies this directory into `theseus-assurance` and approves it there.

## Layout

| Path | What |
|---|---|
| `runner/gate.py`, `runner/assurance/` | The runner: stdlib only, host `/usr/bin/python3` (3.10 on Ubuntu 22.04) |
| `policy/public/` | What every gate sees, read-only: `gates.json`, `pytest.ini`, `secret_scan.py` |
| `image/` | The gate image: `Containerfile`, `build.sh`, `requirements.in` (Z0 produces `requirements.lock`) |
| `tests/unit/` | No Podman needed: §2, §4 argv, §5 snapshot, §7 receipts, W3 path guard |
| `tests/integration/` | Podman and the approved image: §3, §4 fixtures, §5 |
| `tests/adversarial/` | Podman: §6 T1 to T8, each recording its four facts |
| `tests/wsl/` | §9: `test_workstation.py` (agent context, denials), `positive_controls.sh` (Z0 at a terminal), `test_replica.py` (reversals) |

## How the brief maps to the code

| Brief | Code |
|---|---|
| §2.1-2.2 URL from config, exact SHAs, no system, global or replace config | `config.py`, `gitenv.py`, `mirror.py` |
| §2.3-2.4 raw tree, refusals before writing, no link following, manifest | `materialise.py` |
| §3 one container per gate, settings, deadline, cleanup, PASS rule | `container.py`, `verdict.py`, `pipeline.py` |
| §4 approved commands | `gates.py`, `policy/public/` |
| §5 image and policy trust | `image/`, `policy.py` |
| §7 receipts | `receipts.py` |
| §9 W3 path guard | `pathguard.py` |

## Deviations for the reviewer

1. **`gates.json`, not `gates.toml`.** The host Python is 3.10, which has no `tomllib`. A vendored TOML parser would add more unreviewed code on the trusted side.
2. **Ruff also gets `--ignore-noqa`.** Without it, a candidate's inline `# noqa` would suppress a diagnostic. That's candidate configuration in all but name.
3. **The image is run by image ID**, its content-addressed config digest, because a locally built image has no registry digest.
4. **T6b reversal.** With `--user` non-root, an added capability may reach only the bounding set on Podman 3.4. The reversal accepts a change in `CapEff` **or** `CapBnd`. The denial requires both to be 0.
5. **W1 timing.** An agent cannot see Z0 use sudo, so Z0 sets `THESEUS_W1_SUDO_AT` within 120 seconds of running `sudo true` at a terminal. Agents also cannot read the drop-in; `positive_controls.sh` does not either, so Z0 checks its text by eye.
6. **W5 `su` positive control** is not possible on the workstation: `root` and `theseus-launcher` have no password. Recorded as such.
7. **W5 `pkexec` and `systemd-run` in the replica.** `pkexec` needs `dbus-daemon` and `polkitd` started by hand in the replica; if `polkitd` does not come up, the test fails, it is not marked unverified. `machinectl` and `systemd-run` are **unverified reversals** (no systemd in the replica), the exception the brief allows.
8. **The wheel download step** in `build.sh` has the default rootless network: it is not limited to the package index by a firewall, only by what it runs (`pip download --require-hashes`, no home, no credentials, no candidate context).

## Known results on this workstation (2026-12-26)

From `docs/reviews/008-prerequisites-claude.md`. As written, these tests will **fail** two checks until Z0 decides:
- **W2:** the interop denial is a Windows-side timeout (`UtilAcceptVsock ... 110`) with `WSLInterop` still registered, not `exec format error`.
- **W5 `pkexec`:** "No authentication agent found", not "Not authorized".

The F1 finding also stands: `openclaw-gateway` runs as root on `localhost:18789`. Z0 has chosen to leave it as it is for now.

## Setup, for Z0 (as `theseus-launcher` unless stated)

1. **cgroup delegation** for `--cpus` (as Z0): add `Delegate=cpu cpuset io memory pids` to a drop-in for `user@.service`, then reboot WSL.
2. **Lock:** `uv pip compile --generate-hashes image/requirements.in -o image/requirements.lock` (any machine). Review it, then commit it to `theseus-assurance`.
3. **Image:** `image/build.sh docker.io/library/python@sha256:<digest>`. It prints the image ID.
4. **Repositories:** a bare clone of `theseus-assurance` at the approved revision, and `~/state` with mode 700.
5. **Runner:** materialise the approved revision's `runner/` into `~/runner` (mode 755, owned by `theseus-launcher`).
6. **Config** `~/etc/runner.json`, mode 600:
   ```json
   {"repo_url": "https://github.com/aaravr/Theseus.git", "state_dir": "/home/theseus-launcher/state",
    "assurance_git_dir": "/home/theseus-launcher/theseus-assurance.git",
    "assurance_revision": "<sha>", "image_id": "<64 hex>",
    "max_tree_bytes": 268435456, "max_tree_entries": 50000}
   ```
7. **Run**, from Z0's terminal:
   ```sh
   sudo -u theseus-launcher /home/theseus-launcher/runner/gate.py run \
     --head-ref refs/pull/3/head --head <sha> --base-ref refs/heads/develop --base <sha>
   sudo -u theseus-launcher /home/theseus-launcher/runner/gate.py verify-chain
   ```
   Optionally, as root: `chattr +a ~theseus-launcher/state/evidence/receipts.jsonl`.

## Running the tests (Z0 only)

```sh
cd drafts/assurance
python -m pytest tests/unit
THESEUS_TEST_IMAGE_ID=<id> THESEUS_EVIDENCE_FILE=$PWD/evidence.jsonl python -m pytest tests/integration tests/adversarial
THESEUS_W1_SUDO_AT=$(sudo true && date +%s) THESEUS_EVIDENCE_FILE=$PWD/evidence.jsonl \
  setsid python -m pytest tests/wsl/test_workstation.py </dev/null
THESEUS_EVIDENCE_FILE=$PWD/evidence.jsonl tests/wsl/positive_controls.sh
THESEUS_REPLICA_IMAGE=<id> THESEUS_EVIDENCE_FILE=$PWD/evidence.jsonl python -m pytest tests/wsl/test_replica.py
```

A missing image, Podman or evidence path **fails** a test. Nothing skips.
