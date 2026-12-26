# 008 decomposition: components, cycles, findings map

Authority: ADR 0006 (Z0, 2026-12-26). The parent, `008-isolation-boundary.md`, stays `blocked` with its budget exhausted. Its plan (§1–§9) is still the specification. Nothing here relaxes it.

## Components

| | Component | Scope | Brief |
|---|---|---|---|
| A | Runner core correctness | Complete Git output verification, deadline semantics, lifecycle and cleanup, build identity, revision binding, receipt validity | `008a-runner-core.md` |
| B | Verification test integrity | Adversarial fixtures, non-vacuous controls and reversals, descriptor and credential-helper checks, existing regression failures | `008b-test-integrity.md` |
| C | WSL2 operational acceptance | W1–W5 evidence binding, precise denial classification, installation procedures, the owner-operated runbook | `008c-wsl-acceptance.md` |

**Order.** A, then B, then C. Each branches from the previous component's reviewed head. B's fixtures exercise A's interfaces, and C's runbook installs A's runner.

**0A.R completion** needs all three reviewed GO and executably verified, then one combined run: integration, adversarial and W1–W5, from a single reviewed revision, giving a COMPLETE evidence summary. Then Z0's formal acceptance.

## How each cycle works

1. **One cycle covers at most three findings from the map.** Claude writes the failing tests first and commits them (`Coded-By: claude`).
2. **Red.** Z0 runs those tests in the sealed environment (below) on the unchanged code and records that they fail for the stated reason. A test that already passes doesn't count as evidence for its finding.
3. **Fix.** Claude makes the smallest change that resolves the findings, with no unrelated edits.
4. **Review.** Codex reviews the cycle read-only, against the findings it targets plus any regression. It records RESOLVED, PARTLY or NOT for each.
5. **Green.** Z0 runs the reviewed revision in the same sealed baseline and records green, then sets the map row's outcome.

Each component has its own repair limit, approved by Z0 (ADR 0007): two CHANGES rounds across all its cycles, then `blocked` and escalation to Z0. Mini-cycles get no extra budget. The parent's spent budget is never reused or reset.

## Execution environments (ADR 0007)

| Use | Environment |
|---|---|
| Security-sensitive verification: Podman fixtures, adversarial T1–T8, control-removal experiments | A disposable Linux VM (Hyper-V, or an equivalent isolated hypervisor), restored from a sealed checkpoint |
| Ordinary reviewed unit tests | The VM, or a fresh WSL2 distribution restored from a sealed export. Residual risk recorded: a WSL2 distribution shares the utility VM's kernel with production |
| W1–W5 production denials and positive controls | The actual workstation, under the owner-operated runbook (008c) |
| W1–W5 reversals (weakened controls) | Disposable replicas only, never production |

**Feasibility check, by Z0 in an elevated Windows PowerShell:** `Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All`. Hyper-V needs Windows Pro, Enterprise or Education. If it is unavailable, an equivalent hypervisor that coexists with WSL2 (for example VirtualBox 7 or VMware Workstation 17, on the Windows Hypervisor Platform) is used, and the choice is recorded.

**Golden baseline, built once and sealed.**
1. **Base:** Ubuntu 22.04 server image, verified by its published SHA-256. Packages pinned: `git`, `podman`, `python3`, `python3-pytest`, `uidmap`, `slirp4netns`. One user, `tester`, with no sudo, no credentials and no SSH keys.
2. **Gate test image:** built inside the VM from the reviewed lock and verified wheelhouse (ADR 0004), plus the pinned Python base pulled once by digest.
3. **Baseline manifest**, recorded with its SHA-256 before sealing:
   - the image hash
   - `dpkg-query -W` output
   - `python3 --version`
   - `podman version`
   - `git --version`
   - the test image ID
   - the wheelhouse hashes
4. **Seal:** remove the network adapter, or attach the VM only to a Hyper-V Private switch, then take the checkpoint `golden`. For WSL2: `wsl --export` to a sealed tar, with its SHA-256 recorded.

