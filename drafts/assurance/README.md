# Boundary runner draft (increment 008, roadmap 0A.R)

Drafted by Claude for independent review by Codex. **Unapproved and never run.** Only static checks have been done: Ruff and the repository secret scan. Its tests run only by Z0's hand, from a protected copy, against disposable fixtures. The root `make check` does not collect them (`pyproject.toml` `testpaths`). After approval, Z0 copies this directory into `theseus-assurance` and approves it there.

Static review approval, executable verification and formal 0A.R acceptance are three separate decisions.

## Holds that stay in force

- **F1:** `openclaw-gateway` runs as root and listens on `localhost:18789` (`docs/reviews/008-prerequisites-claude.md`). Z0 has left it running. Root tool execution through it is not established either way. **No receipt is relied on until F1 is resolved.**
- **The first install is provisional** until 0A.6 provides signed approval tags.
- **No revalidation is relied on yet.** PRs #1 to #4 and 007 stay unmerged until each is revalidated through this runner, against its current head and base, with independent review. Missing historical evidence is "not provable for history". 007 stays blocked.
- **Still suspended:** all candidate gate execution outside this boundary. The private repository stays excluded.
- **Not built:** deferred gates (Pyright, Shellcheck, frozen tests, pip-audit, the hidden suite) and any scheduling. Every run is started by Z0 by hand.

## Layout

| Path | What |
|---|---|
| `runner/gate.py`, `runner/assurance/` | The runner: stdlib only, on the host `/usr/bin/python3` (3.10 on Ubuntu 22.04) |
| `policy/public/` | What every gate sees, read-only: `gates.json`, `pytest.ini`, `secret_scan.py` |
| `image/` | The gate image: `Containerfile`, `build.sh`, `requirements.in`. Z0 produces `requirements.lock` |
| `tests/unit/` | No Podman: §2, §4 argv, §5 snapshot, §7 receipts, the install manifest, the W3 guard, the evidence summary |
| `tests/integration/` | Podman and the approved image: §3, §4 fixtures (INV-01), §5, §7 revalidation |
| `tests/adversarial/` | Podman: §6, T1 to T8 |
| `tests/wsl/` | §9: `positive_controls.py` (Z0 at a terminal), `test_workstation.py` (agent context), `test_replica.py` (reversals), `connect_probe.py` (the shared W4 probe) |
| `tests/evidence.py` | Summarises one run's evidence as COMPLETE or INCOMPLETE |

## How the brief maps to the code

| Brief | Code |
|---|---|
| §1, §5, INV-13: installed runner and image bound to the approved revision | `install.py`; `gate.py` bootstrap; `cli.py` |
| §2.1–2.2: URL from config, exact SHAs, no system, global or replace config | `config.py`, `gitenv.py`, `mirror.py` |
| §2.3–2.4: raw tree, bounded and streamed, refused before writing, no link following, manifest | `materialise.py` |
| §3: one container per gate, inspected settings, deadline, complete output, guaranteed disposal, PASS rule | `container.py`, `verdict.py`, `pipeline.py` |
| §4: approved commands | `gates.py`, `policy/public/` |
| §5: image built offline from a verified wheelhouse; policy snapshot from the manifest's tree | `image/`, `policy.py` |
| §7: receipts, brief binding, revalidation | `receipts.py`, `pipeline.py` (`check_receipt`) |
| §9 W3: path guard | `pathguard.py`, `config.py` |

## Deviations, after round 1

| # | Deviation | Round-1 ruling | Now |
|---|---|---|---|
| 1 | `gates.json`, not TOML (Python 3.10 has no `tomllib`) | Acceptable | Unchanged |
| 2 | Ruff also gets `--ignore-noqa` | Acceptable | Unchanged. The F401 fixture is kept |
| 3 | The image is run by its local image ID | Acceptable with conditions | The install manifest binds the ID to the revision, Containerfile, lock and base. Image labels and `podman container inspect` are checked before launch and after every gate |
| 4 | T6b reversal accepted a bounding-only change | Not acceptable | Withdrawn. The reversal now needs the CHOWN bit in `CapEff` and a successful `chown`. If Podman 3.4 does not grant it, T6b fails and is resolved under review |
| 5 | W1 free-standing timestamp | Acceptable with conditions | Withdrawn. `positive_controls.py w1` seeds each target and runs both headless checks at once, with timings. It also checks `sudo -l` |
| 6 | No `su` positive | Not acceptable | **Unmet on the workstation**, recorded as `unmet`. The run stays INCOMPLETE. Production credentials are unchanged. The replica shows the positive with synthetic passwords, recorded as replica evidence only |
| 7 | Replica services started by hand | Acceptable with conditions | pkexec needs the strict "Not authorized" under a baseline deny rule, and the exact identity on reversal, for both targets. `machinectl` and `systemd-run` reversals are recorded as `unverified` with `ran: false` |
| 8 | Unrestricted wheel retrieval | Not acceptable | Withdrawn. The image builds offline from a wheelhouse Z0 prepares on a trusted machine. Every wheel is hash-checked against the lock |

