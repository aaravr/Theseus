# 008 decomposition: components, verification, obligations

Authority: ADR 0006 and ADR 0007 (Z0, 2026-12-26). The parent, `008-isolation-boundary.md`, stays `blocked` with its budget exhausted. Its plan (§1–§9) is still the specification. Nothing here relaxes it. Revised after `docs/reviews/008-decomposition-round1-codex.md` (DR below).

Sources: R1 = `008-round1-codex.md`, R2 = `008-round2-codex.md`, DR = `008-decomposition-round1-codex.md`, with B/SF/N for blocking, should-fix and nit.

## 1. Components

| | Component | Scope | Brief |
|---|---|---|---|
| A | Runner core correctness | Git output, deadline, lifecycle and cleanup, build identity, revision binding, receipt validity | `008a-runner-core.md` |
| B | Verification test integrity | Adversarial and integration fixtures, non-vacuous controls and reversals, descriptor and credential-helper checks, regressions | `008b-test-integrity.md` |
| C | WSL2 operational acceptance | W1–W5 evidence, denial classification, installation and the owner-operated runbook | `008c-wsl-acceptance.md` |

**Order.** A, then B, then C. Each branches from the previous component's reviewed head.

**0A.R completion** has three steps:
1. All three components reach component GO, with every obligation (§6) closed under §7, and every verification obligation V-01 to V-07 (§8) closed.
2. One combined run from a single reviewed revision:
   - in the sealed VM: every unit, integration and adversarial test, every synthetic case (SN), and every replica reversal;
   - on the workstation: every W1–W5 production denial and positive.
   It must give a COMPLETE evidence summary, with nothing skipped and nothing missing.
3. Z0's formal acceptance.

W2 and W5 stay INCOMPLETE until actually demonstrated. No disposition makes them COMPLETE.

## 2. Verification methods

Each obligation (§6) names exactly one primary method.

| Code | Method | Used for | What counts |
|---|---|---|---|
| RG | Red/green | A runner or procedure defect | The target tests are reviewed, then fail on the unchanged code for the stated obligation (red). After the reviewed fix they pass (green). The tests are unchanged between the two runs (§4) |
| DF | Discrimination against seeded faults | A defective test. The test itself is the subject | A frozen outer check runs the subject test against (a) the reviewed implementation, where it must pass, and (b) each named seeded fault for that obligation, where it must fail at its target check. The old subject must demonstrably fail to discriminate, by passing on a fault or erroring on the correct code. The new subject must discriminate. Only the subject changes |
| SN | Synthetic cases | Evidence logic and procedures that a correct workstation cannot exercise | Paired valid and invalid synthetic inputs, each with an exact expected result, run in the VM before any real acceptance |
| WS | Workstation acceptance | Real installation, production denials and positive controls | The reviewed procedure, run by Z0 on the workstation, authenticating at a terminal. Captured directly into protected storage (C-01). It is separate from the sealed red/green runs |
| RC | Regression confirmation | Already resolved by inspection | One green run of the existing tests on the reviewed revision. A test-based item also gets a DF run. There is no artificial red. *For test-based items, superseded by §8.2.3* |
| ST | Static | Documentation | The component reviewer confirms the exact text |
| DZ | Z0 disposition | Only where Z0 explicitly decides | Recorded in the outcome log with the reason. It never converts INCOMPLETE W2 or W5 evidence to COMPLETE |

**Seeded faults** are small reviewed patches in `drafts/assurance/verification/faults/<obligation>-<n>.patch`. Each one removes or weakens exactly one control, for example dropping `--noconftest` or skipping the absence query. They are applied only inside the sealed VM, to a scratch copy, never to the reviewed tree or to production. The fault catalogue, the outer check's command and its expected observations are frozen with the cycle's test review.

## 3. Environments and routing

| Step | Where |
|---|---|
| RG, DF and SN runs, including Podman fixtures, adversarial T1–T8, seeded faults and altered-input cases | The sealed VM (Hyper-V, or an equivalent isolated hypervisor), disconnected |
| Synthetic privileged rehearsal: installation as a synthetic launcher user, `build.sh` offline, the runbook dry run with negative cases | The sealed VM, as its own root and a synthetic `theseus-launcher` |
| Weakened W controls (W1, W4 and W5 reversals; the relaxed W3 guard) | Disposable replicas inside the sealed VM only |
| Ordinary unit tests needing no Podman and no privilege | The sealed VM, or the WSL2 scratch distribution, but only if every WSL seal check in §4 passes. Otherwise the VM |
| WS: reviewed real installation, W1–W5 production denials and positive controls, Z0 terminal authentication | The actual workstation |
| W2 before-results | Historical only. Interop is never re-enabled |

Until a VM backend is confirmed (Hyper-V feasibility, ADR 0007), no RG, DF or SN run happens. If no isolated hypervisor is available, Z0 is asked to decide.

## 4. Sealed baseline and each run