**Each run.**
1. Restore `golden`.
2. Attach one read-only input disk holding the reviewed `git bundle`.
3. Clone it inside with `--no-local` and check the commit ID.
4. Run as `tester`.
5. Write results to a separate output disk. Detach it and record it Windows-side.
6. Discard the VM state.

**Red/green rules (checked by Z0 and by the reviewer).**
- **Same tests.** `git rev-parse <red>:drafts/assurance/tests` equals the same at `<green>`. Only files outside `tests/` may differ, and only as the reviewed correction.
- **Same baseline.** Both runs name the same baseline manifest hash.
- **Red must fail for the property.** Run with `--junitxml`. Each target test's outcome must be `failure`, not `error` or `skipped`, and its message must contain the assertion stated in the cycle. A collection or fixture error makes the red run invalid. It is fixed, re-reviewed and re-run, and it never counts as red.
- **Green must pass** the same targets, with no new failures elsewhere in the suite.

## Findings map

R1 = `008-round1-codex.md`, R2 = `008-round2-codex.md`. B = blocking, SF = should-fix, N = nit. Executable verification is the planned test or step. Z0 runs it in the disposable environment (D), or on the workstation (W) for C. The outcome column is filled from the component's independent review and Z0's green run. Every outcome is open until then.

| Finding | Summary | Comp. | Executable verification (planned) | Review outcome |
|---|---|---|---|---|
| R1-B1 / R2-B1 | Git output: EOF, reader errors, partial listing accepted | A | Unit: read failure between NUL records with git exit 0 is refused before materialise (D) | open |
| R1-B1 / R2-B2 | Deadline: clock read before poll; late zero timely | A | Unit: poll spanning the deadline counts as timeout (D) | open |
| R1-B2 / R2-B2 | Disposal: rm failure, swallowed wait timeout, kill/wait exceptions, rm timeout | A | Unit with fault-injected Podman client: each fault gives unconfirmed removal, FAIL and kept inputs (D) | open |
| R1-B2 / R2-B2 | Test-side teardown (T3 network, T7 container) on timeout or partial setup | B | Adversarial: teardown verified by independent query after forced failure (D) | open |
| R1-B2 / R2-B2 | Replica teardown on timeout | C | Replica helper: timeout path removes and checks the container (W) | open |
| R1-B3 / R2-B3 | Build identity: replacement refs and link blobs in build.sh and install | A | Unit: replacement ref and 120000 entry refused by both; staged bytes compared with IDs (D) | open |
| R1-B3 / R2-B9 | Stale-image fixture fails in setup (missing parent) | B | Integration: the stale-image test reaches the label check (D) | open |
| R1-B4 | Effective limits, scratch separation, exact gate environment | A | Integration: effective UID, NoNewPrivs, cgroup memory, CPU and pids, separate scratch across two gates (D) | open |
| R1-B4 / R2-SF2 | PYTHONDONTWRITEBYTECODE restored for subprocesses | A | Integration: environment check includes it; a subprocess writes no bytecode (D) | open |
| R1-B5 / R2-B5 | Brief absence self-confirming; selection copied from receipt | A | Integration: omitted known brief, changed selection and drift are each VOID through check_receipt (D) | open |
| R1-B6 | T1 linked gitdir | B | Resolved by inspection (R2). Adversarial T1 red/green on reviewed revision (D) | inspection: RESOLVED; exec open |
| R1-B7 | T5 forged result | B | Resolved by inspection (R2). Adversarial T5 (D) | inspection: RESOLVED; exec open |
| R1-B8 / R2-B6 | T3/T4 reversals rejected by production settings check | B | Adversarial: reversal validates exactly the one intended setting difference (D) | open |
| R1-B8 / R2-B7 | T7 enumeration duplicate descriptor; T8 accepts any git run | B | Adversarial T7 denial equals [0,1,2] after closure check; T8 requires the specific no-credential outcome (D) | open |
| R1-B9 / R2-B8 | Evidence without observation: policy-edit reversal, private-policy search, hang watcher | B | Integration: same-fixture paired runs; watcher matches parent/child and sessions, propagates errors (D) | open |
| R1-B10 / R2-B9 | INV-01 attribution, path normalisation, per-gate uniqueness, approved rule change | B | Integration: ignores only in hostile variant; exactly one clean observation per gate; diagnostic removed by rule change (D) | open |
| R2-B9 | test_materialise expects old message (regression) | B | Unit: specific refusal message and no-write check (D) | open |
| R2-B4 | Protected test copy trusted too early | C | Disposable environment (above) plus runbook: verified bytes before privileged use; same for runner install (W) | open |
| R1-B11 / R2-B10 | WSL evidence: trusted origin, UID and source binding, duplicate and conflict rejection, clean replica exits | C | Summariser unit tests plus replica runs (D, W) | open |
| R1-B12 / R2-B11 | W1: invalidation status, enforced immediacy, effective policy by Z0 | C | positive_controls w1 (W) | open |
| R1-B13 / R2-B11 | W2: protected attributable before-results with real versions; ENOEXEC strict; interop not re-enabled | C | Workstation W2 (W); stays failed or incomplete until shown | open |
| R1-B14 / R2-B12 | W3: real launcher assets, exact modes and mount, actual errno; guard on same ext4 fixture | C | positive_controls w3 and workstation W3 (W) | open |
| R1-B14 | gate.py bootstrap before imports; canonical config paths | A | Resolved by inspection (R2 B14 note). Unit: bootstrap refusal cases (D) | inspection: PARTLY; exec open |
| R1-B15 / R2-B13 | W4: complete listener inventory incl. systemd sockets, Desktop state, inaccessible config is incomplete | C | Workstation W4 with Z0-verified inventory (W) | open |
| R1-B16 / R2-B14 | W5: absence vs inaccessible, unmet su reported incomplete, exact synthetic identities kept | C | Workstation W5, positive_controls w5, replica W5 (W) | open |
| R2-B15 | Runbook order: launcher paths, state before config, session and assets before probes, wheel checks stop on mismatch, pinned compiler | C | Z0 dry run of the runbook on a disposable distribution (D) | open |
| R1-SF1 / R2-SF1 | Streamed bounded preparation | A | Unit: wide and deep trees refused within bounds; partial cleanup (D) | open |
| R1-SF2 / R2-SF2 | Git 2.34 fsmonitor, Podman 3.4 flags, cgroups, fd preservation | A | Disposable checks per flag; unsupported control fails closed (D) | open |
| R1-SF3 / R2-SF3 | Executable modes, base interpreter is CPython 3.12 | C | Install step check (W) | open |
| R1-SF4 / R2-SF4 | Receipts append-only and gaps | A | Resolved by inspection (R2). Unit tests (D) | inspection: RESOLVED; exec open |
| R1-SF5 / R2-SF5 | README holds: format gate, 0A exit, agents excluded from assurance, 007 authorship, D11/0B hold | C | Static review | open |
| R2-SF6 | Preparation failures (Podman timeout, inspect shape) as typed refusals with a record | A | Unit: each failure yields a refused receipt (D) | open |
| R1-N1 | Explicit container name; one capture helper | B | Resolved by inspection (R2) | inspection: RESOLVED |
| R1-N2 | pytest discovery narrowed | — | Resolved by inspection (R2). Root `make check` unchanged | inspection: RESOLVED |
| R2-N3 | Runbook text: partial W2 history; summariser argument order | C | Static review | open |

A finding found during a cycle gets a new row: R3-…, or the component's review file. A row is closed only by its component's review outcome together with Z0's green run, or by Z0's explicit disposition.

## Records kept (ADR 0007 §6)

Kept in git and append-only, for research and experience memory:
- review files and their prompts (`docs/reviews/`, `docs/reviews/prompts/`)
- this map's outcome column
- Z0's red/green results: the junit XML and the baseline manifest hash, under `docs/verification/008/<cycle>/`
- observations (`docs/research/observations.md`)