## Predicted results on this workstation

From `docs/reviews/008-prerequisites-claude.md`. These are predictions, not verified. Run as written, these checks will **fail** until Z0 decides:

- **W2:** the denial is a Windows-side timeout, with `WSLInterop` still registered. It should be `ENOEXEC`. The before-results for all three commands are missing.
- **W5 `pkexec`:** the production denial is "No authentication agent found", not "Not authorized".
- **W5 `su`:** the production positive control is unmet.

## A. Preparing the wheelhouse (Z0, on a trusted machine with network)

1. In a clean directory holding only the reviewed `requirements.in`, with a pinned `uv`:
   ```sh
   uv pip compile requirements.in --generate-hashes --no-header --only-binary :all: \
       --python-version 3.12 --python-platform x86_64-manylinux_2_28 -o requirements.lock
   ```
   Every transitive dependency is pinned with `==` and carries `--hash=sha256:`. Review the lock, then commit it to `theseus-assurance` as `image/requirements.lock`.
2. Download exactly those wheels:
   ```sh
   python3 -m pip download --require-hashes --no-deps --only-binary=:all: \
       --implementation cp --python-version 3.12 --abi cp312 \
       --platform manylinux_2_28_x86_64 --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 \
       --platform any -r requirements.lock -d wheelhouse
   ```
3. Verify the downloads. Each wheel's hash must be in the lock, and the counts must match:
   ```sh
   for f in wheelhouse/*.whl; do s=$(sha256sum "$f" | cut -d' ' -f1); grep -q "sha256:$s" requirements.lock || echo "NOT IN LOCK: $f"; done
   grep -c '==' requirements.lock; ls wheelhouse/*.whl | wc -l
   (cd wheelhouse && sha256sum *.whl) > wheelhouse.sha256
   ```
4. Transfer `wheelhouse/` and `wheelhouse.sha256` to the workstation, then:
   ```sh
   sudo install -d -o theseus-launcher -g theseus-launcher -m 700 /home/theseus-launcher/wheelhouse
   sudo install -o theseus-launcher -m 600 wheelhouse/*.whl /home/theseus-launcher/wheelhouse/
   (cd /home/theseus-launcher/wheelhouse && sudo -u theseus-launcher sha256sum -c -) < wheelhouse.sha256
   ```
   `build.sh` checks every wheel against the lock again.

## B. Installing (Z0, at a terminal)

`<rev>` is the `theseus-assurance` commit that holds the approved copy of this directory. `<reviewed>` is the reviewed Theseus commit.

1. **cgroup delegation**, for `--cpus` and `--memory`: create a drop-in for `user@.service` with `Delegate=cpu cpuset io memory pids`, then run `wsl --shutdown`. Check with `cat /sys/fs/cgroup/user.slice/user-$(id -u theseus-launcher).slice/cgroup.controllers`.
2. **Assurance mirror**, as `theseus-launcher`: `git clone --bare <assurance url> ~/theseus-assurance.git`.
3. **The copy matches the review.** Each of these must print the same ID on both sides:
   ```sh
   A=/home/theseus-launcher/theseus-assurance.git
   for p in runner policy/public image/Containerfile image/build.sh; do
     sudo -u theseus-launcher git --git-dir=$A rev-parse "<rev>:$p"; git rev-parse "<reviewed>:drafts/assurance/$p"
   done
   ```
4. **Runner**, root-owned:
   ```sh
   sudo install -d -m 755 /opt/theseus/runner-<rev>
   sudo -u theseus-launcher git --git-dir=$A archive <rev> runner | sudo tar -x -C /opt/theseus/runner-<rev> --strip-components=1 --no-same-owner
   sudo -u theseus-launcher git --git-dir=$A cat-file blob <rev>:image/build.sh | sudo install -m 755 /dev/stdin /opt/theseus/build-<rev>.sh
   sudo chmod -R go-w /opt/theseus; ls -l /opt/theseus/runner-<rev>/gate.py   # -rwxr-xr-x root
   ```
   The runner checks its own bytes against `<rev>:runner` before every run.
5. **Base and image**, as `theseus-launcher`. The base is `python:3.12`: the full image, not `-slim`, because T8 needs `git`. Pin it by a digest from a trusted source.
   ```sh
   sudo -u theseus-launcher -i podman pull docker.io/library/python@sha256:<digest>
   sudo -u theseus-launcher -i /opt/theseus/build-<rev>.sh $A <rev> docker.io/library/python@sha256:<digest> ~/wheelhouse
   ```
   It prints the image ID. Write it down.
6. **Configuration**, `/etc/theseus/runner.json`, root-owned, mode 0444:
   ```json
   {"repo_url": "https://github.com/aaravr/Theseus.git", "state_dir": "/home/theseus-launcher/state",
    "assurance_git_dir": "/home/theseus-launcher/theseus-assurance.git",
    "max_tree_bytes": 268435456, "max_tree_entries": 50000}
   ```