**Built once, then sealed.** The seal has to include every offline input that any run needs:
- the Ubuntu 22.04 server image, checked against its published SHA-256
- pinned `git`, `podman`, `python3`, `python3-pytest`, `uidmap`, `slirp4netns` and `crun`
- the gate test image, built from the reviewed lock and verified wheelhouse (ADR 0004)
- the pinned Python base image
- the replica base image and the built replica image (its `apt` step needs network, so it is done before sealing)
- the users: `tester` (no sudo) and the synthetic `theseus-launcher`, with no credentials, keys or tokens

Z0 records the baseline manifest and its SHA-256:
- the image hash
- `dpkg-query -W`
- the tool versions
- the image IDs
- the wheelhouse hashes
- `findmnt -rn`
- `ip -o link`
- `ip route`

Then Z0 removes all network adapters and takes the checkpoint `golden`, recording its ID.

**Seal checks, done by Z0 before any reviewed code runs, with the VM's and Windows' own tools.** The runner is never used for these.

- **Windows side (Hyper-V):**
  - `Get-VMNetworkAdapter -VMName <vm>` is empty.
  - `Get-VMIntegrationService` shows Guest Service Interface disabled.
  - Enhanced session mode is off.
  - The restored checkpoint ID equals the recorded one.
  - Exactly three disks are attached: the system disk, the input disk (read-only) and a fresh output disk.
- **Inside, as root, before the input disk is mounted:**
  - `ip -o link` shows only `lo`, and `ip route` is empty.
  - `findmnt -rn` equals the sealed list.
  - No `~/.ssh`, credential helpers, tokens or agent sockets exist for any user.
  - `env` for `tester` holds only the sealed values.
  - The baseline manifest, recomputed, has the recorded hash.
- **WSL2 scratch only:**
  - `/proc/sys/fs/binfmt_misc/WSLInterop` is absent.
  - `findmnt -rn` shows no `drvfs`, `9p` or `/mnt/wsl` entries.
  - There is no `/run/user/*/ssh-agent*` and no forwarded agent.
  - Tests run under `unshare -rn`, and `ip route` inside that is empty.
  - Input arrives by `wsl -d <d> -u tester -- sh -c 'cat > in.bundle' < in.bundle` and output leaves by the reverse. Nothing is mounted.
  - Any failed check means the VM is used instead.

**Each run:**
1. Restore `golden`.
2. Run the seal checks.
3. Attach the input disk read-only. It holds the reviewed `git bundle` and its SHA-256.
4. Verify the hash, `git clone --no-local`, check the commit ID, and `git archive` into `tester`'s home.
5. Run the frozen invocation as `tester`.
6. Write the reports to the output disk, then detach it.
7. Discard the state.

## 5. Cycles and evidence

**A cycle covers at most three obligations.**
1. **Tests and checks.** Claude commits the target tests (RG), or the subject tests, seeded faults and outer check (DF), or the synthetic cases (SN), with `Coded-By: claude`. *The original subject stays frozen until the fix (§8.2.4).*
2. **Test review.** Codex reviews them read-only, before any red. It checks that each target observes its obligation, preconditions are separated (below), and the frozen invocation and expected observations are complete.
3. **Red**, or the DF baseline: Z0 runs it in the sealed environment.
4. **Fix.** Claude makes the smallest change. RG changes only implementation files. DF changes only the named subject tests.
5. **Fix review.** Codex reviews the fix read-only.
6. **Green.** Z0 runs it in the same baseline with the same invocation.

A CHANGES verdict at either review counts toward the component's two rounds (ADR 0007). Mini-cycles get no budget of their own. **Component GO** is a final Codex review of the component's whole diff, confirming that each of its obligations is closed. It is distinct from a cycle review. *What component GO confirms and establishes is superseded by §8.2.1.*

**Making red mean the property.** Target checks use `require("<obligation>", condition, detail)`, which raises `ObligationFailed` tagged `[<obligation>]`. Prerequisites use `precondition(...)`, which raises `PreconditionFailed`. Each target test also asserts its positive control and its clean teardown. A red counts only if both of these hold:
- each target node failed with `ObligationFailed` carrying its own tag;
- no `PreconditionFailed`, setup error, collection error, or other exception occurred in that node.

**Run record** `run.json`, written for every run:
- the reviewed commit, and `git rev-parse <commit>:drafts/assurance/tests`
- the exact invocation and its hash
- the baseline manifest hash
- the target node IDs and their obligation tags
- the seeded faults applied (for DF)
- the complete JUnit XML, with every node ID and outcome, skips and errors included
- any non-JUnit operational evidence files, with their hashes

**Red/green comparison**, checked by Z0 and by the reviewer:
- The same baseline hash and invocation hash.
- The same `tests` tree for RG. For DF, only the named subject files differ.
- The same complete node inventory, with no missing and no duplicate IDs.
- Every non-target node has the same outcome in both runs.
- Every target node goes from `ObligationFailed[tag]` to passed. *For DF and CF, superseded by §8.2.3.*
- Zero skips anywhere.
- Records are rejected if they are missing or duplicated, or if they are bound to a different commit, baseline or invocation.

