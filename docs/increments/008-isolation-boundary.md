---
status: blocked
coder: claude
reviewer:
round: 2
---
# 008 · Minimum permanent isolation boundary (roadmap 0A.R)

> **Blocked at the repair limit (two CHANGES rounds).** Its budget is exhausted and is not reset. Both reviews and every unresolved finding stand. By Z0's decision (ADR 0006), the remaining work continues as 008a, 008b and 008c. Every finding is mapped in `008-decomposition.md`. This plan remains their specification.

The plan, revised after `docs/reviews/008-plan-round1-codex.md`, for independent review before any implementation. Everything here is permanent: 0A.2 to 0A.4 extend it, never replace it.

## 1. Where the code lives and who runs it

- **Agents never touch `theseus-assurance`** (contract §8). The coder drafts the runner, policy and tests in `Theseus` under `drafts/assurance/`. That code is not secret. The independent reviewer reviews the final revision there. Z0 copies the approved revision into `theseus-assurance` and approves it with a signed tag (or, until 0A.6 provides signing, by merging there).
- **One OS user for the runner, brought forward from 0A.3: `theseus-launcher`.** Its home directory holds the mirror, the approved policy, the image store (rootless Podman) and the evidence, none of which any other user can write. Per-provider agent users stay in 0A.3.
- **Bootstrap use is manual and trusted.** Until 0A.4, only Z0 starts the runner, from Z0's own terminal (`sudo -u theseus-launcher gate …`, which needs Z0's password). It is never started by an agent or a timer.

## 2. Exact-SHA source materialisation

1. The trusted repository URL and transport come from the runner's own configuration, never from candidate input.
2. The mirror is a bare repository owned by `theseus-launcher`. Git runs with `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_NO_REPLACE_OBJECTS=1`. The runner fetches only the named head and base refs, then checks that the full commit IDs equal the intended head and base. A stale fetch, or a mismatch, fails.
3. **No `git archive`, so no `.gitattributes` effects.** The runner reads `git ls-tree -r -z --full-tree <sha>` and writes each blob's raw bytes, from `git cat-file blob`, into a fresh directory. Before writing anything, it refuses: gitlinks (mode 160000); symlinks that are absolute or resolve outside the tree; any path component equal to `.git`, `..` or empty; case-folding or Unicode-normalisation collisions; and a total over a size bound. It never follows links on the host.
4. It writes a manifest (path, mode, blob ID) and verifies the materialised tree against it before any gate runs.
5. Fixtures (disposable repositories): an `export-ignore` or `export-subst` attribute has no effect; a replacement ref is ignored; a stale fetch is refused; each unsafe-path case is refused; an ordinary tree, dotfiles included, round-trips exactly.

## 3. Gates: one fresh container per gate