7. **Install manifest.** First compute the values:
   ```sh
   sudo -u theseus-launcher /opt/theseus/runner-<rev>/gate.py describe-install --revision <rev> \
       --image-id <id from step 5> --base docker.io/library/python@sha256:<digest>
   ```
   Then compare each value yourself. `assurance_revision` must be `<rev>`. `runner_tree`, `policy_tree` and `containerfile_blob` must equal step 3. `lock_blob` must be the reviewed lock. `image_id` must be step 5's output. This output is not proof by itself. Only if all match, save it as `/etc/theseus/install.json` (root, 0444).
8. **Receipts file:**
   ```sh
   sudo -u theseus-launcher install -d -m 700 ~theseus-launcher/state ~theseus-launcher/state/evidence
   sudo -u theseus-launcher install -m 600 /dev/null ~theseus-launcher/state/evidence/receipts.jsonl
   sudo chattr +a ~theseus-launcher/state/evidence/receipts.jsonl; lsattr ~theseus-launcher/state/evidence/receipts.jsonl
   ```
   The runner refuses to run without the `a` attribute.

## C. Running

```sh
sudo -u theseus-launcher /opt/theseus/runner-<rev>/gate.py run --head-ref refs/pull/3/head --head <sha> \
    --base-ref refs/heads/develop --base <sha> --brief docs/increments/003-x.md     # or --no-brief
sudo -u theseus-launcher /opt/theseus/runner-<rev>/gate.py check-receipt --seq <n>   # CURRENT, VOID or NOT USABLE
sudo -u theseus-launcher /opt/theseus/runner-<rev>/gate.py verify-chain
```

## D. Running the tests (Z0 only, from a protected copy)

1. **Protected copy of the reviewed revision.** A `--no-local` clone verifies every object hash:
   ```sh
   git clone --bare --no-local /mnt/f/workspace/projects/theseus /tmp/z0-verify.git
   sudo install -d -m 755 /opt/theseus/tests-<reviewed>
   git --git-dir=/tmp/z0-verify.git archive <reviewed> drafts/assurance | sudo tar -x -C /opt/theseus/tests-<reviewed> --no-same-owner
   sudo chmod -R go-w /opt/theseus/tests-<reviewed>; cd /opt/theseus/tests-<reviewed>/drafts/assurance
   ```
   The host needs `python3-pytest`, from apt.
2. **Evidence.** Pick a run ID, for example `R=$(date +%Y%m%d%H%M%S)`. Each step writes its own file, in a 0700 directory owned by the user running it. **Straight after each step**, Z0 copies that file to `/var/lib/theseus/evidence/$R/` (root, 0444). Only those copies are authoritative.
3. **Unit tests** (no Podman):
   ```sh
   python3 -I -B -m pytest -p no:cacheprovider tests/unit
   ```
4. **Integration and adversarial tests**, as `theseus-launcher`, with the approved image:
   ```sh
   sudo -u theseus-launcher -i sh -c "cd $PWD && THESEUS_TEST_IMAGE_ID=<id> THESEUS_EVIDENCE_RUN=$R \
     THESEUS_EVIDENCE_FILE=\$HOME/ev-$R/gates.jsonl python3 -I -B -m pytest -p no:cacheprovider tests/integration tests/adversarial"
   ```
5. **WSL, in this order:**
   - At a terminal, as Z0: `THESEUS_EVIDENCE_RUN=$R THESEUS_EVIDENCE_FILE=~/ev-$R/positive.jsonl ./tests/wsl/positive_controls.py w1`, then the same with `w3`, `w4` and `w5`. Copy `positive.jsonl` to the root location.
   - Agent context, as the owner, with no terminal:
     ```sh
     THESEUS_OWNER=$USER THESEUS_EVIDENCE_RUN=$R THESEUS_EVIDENCE_FILE=~/ev-$R/agent.jsonl \
     THESEUS_EVIDENCE_PRIOR=/var/lib/theseus/evidence/$R/positive.jsonl THESEUS_W2_BEFORE=<before file, if any> \
       setsid -w python3 -I -B -m pytest -p no:cacheprovider tests/wsl/test_workstation.py </dev/null
     ```
   - Replica: `podman build --build-arg BASE=docker.io/library/ubuntu:22.04@sha256:<digest> --iidfile replica.iid tests/wsl/replica`. Then:
     ```sh
     THESEUS_REPLICA_IMAGE=$(cut -d: -f2 replica.iid) THESEUS_EVIDENCE_RUN=$R THESEUS_EVIDENCE_FILE=~/ev-$R/replica.jsonl \
       python3 -I -B -m pytest -p no:cacheprovider tests/wsl/test_replica.py
     ```
6. **Summary:** `python3 -I tests/evidence.py $R /var/lib/theseus/evidence/$R/*.jsonl` prints COMPLETE or INCOMPLETE and lists every gap.

A missing image, Podman, evidence path or prior evidence **fails** a test. Nothing skips.

**Residual risk:** the agent-context W tests run as the owner's user, so their output is agent-writable until Z0 copies it. The replica's evidence is never production evidence.