Records go to `docs/verification/008/<cycle>/` and are append-only.

## 6. Obligations

Each obligation is one independently checkable case. The outcome is filled only from the outcome log (§7).

### A · Runner core

| ID | Obligation | Source | Method | Env |
|---|---|---|---|---|
| A-01 | Gate output: the pipe still open after the client exits gives FAIL, "not fully observed" | R1-B1, R2 table 1 | RC | VM |
| A-02 | Gate output: a reader exception gives FAIL with the error recorded | R1-B1 | RC | VM |
| A-03 | Gate output: a final overflowing chunk is counted, giving overflow and FAIL | R1-B1 | RC | VM |
| A-04 | Deadline: the time is sampled after exit is observed. A zero exit seen after the deadline, and a poll spanning it, give a timeout | R1-B1, R2-B2 | RG | VM |
| A-05 | Git output: explicit EOF and reader success are required. A reader failure gives GitError, and the child is terminated and reaped. A zero-exit Git with a read failure between NUL records is refused before materialisation, and no gate launches | R2-B1 | RG | VM |
| A-06 | Disposal: a kill fault, a bounded reap timeout, and an exception from `process.kill` or `wait` never skip `rm` | R1-B2, R2-B2 | RG | VM |
| A-07 | Disposal: an `rm` failure or timeout still leads to the independent absence query. Failed removal with confirmed absence is recorded separately. A query fault means unconfirmed | R2-B2 | RG | VM |
| A-08 | Disposal: an interruption during cleanup still leaves the absence query run, and the interruption is re-raised | R2-B2 | RG | VM |
| A-09 | Uncertain removal: FAIL is recorded, no further gate is launched, and inputs are kept frozen. These are three separate assertions | R1-B2, R2-B2 | RG | VM |
| A-10 | Build: `build.sh` reads Git with the same isolated semantics as installation (no replace objects, no system or global config) | R2-B3 | RG | VM |
| A-11 | Build and install: a Containerfile or lock entry that is not a regular blob (for example mode 120000) is refused | R2-B3 | RG | VM |
| A-12 | Build: the staged bytes are hashed and compared with the approved blob IDs before use. A safely ignored replacement ref and actually substituted bytes are told apart | R2-B3, DR-B5 | RG | VM |
| A-13 | A stale image label (another revision or lock) is refused before launch, with a refused receipt and no gate run | R1-B3, DR-B5 | RG | VM |
| A-14 | The real `build.sh` runs offline in the VM. There is no proxy or credential in its environment, and a wheel missing from the lock is refused | R1-B4, DR-B5 | RG | VM |
| A-15 | Effective container state across two gates: UID, NoNewPrivs, cgroup memory, CPU and pids, read-only mounts, separate scratch | R1-B4, R2-SF2 | RG | VM |
| A-16 | Exact startup environment: image defaults are removed, `PYTHONDONTWRITEBYTECODE=1` is restored, and a subprocess writes no bytecode | R1-B4, R2-SF2 | RG | VM |
| A-17 | Brief selection is supplied independently at `run` and at `check-receipt`, never copied from the receipt. Verified absence is recomputed | R1-B5, R2-B5 | RG | VM |
| A-18 | Brief: a link is refused. A known brief wrongly declared absent is refused at issuance and VOID at revalidation | R2-B5 | RG | VM |
| A-19 | Receipt: inconsistent stage, verdict and usable flags are refused at revalidation | R2-B5 | RG | VM |
| A-20 | Receipt: one-field drift against a valid control, for each bound field, at both issuance and revalidation | R1-B5, R2-B5 | RG | VM |
| A-21 | Preparation failures (a Podman timeout, a malformed inspect shape) give a typed refusal and a failed record when storage works | R2-SF6, DR-SF2 | RG | VM |
| A-22 | Bounded preparation: the run stops early at cumulative path and entry limits before buffering everything. Descriptors are bounded and no links are followed. Wide, deep and partial-cleanup cases | R1-SF1, R2-SF1, DR-SF2 | RG | VM |
| A-23 | Receipts: gap, partial-line and truncation detection, and append-only enforcement in `run` and `check-receipt` | R1-SF4, R2-SF4, DR-SF2 | RC | VM |
| A-24 | `gate.py` bootstrap runs before any import, and the configuration keeps canonical paths (runner portion of R1-B14; inspection: resolved) | R1-B14, R2 table 14 | RC | VM |
| A-25 | Git 2.34 empty `core.fsmonitor`, and Podman 3.4 flags (`--pull=never`, `--unsetenv-all`, tmpfs, bind options, inspect fields, fd preservation): each verified, or an unsupported control fails closed | R1-SF2, R2-SF2 | RG | VM |

### B · Test integrity