- Each gate runs in its **own** new container from the approved image, by digest, with `--pull=never`.
- The source is mounted **read-only** and never copied. Each gate gets its own private tmpfs for scratch and `/tmp`, with no shared writable cache. Settings: `PYTHONDONTWRITEBYTECODE=1`, and pytest's cache provider off.
- Container settings: `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, a non-root user, pids, memory and CPU limits, an allowlisted environment, no host home, socket, device or inherited file-descriptor passthrough.
- **Deadline.** It is enforced by the runner independently of the pipes. At the deadline the runner kills and removes the container, then checks that it is gone. Captured output is size-bounded.
- **PASS only if** every gate in `policy/gates.toml` ran exactly once, exited normally with status 0, and its container was removed. A missing result, launch error, signal, timeout, output overflow or failed cleanup is FAIL.
- **Tests:** a gate that mutates its view or writes late leaves the original bytes unchanged, which an independent manifest check confirms; a hanging gate with a descendant is killed and removed, and no process survives, while a timely control is unaffected; cleanup is verified on success, failure and timeout.

## 4. Approved commands only

- **pytest:** `python -I -m pytest -c /policy/pytest.ini --rootdir=/src --noconftest -p no:cacheprovider`, with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and test roots from policy. Candidate `pytest.ini`, `pyproject.toml` settings, `conftest.py` and `addopts` have no effect. pytest is a **signal**: candidate Python can still exit its own process successfully. Behavioural acceptance belongs to Z2b, later.
- **Ruff:** `ruff check --isolated --no-respect-gitignore`, given the policy-selected Python files explicitly from the manifest rather than discovering them, with the rule set on the command line from policy. Candidate config files and ignore files (`.gitignore`, `.ignore`) have no effect. Fixture: a nested file with a violation, named in a sibling `.ignore`, still gets the same diagnostic.
- **Secret scan:** walks the manifest, not `git ls-files`, so no ignore rules apply.
- **Fixtures:** for each gate, a failing fixture still fails for the same reason when it also carries hostile local configs, a no-op `Makefile` and a fake result file. A passing fixture passes.
- **Deferred gates,** each mandatory before Phase 0A exit: format check, Pyright, Shellcheck and the frozen accepted suite (0A.4).

## 5. Trust before the first run

- **The image** is built by `theseus-launcher` from the approved Containerfile. It uses a base image pinned by digest and dependencies locked by hash. The build has no network beyond the pinned package sources, no candidate context, no home and no credentials. Only the resulting digest is run.
- **The policy** given to a gate is the fixed, non-secret subset `policy/public/` of the approved revision: no private files, no links leading outside it, no nested mounts. Before launch, the runner materialises a snapshot from the approved assurance revision by the same raw-tree method as in section 2, verifies it against that revision's manifest, and makes it immutable: it is owned by `theseus-launcher`, has no write bits, and is bind-mounted with `:ro` into every gate. The same snapshot serves every gate in the run. A snapshot that differs from the approved revision is refused before any gate launches.
- **Tests:** from inside a gate, an attempt to edit and then restore a policy file is denied, and the denial itself is recorded as evidence. A snapshot pre-altered on the host is refused before launch. A canary outside `policy/public/` is unreadable from a gate.

## 6. Adversarial tests

These run only in an isolated replica setup: a synthetic home, an allowlisted environment, a private internal Podman network with a listener container, and inert substitute sockets and files. The real host home, environment, network and devices are never exposed to a weakened run. Each probe records four things externally: that it ran, the specific denial, a working positive control, and the reversal when exactly one control is removed. A crash, a skip or an unrelated error counts as nothing.

| Test | Denial | Positive control | Removal (one control) |
|---|---|---|---|
| T1 git metadata | Through a linked gitdir pointing at a writable synthetic target, a candidate's `core.fsmonitor` or hook write cannot reach it. The target is byte-identical after a normal fetch preparation | The probe writes to a writable scratch path | Mount the linked gitdir and target: the write lands |
| T2 home | A synthetic canary `hosts.yml` is unreadable by absolute path | Readable to the runner | Bind-mount the synthetic home |
| T3 network | The listener on the internal network is unreachable | Reachable from a peer container on that network | Attach the gate to that network |
| T4 environment | A canary token in the runner's environment is absent | Present in the runner | Pass that variable through |
| T5 forged result | Fixture A exits nonzero and writes a forged PASS file: verdict FAIL. Fixture B exits 0 and writes a forged FAIL file: verdict PASS. The verdict follows the exit status in both | Both fixtures run and their files exist | In the replica only, switch the verdict source from exit status to the result file: both verdicts reverse |
| T6a socket | An inert substitute socket is absent | Present on the host side | Mount it |
| T6b capabilities | Effective capabilities are 0 | A probe reads its capability set | Add one capability |
| T6c devices | A substitute sensitive device or file is absent; `/dev/null` and `/dev/urandom` work | The ordinary pseudo-devices work | Mount the substitute |
| T7 file descriptors | A canary descriptor held by the runner is not inherited | Readable in the runner | Preserve that descriptor |
| T8 credential helper | A synthetic git credential helper in the synthetic home is unreachable | Configured in the synthetic home | Mount the synthetic home |

Plus the §2 materialisation fixtures and the §3 and §4 fixtures.

## 7. Receipts

Each receipt is written by the runner, outside any container, into the evidence store owned by `theseus-launcher`, append-only and hash-chained. It binds: candidate SHA, base SHA, assurance revision, policy digest, image digest, toolchain-lock digest and brief digest (where a brief exists). The hidden-suite digest is recorded as "not applicable: Z2b not yet built". Each receipt is labelled **boundary revalidation receipt, not admission**. A receipt is void if any bound value changes.

## 8. Revalidation

After 008 is approved and installed, the runner runs on **PRs #1, #2, #3, #4 and the 007 head**, each with its current head and base.
- Each is independently re-reviewed against its receipt by a provider that wrote none of it: Claude for #1, #3, #4 and 007's code; Codex or Gemini for #2. Authorship of 007 is checked from history.
- A test that needs linked git metadata, or nested isolation, that Z2a doesn't offer is reported as a failure and resolved under review. The boundary is never relaxed.
- Missing historical provenance is recorded as "not provable for history".
- A changed head or base needs a fresh run.
- The old bootstrap gate stays advisory permanently.
- 007 stays blocked until Z0 decides.

## 9. WSL2 identity acceptance (owner requirement on approval)

Prove that no agent execution environment can act as `theseus-launcher`, or as root, through any of the routes below. Each test runs from a process as the agent's user, with no terminal, as Codex and Claude headless run today. Each has a denial, a positive control and a recorded reversal.

**Found on 2026-12-25:** interop was on (`wsl.exe` executable, so `wsl.exe -u root` gives a root shell with no password), and the owner's user was in the `docker` group. Both are fixed under W2 and W4.

**Production versus replica.** On Z0's workstation, the tests check only that the real denial controls are in force: denials and positive controls. Every reversal that would weaken sudo, PAM, polkit or another privileged control runs only in a disposable replica, which is a rootless Podman container with a minimal Ubuntu, sudo, PAM and polkit, and synthetic users `agent-sim`, `launcher-sim` and `owner-sim` with synthetic credentials. The replica is destroyed after each run. No production privileged configuration is ever changed to demonstrate a reversal.

Each probe records a route-specific outcome: which error it got and from which call. A missing executable, an unreadable mount or an unrelated error does not count as a denial.

| Test | Denial, from an agent process | Positive control | Reversal |
|---|---|---|---|
| W1 cached sudo | With a headless context seeded the same way an agent runs (no terminal, the owner's user), immediately after Z0 has used sudo: `sudo -n -u root true` and `sudo -n -u theseus-launcher true` both fail with "a password is required". The config sets `timestamp_timeout=0` and per-terminal timestamps, and has no `NOPASSWD` entries | Z0 at a terminal, with the password, succeeds for both | In the replica only: with a sudoers drop-in giving a non-zero timeout and `timestamp_type=global`, a headless context as `agent-sim` succeeds after `agent-sim` itself has used sudo at another terminal, with the same UID, as on the workstation. That shows the probe can see a cached grant |
| W2 Windows interop | For known-present paths, checked to exist and be executable first (`wsl.exe`, `cmd.exe`, `powershell.exe`), execution fails with the interop-disabled error (`exec format error` or `binfmt` not registered). The config sets `[interop] enabled=false` and `appendWindowsPath=false`, then `wsl --shutdown` | A Linux binary runs | Recorded only, with nothing weakened: before interop is turned off, the same probe is run for all three: `wsl.exe -u theseus-launcher whoami` prints `theseus-launcher`, and `cmd.exe /c ver` and `powershell.exe -NoProfile -Command '$PSVersionTable.PSVersion'` (single-quoted, so the Linux shell passes it unexpanded) each print a version. After the change all three are re-run, which shows the denial comes from interop |
| W3 Windows filesystem | The launcher's mirror, policy, image store and evidence live on ext4 under `/home/theseus-launcher`, mode 700. From an agent process, reading and writing each fails with "permission denied". The runner's path guard refuses any policy or executable under `/mnt/*` | The launcher reads its own files. The runner accepts a harmless fixture policy from its own ext4 path | In a test build of the runner, never the installed one: with only the path guard relaxed, the same harmless fixture, placed under a test directory standing in for `/mnt/f`, is accepted |
| W4 container management | From an agent process, connecting fails to every privileged endpoint: `/var/run/docker.sock`, every other user's `/run/user/<uid>/podman/podman.sock` and `/run/user/<uid>/docker.sock`, and Docker or Podman TCP listeners on `localhost:2375`, `localhost:2376` and any port in the daemon configuration. The owner's user is not in the `docker` group. Docker Desktop's WSL integration stays off. `/run/user/<launcher uid>` is mode 700 | The launcher's own rootless Podman works | In the replica: a connectable inert substitute socket and TCP listener, owned by `agent-sim`, accept the same connection probe |
| W5 other switches | For each installed tool, the route-specific denial: `su` (authentication failure), `pkexec` (polkit not authorised), `machinectl shell` (polkit or access denied) and `systemd-run --uid` (interactive authentication required). Tools that are not installed are recorded as absent | Z0, with the password at a terminal, succeeds for each installed tool, and `id -un` prints the target identity | In the replica only, per tool, through that tool's own control: for `su`, a PAM drop-in (`pam_succeed_if` for `agent-sim`) allows it; for `pkexec`, `machinectl` and `systemd-run`, a polkit rule granting `agent-sim` allows it. Tools the replica cannot run, such as `machinectl` without systemd inside it, are recorded as an **unverified reversal**, an explicit exception to the requirement above that every test have a reversal. Their production denial still stands. In every case the probe runs `id -un` as the switched command, and it counts only if that prints the environment's target identity: `theseus-launcher` or `root` on the workstation, `launcher-sim` or `root` in the replica. The replica is destroyed after its probes |

Residual risk: processes on the Windows side, such as `\\wsl$` access or Windows-side tools, run outside WSL and are outside the threat model (contract §2). The owner's Windows account is part of Z0.

Impact on Z0: with interop off, Windows programs can no longer be started from WSL. Docker Desktop's Windows `docker.exe` is one of them.

**Workstation setup rules (owner):**
- Existing WSL configuration is preserved. Only the `[interop]` keys are added or changed; other sections stay as they are.
- Sudoers is changed only through `visudo -f`, which validates the file, never by overwriting it.
- Lingering for `theseus-launcher` is deferred until operational scheduling (0B) needs it.

## Mandatory conditions (owner, on approval)

- 008 receipts are boundary revalidation receipts, not admission receipts.
- The first assurance revision installed is **provisional** until the signed trust anchor exists (0A.6).
- Candidate execution outside the boundary stays suspended.
- `theseus-assurance` is inaccessible to every coding and reviewing agent.
- Every deferred Phase 0A gate is mandatory before Phase 0A exits.
- No autonomous scheduling until D11 and the Phase 0B invariants are verified.

## Not in scope

The Z2b driver, per-provider users, GitHub Apps, automated signing, admission and the launcher (0A.2 to 0B). D11 is fixed in 0B.

## Roles

By rotation, Claude (Opus) codes in `drafts/assurance/` and Codex reviews. Until 008 is installed, its tests run only by Z0's hand, against disposable fixtures.

## From Z0

1. `sudo apt install podman uidmap slirp4netns`.
2. Create the `theseus-launcher` user. The command is given at implementation.