| ID | Obligation | Source | Method | Env |
|---|---|---|---|---|
| B-01 | A probe is credited only after a clean, complete run with exact keys. Crashed, timed-out, overflowing or incomplete reports are rejected, raw subprocess paths included | R1-B8, DR-B6 | DF | VM |
| B-02 | T1 linked gitdir: the target is unchanged after preparation, scratch succeeds, and the exposed target receives both writes (inspection: resolved) | R1-B6 | DF | VM |
| B-03 | T5 forged result: exact new files, exits 1 and 0, and both reversals through the same decision (inspection: resolved) | R1-B7 | DF | VM |
| B-04 | T3 reversal: actual connectivity, with the network setting as the only change. The settings observer accepts exactly that delta and checks every other setting | R2-B6, DR-B6 | DF | VM |
| B-05 | T4 reversal: the actual token is present, with the environment as the only change, validated the same way | R2-B6, DR-B6 | DF | VM |
| B-06 | T6b: the effective CHOWN bit and a successful chown on reversal, all sets zero on denial. T6c: ENOENT and the substitute's known bytes | R1-B8, DR-B6 | DF | VM |
| B-07 | T7: the enumeration descriptor's closure is verified, and the denial is exactly [0, 1, 2]. The same canary descriptor is used on both paths, and the preserving process exits cleanly | R1-B8, R2-B7 | DF | VM |
| B-08 | T8: stderr is captured, and a specific no-credential outcome is required, rejecting crashes and unrelated fatal errors. The working helper gives the exact canary on reversal | R1-B8, R2-B7 | DF | VM |
| B-09 | Private-policy search: the same marker and fixture, with only the mount changed. The search is complete and unreadable locations are accounted for | R1-B8, R2-B8 | DF | VM |
| B-10 | Policy edit: the reversal runs on the same fixture within the same test, and a denial recorded without its reversal is rejected | R1-B9, R2-B8 | DF | VM |
| B-11 | Hang watcher: the Podman client's own marker is excluded. Parent and child are matched by relationship and sessions, and sampling errors propagate | R1-B9, R2-B8 | DF | VM |
| B-12 | Late writer: synchronised, with a scratch control, and the manifest verified independently | R1-B9, DR-B6 | DF | VM |
| B-13 | INV-01 baseline: sibling ignores appear only in the hostile variant, with known-prefix normalisation. Exactly one clean observation per gate, the exact sole diagnostic and verdict reasons, and every other gate clean | R1-B10, R2-B9 | DF | VM |
| B-14 | INV-01 sensitivity: removing each command protection (`--noconftest`, `--isolated`, the manifest filter) changes the exact observation | R1-B10, DR-B6 | DF | VM |
| B-15 | An approved rule change removes that specific diagnostic | R1-B3, R2-B9 | DF | VM |
| B-16 | The stale-image fixture creates its parent, so it reaches the label check. Pairs with A-13 | R2-B9 | DF | VM |
| B-17 | The stale-ref refusal names the exact reason | R1-B10, DR-B6 | RC | VM |
| B-18 | `test_materialise`: the current specific refusal message, plus the no-write check | R2-B9 | DF | VM |
| B-19 | Test-side teardown (T3 peer, listener and network; T7 container; partial setup): named, and independently checked after a forced failure | R1-B2, R2-B2, DR-B5 | DF | VM |
| B-20 | Explicit container name and one capture helper kept (inspection: resolved) | R1-N1 | RC | VM |
| B-21 | Root pytest discovery keeps only `testpaths` (inspection: resolved) | R1-N2, DR-SF1 | ST | — |

### C · WSL2 acceptance

| ID | Obligation | Source | Method | Env |
|---|---|---|---|---|
| C-01 | Evidence is captured directly into protected storage, bound to the run, the reviewed revision, the source and the UID | R1-B11, R2-B10 | SN, then WS | VM, then workstation |
| C-02 | The summariser rejects missing, duplicate and conflicting records, a failed outer process, and records from another revision or UID | R1-B11, R2-B10, DR-B7 | SN | VM |
| C-03 | Replica records require a clean outer exit, exactly the expected records and no duplicate keys | R2-B10 | SN | VM |
| C-04 | Replica teardown on a timeout or partial setup removes the container and confirms its absence | R1-B2, R2-B2 | SN | VM |
| C-05 | W1: both targets, with seed and invalidation statuses required. An explicit timing criterion. Effective policy, overrides included, verified by Z0. No NOPASSWD | R1-B12, R2-B11 | SN, then WS | VM, then workstation |
| C-06 | W1 replica: the same-UID cache reversal, for both targets | R1-B12 | SN | VM replica |
| C-07 | W2: exactly three commands, the literal PowerShell argument, ENOEXEC strictly, and the Linux control. Before-results are protected and attributable, with actual versions. Missing history stays INCOMPLETE. Interop is not re-enabled | R1-B13, R2-B11 | SN, then WS | VM, then workstation |
| C-08 | W3: the same known launcher files (mirror, policy, image, evidence), the exact mount type and modes, non-creating opens with the actual errno | R1-B14, R2-B12 | SN, then WS | VM, then workstation |
| C-09 | W3 guard: policy loading and executable selection on the same ext4 fixture, with only the guard relaxed, recorded externally | R1-B14, R2-B12 | SN | VM |
| C-10 | W4: a complete listener inventory verified by Z0, systemd `ListenStream` included. Inaccessible configuration means INCOMPLETE. Both loopbacks are checked. Omitted-listener and inaccessible-config cases are tested | R1-B15, R2-B13, DR-B7 | SN, then WS | VM, then workstation |
| C-11 | W4: Desktop integration state verified, both group views, and the launcher's runtime session | R1-B15, R2-B13 | WS | workstation |
| C-12 | W4 replica: the shared socket and TCP probe reverses, with clean statuses | R1-B15, R2-B13 | SN | VM replica |
| C-13 | W5: both identities per tool, absence told apart from broken discovery, the exact status, stdout and stderr. "No authentication agent found" is insufficient | R1-B16, R2-B14, DR-B7 | SN, then WS | VM, then workstation |
| C-14 | W5: an unmet production su is reported INCOMPLETE and never printed as PASS. The synthetic positive's exact identity is kept, and the unsupported-reversal exception (plan §9 W5) is preserved | R1-B16, R2-B14 | SN, then WS | VM replica, then workstation |
| C-15 | Protected copy and install: exact paths, modes and raw bytes are verified before any import or privilege. Altered inputs are tested | R2-B4, DR-B2 | SN | VM |
| C-16 | Runbook order: launcher paths, state before config, session and W3 assets before probes, replica output in owned scratch. Wheel verification stops on a mismatch, with a pinned compiler and the transferred set checked against the transitive lock. Negative wheel-set cases, plus a successful offline rehearsal | R2-B15, DR-B7 | SN | VM |
| C-17 | Independent comparison of the base and the runner path at installation | R2-B3 | SN, then WS | VM, then workstation |
| C-18 | Executable modes, and the base interpreter confirmed as CPython 3.12 | R1-SF3, R2-SF3 | SN | VM |
| C-19 | README holds: the format gate, the 0A exit condition, agents excluded from `theseus-assurance`, the 007 authorship check, the D11 and 0B scheduling hold | R1-SF5, R2-SF5 | ST | — |
| C-20 | Runbook text: partial W2 history described correctly; summariser argument order | R2-N3 | ST | — |

**Cross-cutting**, satisfied by this document and checked at each component GO: DR-B1 (§4), DR-B2 (§3), DR-B3 (§2 DF), DR-B4 (§5), DR-SF1 (stable IDs, §7), DR-N1 (A-24 and C-08/C-09 split; `docs/progress.md`).

## 7. Outcome log (append-only)

One line per event, never edited:
`YYYY-MM-DD · <ID> · <event: test-review GO/CHANGES, red, DF-baseline, fix-review GO/CHANGES, green, component GO, DZ> · <reference>`

An obligation closes only with a green or WS record and a GO at both its cycle review and its component GO, or with a DZ entry. *Superseded by §8.2.1 (Z0 disposition 2026-12-26, ADR 0008); kept for the record.* A finding newly found during a cycle gets a new ID, with the next number in its component.

- 2026-12-26 · all · decomposition round 1 review: CHANGES · `docs/reviews/008-decomposition-round1-codex.md`
- 2026-12-26 · all · decomposition round 2 review: CHANGES (repair limit reached; briefs blocked for Z0 disposition) · `docs/reviews/008-decomposition-round2-codex.md`
- 2026-12-26 · all · DZ: Z0 disposes decomposition round 2 by converting its seven BLOCKING findings into verification obligations V-01 to V-07 (§8), with SF1 carried in V-04 and N1 fixed. No repair round is consumed or reset; existing acceptance conditions are kept · ADR 0008
- 2026-12-26 · V-01..V-07 · DZ (ADR 0009): qualified state removed, VR2 B1-B3 required changes adopted; bounded confirmation CONFIRMED; no V obligation closed · `docs/reviews/008-vobligations-confirmation-codex.md`

## 8. Verification obligations V-01 to V-07

Authority: Z0's disposition of decomposition round 2, 2026-12-26 (ADR 0008).
- The review budget was exhausted (`docs/reviews/008-decomposition-round2-codex.md`, DR2 below). Z0 did not order a third repair round. Instead each DR2 BLOCKING finding becomes one verification obligation, V-01 to V-07.
- Revised after `docs/reviews/008-vobligations-round1-codex.md` (VR1 below).
- Revised under Z0's disposition of VR2 (`docs/reviews/008-vobligations-round2-codex.md`, ADR 0009), with no third repair round:
  - the qualified state is removed;
  - circular dependencies are removed;
  - mechanism closure is separated from per-run evidence;
  - Codex's VR2 required changes are adopted (B1 in 8.1, B2 in 8.2.3, B3 in 8.2.1).

### 8.1 Rules common to every V obligation

**Additive only.**
- These obligations add to §1–§7, to the parent plan (`008-isolation-boundary.md` §1–§9) and to ADR 0006 and 0007. They relax nothing.
- Where a V obligation names a replacement for an earlier rule, the replacement applies (8.2). Elsewhere the stricter requirement applies.
- Every existing acceptance condition stands:
  - the three-step 0A.R completion (§1);
  - W2 and W5 stay INCOMPLETE until demonstrated (§1);
  - DZ never converts INCOMPLETE or missing evidence (§2);
  - the narrowly labelled plan §9 W5 unsupported-reversal exception;
  - the two-round component budgets (ADR 0007);
  - order, roles and containment.

**Two kinds of evidence** (VR2 B1).
- **Mechanism evidence (Q)** shows that a V obligation's own mechanism works. Examples: a reviewed procedure, Z0's seal records, rehearsals, paired synthetic rejection cases. Z0 captures it into protected storage. Q never credits an A, B or C obligation.
- **Run evidence (R)** is what each individual invocation must itself carry to be credited. Examples: V-02's per-run input comparison, V-04's reconciled protected record. R is a condition of that run's credit and of the acceptance it supports. It is **never** a condition of closing a V obligation.

**States of a V obligation.** There are two: **open** and **closed**.
- A V obligation **closes** when both of these are recorded:
  1. a Codex ST GO on the exact text that implements it;
  2. every Q item in its row, captured by Z0.
- Closure never depends on the credited evidence of any destination it gates, nor on the combined run. That removes the circular dependency with §1 step 2.
- The runner and the code under test never attest any of it.

**Credit gate** (ADR 0008 decision 2).
- No work that depends on an **open** V obligation earns credit. This covers execution of any method, static checks, review decisions used for closure, obligation closure, component GO and the combined acceptance.
- Such work is recorded as **uncredited**, with that V as the reason. It never later acquires credit, and is repeated after the V obligation closes.
- Each row's *Gates* column lists the dependent destinations. A dependency on a section covers every obligation that uses that section.
- After closure, every dependent run must still carry its own R evidence to be credited.

**Order, achievable without cycles.**
- **V-01, V-02, V-04 and V-05** close before any credited run of any component. Their Q comes from the VM procedure's independent approval, its demonstrated rehearsals, and SN rejection pairs. None of it is credited evidence.
- **V-03** closes before the first DF or CF cycle.
- **V-06 and V-07** close on a Codex ST GO of their conditions in this section (8.3), with no destination evidence. From then on, each relevant cycle's test review must confirm that the target or subject tests implement those conditions. That confirmation is a condition of the cycle's credit (R), not of V closure. This holds for A, B and C alike, so no V obligation waits on a later component.
- The component order A → B → C is unchanged.

**Closing evidence** in each row lists Q for closure and R for each dependent run. Both are mandatory, in addition to these common rules.

### 8.2 Replacements of earlier rules

These texts replace the rules they name. The originals stay in place, marked as superseded.

1. **Closure** (replaces the §7 closure sentence, VR2 B3). An obligation is **ready for component review** when two things hold:
   - every **primary and supplementary** stage listed for it has a credited, successful result, in this order, with every subcase present. Supplementary stages include those added in §6 or §8: C-15 and C-17 WS (V-02(e)), B-20 ST (V-04(h)), and the DF or CF evidence of a test-based RC item (8.2.3);
   - every gating V obligation is closed.

   | Method | Stages, in order |
   |---|---|
   | RG | test-review GO, red, fix-review GO, green |
   | DF | test-review GO, DF baseline, fix-review GO, DF after |
   | CF (8.2.3) | test-review GO, confirmation with its sensitivity case |
   | RC | test-review GO, the confirmation run, a reviewer RC record |
   | SN | test-review GO, paired SN results |
   | SN with a correction of defective evidence logic | test-review GO; the reviewed frozen failing case, observed failing before the correction; fix-review GO on the correction; a successful rerun of the same frozen case and of the required pair; then any dependent WS stage |
   | SN then WS | the SN stages, then a credited WS run under a reviewed procedure |
   | WS | an explicit successful procedure-review GO, then the WS run |
   | ST | a reviewer ST record with GO |

   - **Component GO** confirms readiness and **establishes closure** for each obligation it names. This replaces §5's description of component GO as confirming obligations already closed.
   - Every applicable review decision must exist as a GO. A missing decision fails the stage, as a CHANGES decision does.
   - A CHANGES decision, an invalid run or an uncredited result never satisfies a stage.
   - **DZ** is a separate, reasoned, recorded path. It never supplies missing or INCOMPLETE evidence, never waives the combined acceptance, and allows no exception beyond plan §9 W5's unsupported reversal.
2. **Outcome-log events** (extends §7). Every event carries an immutable reference and an explicit credit outcome: `credited`, `uncredited: <reason>` or `rejected: <reason>`. The events are:
   - test-review GO or CHANGES, fix-review GO or CHANGES;
   - red, green, DF baseline, DF after, confirmation, RC, SN, WS, ST;
   - attempt, invalid run, correction;
   - component CHANGES, component GO, combined outcome, DZ.

   Prompts are kept (ADR 0007 §6).
3. **DF, confirmation and test-based RC** (VR2 B2). This replaces, for DF and CF, §5's requirement that every target go from `ObligationFailed[tag]` to passed. It also replaces §2's "A test-based item also gets a DF run".
   - **Outer-check health and subject outcome are recorded separately**, for each clean and each faulted copy. The frozen outer check must be healthy on every copy, or the run is invalid.
   - **DF.** Z0 verifies that each named fault is actually applied, in a disposable replica.
     - With the **old subject**, the exact historical symptom is observed, as fixed at test review. It is one of two things:
       - on a **faulted** copy, the subject passes, or fails for a reason other than its target;
       - on the **clean** copy, the subject fails on correct code for the reviewed wrong reason. This is the genuine defect of B-16 (the missing fixture parent) and B-18 (the stale expected message).
     - With the **corrected subject**, the clean copy passes, and each faulted copy fails at the target check for the intended reason.
     - Unrelated setup, collection and generic errors never count, on any copy (ADR 0007 §4).
   - **CF (confirmation)** is for cases already sound by inspection. No historical failure is required. A reviewed sensitivity fault, in a disposable replica, makes the target fail for the intended reason, and the clean copy passes. Reviewed new confirmation tests are allowed where none exists.
   - **Test-based RC** keeps its green regression run on the reviewed revision. It adds DF where a genuine test defect exists, otherwise CF.
   - **Method selection by defect type**, fixed and recorded at each cycle's test review:
     - a runner or procedure defect is RG;
     - a defective test is DF;
     - a case sound by inspection is CF, plus RC's green run for RC rows.
     - Therefore B-02, B-03 and B-17 are DF or CF. A-13, A-14 and A-25 are RG or CF. B-16 and B-18 are DF. RG keeps §5's transition rule.
4. **Freeze** (replaces the permission in §5 step 1). The original subject stays unchanged until the fix stage. It is never committed changed before its baseline.

### 8.3 The obligations

| ID | Source | Required (the review's described change, restated as conditions) | Gates | Closing evidence |
|---|---|---|---|---|
| V-01 | DR2-B1 seal reproducibility | (a) Isolation is finalised before the baseline manifest and its hash are recorded. The manifest excludes nothing that is later removed. (b) Host shares, integration services, enhanced session, clipboard and any forwarded access are explicitly excluded and checked. The sealed mount list holds only named, expected entries. (c) The seal has a stable restore identity, with a clean restore check. (d) Fresh transfer media are attached once, before they are checked. (e) Independent passes, recorded by Z0, cover the actual users and backend before any reviewed code runs, including privileged rehearsals (§3). (f) Any other hypervisor needs its own equivalent, reviewed checklist. (g) The WSL2 scratch path is either fully specified, with a verified clean import, a credential-free environment, isolated transfer and the shared-kernel residual risk (ADR 0007 §2), or withdrawn, leaving only the VM | §3, §4. Every VM and WSL-scratch run, and every destination credited from one | Q: independent approval (ST GO) of the empirically demonstrated VM procedure. Z0's accepted-seal record for each environment used. The procedure's rehearsals, recorded. R: each run's seal-check and host-check records |
| V-02 | DR2-B2 reviewed tree versus executed tree | (a) Before any execution, import or privileged use, workstation included, Z0 compares the exact paths, modes and raw bytes against the reviewed commit, independently of `git archive`. Export attributes cannot omit or substitute bytes. (b) A verified repository with its Git objects stays available for Git-dependent cases (A-10 to A-12). (c) External configuration, fixtures, environment and collection inputs are frozen with the tests. The allowed correction diff is named, and checked before credit. (d) An independently captured comparison is recorded for **every actual invocation**: RG, DF, CF, RC, SN, ordinary tests, WS and the combined run. A run without its own comparison is rejected. (e) C-15 and C-17 each get, in addition to SN, a **WS** comparison of the real privileged inputs before import or privilege | §3–§5, §1 step 2. C-15, C-17, A-10 to A-12. Every credited run | Q: ST GO on §4 and the VM procedure, and the procedure's input-binding rehearsal. R, per run: the comparison record. C-15 and C-17: the WS comparison as a supplementary stage (8.2.1) |
| V-03 | DR2-B3 truthful baselines | (a) The freeze rule of 8.2.4. (b) The DF and CF comparisons of 8.2.3, replacing the incompatible transition rule for those methods. (c) The method choice is made by defect type (8.2.3): B-02, B-03 and B-17 are DF or CF; A-13, A-14 and A-25 are RG or CF; B-16 and B-18 are DF. Other rows, including V-06, are consistent with it. (d) Reviewed new confirmation tests are allowed where none exists. (e) B-16 and B-18 need an outer observation of the missing label check or the wrong message. A generic old error never counts. (f) Weakened copies exist only in disposable replicas | §2 DF, RC and RG. §5's cycle, freeze and comparison rules. B-02, B-03, B-16 to B-18, A-13, A-14, A-25 | Q: ST GO on 8.2.3 and 8.2.4. R: each destination's stages under 8.2.1 |
| V-04 | DR2-B4 matching reports hiding failure; also DR2-SF1 | (a) An expected inventory of node IDs, cases and subcases is reviewed before execution. **Actual results are reconciled exactly against it**, not only against another run. (b) Collection and the process complete normally with the expected status. (c) The positive control and the independent teardown observation are recorded even when a target fails. (d) The actual operation, status and cause are recorded for each target. (e) Setup, collection and teardown errors are rejected everywhere. Explicitly tracked existing non-target assertion failures are kept distinct from errors. (f) The combined suite has clean final outcomes (§1). (g) Z0's capture is protected and independent of the subject, with protected actual records for every credited run. (h) From SF1: multi-fault rows get stable subcase IDs, and every subcase appears in the record. A-23 has one subcase per detection case. Each DF case's fault and expected observation, observer defects included, is fixed at test review. B-20 keeps its RC run and also gets an ST check of the one-helper structure. B-21 checks both the discovery setting and the preserved default exclusions | §1, §2, §5, §6. Every RG, DF, CF, RC (A-01 to A-03, A-23, A-24, B-17, B-20), SN and WS result (C-11 and every WS half), and the combined run | Q: ST GO on §5 as revised by 8.2. SN cases, each rejected for its own reason: a missing, extra and duplicate node; an error; a skip; a collection error; a teardown error; a missing control; a non-zero outer exit. R: each credited run's protected record reconciled with its reviewed inventory |
| V-05 | DR2-B5 closure on half the evidence | (a) The closure predicate and the event rule of 8.2.1 and 8.2.2. (b) Paired SN results come before WS wherever both are listed. (c) A frozen failing case comes before any correction of defective evidence logic. (d) DZ as in 8.2.1. (e) No disposition supplies missing combined evidence | Every obligation's closure. Every component GO. The combined acceptance | Q: ST GO on 8.2.1 and 8.2.2. R: each obligation's credited stage chain in the outcome log, at its component GO |
| V-06 | DR2-B6 runner false success (component A) | (a) Every operational fault gives a failed verdict and record, even when absence is confirmed: kill, reap and wait faults (A-06), and removal and query faults (A-07). (b) Independent attempts are bounded and survive interruption (A-08). (c) Freezing and stopping on uncertainty are tested separately (A-09). (d) The protected build mapping produced by the reviewed build (A-10 to A-12, A-14) is linked to the running container's full image ID, observed independently of the runner (A-13, A-15). That includes a mismatched-ID case with plausible labels. (e) An extra image variable is handled with exact startup keys and values (A-16). (f) A changed brief selection and a genuine absence are exercised through both public paths (A-17, A-18) | A-06 to A-18. C-17 | Q: ST GO on these conditions (8.3). R: each relevant cycle's test review confirms them; each destination's stages under its method (RG or CF). C-17: SN then WS |
| V-07 | DR2-B7 B and C observations lost | (a) B-06 gives separate results for the capability and device checks. (b) Each of these is observed separately: the policy edit's specific permission error and an actual successful writable reversal (B-10); both sleepers alive, then absent (B-11); the late writer's full operation set (B-12); the exact sole failing diagnostic before the approved rule change (B-13, B-15). (c) W4 needs route-specific errors, and a **real** successful launcher rootless control on the workstation (C-10 to C-12). (d) W5 needs the exact, separate status, stdout, stderr and requested identity for both targets through each supported tool, in the replica and in production, kept separate. A retained identity alone is not enough. Absence is explicitly verified. Extra output, failed discovery and incomplete positives are rejected (C-13, C-14, plan §9 W5). (e) The source and UID are bound independently of the producer, including wrong-source and wrong-run cases as well as wrong UID and revision, for synthetic **and** real capture (C-01 to C-03). Replica evidence never substitutes for production evidence | B-06, B-10 to B-13, B-15. C-01 to C-03, C-10 to C-14. §3 routing. Plan §9 W4 and W5 | Q: ST GO on these conditions (8.3). R: each relevant cycle's test review confirms them. By destination: B rows are DF or CF. C-02, C-03 and C-12 are SN. C-01, C-10, C-13 and C-14 are SN then WS. C-11 is WS |

DR2-NIT1 (the §1 pointer) is fixed in §1, under ST at the next component GO.

**Section 6 is unchanged.** Every source finding from R1, R2 and DR keeps its §6 destinations. The V obligations add conditions to those destinations and move none.

**Not changed by this disposition:**
- the parent's blocked status and exhausted budget;
- the briefs' status;
- the component order;
- roles: Claude codes, Codex reviews;
- containment: no agent runs repository code until 0A.R passes.
