---
status: brief-review
coder: codex
reviewer: claude
round: 1
---
# 009e · Runtime cycle: ports, fake adapters, durable assignment and outcome handling (uncredited)

**Authority:**
- **Z0, 2026-12-28, item 7:** "Prepare the smallest possible runtime increment: explicit ports, fake adapters, durable assignment and outcome handling, and the application-level execution cycle." Item 4 places RT-3 at "the appropriate runtime configuration construction and validation boundary".
- **Z0, 2026-12-29, item 4** (`docs/reviews/009e-approval-z0.md`): the four decisions are approved, with refinements, and the brief goes to independent static review. **Implementation is not authorised yet.**

**Roles:**
- **Coder:** Codex.
- **Reviewer:** Claude, in fresh Goldfish sessions, for **correctness, craftsmanship and security**. The risk is elevated: write-ahead ordering, the recovery rule and the configuration integrity binding.
- **Bounded policy:** at most two rounds with one repair, for the brief and for the code alike. A second CHANGES escalates to Z0.

**Base:** `feature/009e-runtime-cycle` has taken the integrated remediation, merge `b992627`, through `06dcba6` (merge `27312ed`). It has also taken the 009d bounded confirmation over `b992627` (GO, `cd631b3`) and the PO-2 brief (`df67960`, which leaves the components unchanged). The pinned component revisions are:

| Component | Revision | sha256 |
|---|---|---|
| `ledger/ledger.py` | `959c8b8` | `2ba80f17813e69a51ef22786a7ec3cb08b5b89fbd71addb54286d5e7d907497a` |
| `policy/policy.py` | `6f4668e` | `87314d0cfee3d0218e1033d3d799b3ae68b9d408ec125ed49b17d35cce1d0c17` |
| `routing/routing.py` | `ad800e1` | `a022e413ee29864b7c265e260183b09c26a17387f58dd03b7225d0d71601197c` |
| `application/coordinator.py` | `0345af3` | `a2734b099cb0f46293bb3dbf1a22f045ef5fcafc1596ac19d89554362afb6db6` |

- **Later accepted prerequisites:** any accepted prerequisite change that lands later is merged in before implementation starts. One example is PO-2, if it is approved and accepted, which would change `ledger.py`.
- **Defective revision:** `b61749e` is a defective intermediate revision. It is never a base.

**Standing rules and boundary (Z0):**
- **No live provider execution, no unattended dispatch and no publication.** There is no subprocess, network, real filesystem, git or credential access.
- **The only adapters are fakes:** in-memory and scripted.
- **No real persistence adapter.** This increment defines the persistence contract it needs (§ Persistence contract) and does not implement a real adapter.
- No agent executes code or tests. 0A.R stays the critical path to executable verification.
- This is part of the deterministic governance kernel. It adds no Supervisor Agent and no agent roles.
- **No component changes.** The coordinator's redundant `controls` check stays as it is.

## Goal

Provide one application-level cycle, `AdvanceIncrement`, behind explicit ports, that:
1. reads the durable log under an exclusive writer lease;
2. asks `next_step` (009d) what happens next;
3. **durably records the `Assigned` event before running anything** (write-ahead);
4. runs the assignment through a runner port;
5. **durably records its `Outcome`**.

It also needs:
- **Idempotent recovery** of abandoned assignments.
- **One runtime configuration boundary (RT-3).**

## Ports (application ring, `typing.Protocol`, no implementation logic)

| Port | Operations | Contract |
|---|---|---|
| `LedgerStore` | `acquire() -> Lease \| Busy`; `read(lease) -> tuple[Record, ...]`; `append(lease, expected: AnchorOk, record: Record) -> AnchorOk \| StoreConflict`; `release(lease) -> None` | See § Persistence contract |
| `AssignmentRunner` | `run(event: Assigned) -> RunResult(exit_class, verdict)` | Runs one assignment to completion and returns a ledger exit class. It never raises for provider failures. The cycle maps any exception to `crash`. |
| `Clock` | `now() -> datetime` | Returns exact UTC datetimes. The cycle checks every reading (§ Clock rule). |
| `ControlSource` | `policy_controls() -> tuple[object, ...]`; `routing_controls() -> tuple[object, ...]` | Z0's pause, resume, grant, return and quarantine inputs, as exact tuples |

**Fake adapters** live in `drafts/assurance/adapters/fakes.py` (adapter ring):
- `InMemoryLedgerStore`. It honours the whole persistence contract, including leases, fencing and conflicts, and has a test hook, `expire(lease)`, that models lease loss.
- `ScriptedRunner`, which returns results from a literal script, can raise on command, and records every call.
- `FixedClock` / `SteppingClock` (which can step backwards on command).
- `StaticControls`.

## Persistence contract (defined now; a real adapter belongs to a later, separately approved increment)

A conforming `LedgerStore` must guarantee all of the following. The fake implements them in memory. A real adapter must be shown to meet them before it is admitted.

1. **Append-only.** No operation rewrites, reorders or removes a stored record.
2. **Atomic, durable append.** A successful `append` is durable before it returns. A failed or interrupted append leaves no partial record visible to any `read`.
3. **Optimistic concurrency.** `append` succeeds only if the stored log's length and head digest equal `expected`. Otherwise it returns `StoreConflict` and stores nothing.
4. **Exclusive writer lease with fencing.**
   - At most one lease is valid per increment at any time.
   - Each lease carries a strictly increasing epoch.
   - `append` with a lease that isn't current returns `StoreConflict`. This holds even when `expected` matches, so a revived stale holder can't write.
   - `acquire` returns `Busy` while another lease is valid.
5. **Faithful read.** `read` returns exactly the bytes appended, in order.
6. **No ambient authority.** The port exposes no path, handle or credential to the application ring.

Residual risks are recorded, not solved here:
- With a real runner, a stale holder could still be running a side-effecting assignment after it loses the lease. Fencing stops it from recording, but not from acting.
- The execution-boundary increment must make lease loss stop the runner, or must establish that the runner is side-effect free.

## Recovery: abandoned versus actively owned

An open assignment (`facts.open_assignment` set) is **actively owned** while the lease under which its `Assigned` was appended is still valid. It is **abandoned** only if both of these hold:
1. the current cycle holds a valid lease from a successful `acquire`;
2. that lease is not the one under which the open assignment was appended.

Contract item 4 means the earlier lease has been released or has expired, so no one who holds a valid lease can be running it. A cycle that gets `Busy` does nothing and returns `Held(busy)`. It never recovers.

For an abandoned assignment, the cycle appends `Outcome(now, open.assignment, open.provider, "crash", None)`, charging one 009b attempt, and then proceeds. It never re-runs the assignment and never infers success.

**Idempotency** follows from computing recovery only from the durable log:
- Once the `crash` outcome is stored, the assignment is no longer open. Every later cycle sees nothing to recover, so the charge is made exactly once.
- A conflicting or fenced recovery append stores nothing and gives `Halted(store_conflict)`. The next cycle re-reads and decides again.
- Two cycles can't both recover, because only one holds the lease, and the CAS on `expected` serialises appends anyway.

## Clock rule

Every reading of `clock.now()` is checked before it is used. If it is earlier than the latest durable instant (`facts.last_at`, or the instant of the event this cycle has just appended), the cycle returns `Halted(clock_regression)` and appends nothing further. It never clamps, substitutes or normalises time. It checks only exact aware UTC datetimes. Any other value also gives `Halted(clock_regression)`, before it reaches a component.

## The cycle (`drafts/assurance/application/cycle.py`)

`AdvanceIncrement(store, runner, clock, controls, config).run_once() -> CycleResult`:

0. `lease = store.acquire()`. `Busy` gives `Held(busy)`. The lease is released in every return path.
1. `log = store.read(lease)`. **Configuration binding:** the log's `Started.config_digest` must equal `digest(config)` (§ RT-3). Otherwise `Halted(config_mismatch)`.
   - **This digest binding is the integrity control.** A frozen Python object is not treated as a security boundary.
   - An empty log gives `Halted(not_started)`.
2. `now = clock.now()`, checked by the clock rule.
3. **Routing history from the durable log.** Each decoded `Outcome` with exit class `quota` or `auth` becomes `CooldownStarted(provider, outcome.at)`. It is merged in time order with `controls.routing_controls()`. This is defined once, here.
4. **Recovery** of an abandoned assignment, as above. After it, the cycle re-reads the log.
5. `result = next_step(log, controls.policy_controls(), history, config, now)`. A `Hold` gives `Held(reason)`.
6. For `Proposed(event)`: `store.append(lease, anchor, record_of(event))`. `StoreConflict` gives `Halted(store_conflict)`, and nothing runs.
7. `run = runner.run(event)`. An exception gives `crash`. Then `at = clock.now()`, checked by the clock rule, then `store.append` of `Outcome(at, …)`.
   - A conflict here gives `Halted(store_conflict)`.
   - A regression here gives `Halted(clock_regression)`.
   - In both cases the assignment stays open. It becomes abandoned once this lease ends, and a later cycle recovers it.
8. The return value is `Ran(event, outcome)`.

**Records are built only through `ledger.append`,** applied to the read log, so ledger validation is never duplicated.

**One cycle runs at most one assignment.** There is no loop and no scheduler, and unattended dispatch is out of scope.

## RT-3 · Runtime configuration boundary (`drafts/assurance/application/config.py`)

`load_config(raw: Mapping[str, object]) -> CoordinatorConfig | ConfigError` is the **only** place where external configuration data becomes typed configuration.
- It checks the external shapes exactly: keys present, exact `int`/`str`, and a `list` of `str` copied once into a tuple, with the boundary taking a single snapshot (FP-001). Durations take one fixed ISO-8601 form.
- It builds the configuration **only** through `PolicyConfig`, `RoutingConfig` and `CoordinatorConfig`, whose constructors keep all domain validation. It maps their `ValueError`/`TypeError` to `ConfigError`.
- It adds **no domain rule**.

`digest(config) -> str` is the SHA-256 of a canonical, fixed-key encoding of the typed values, bound into `Started.config_digest`. `start(store, config, increment, clock)` appends `Started` with that digest, under a lease, and only to an empty log.

**What RT-3 claims, and what it doesn't:**
- **It claims** that every configuration a cycle uses was built through the constructors at one boundary, and that it matches what the ledger recorded at start. Any substitution or in-process mutation makes the digest differ, and the cycle halts.
- **It doesn't claim** that a frozen object can't be mutated, or that the boundary protects against code running in the same process.
- RT-3 stays an open obligation until 009e is accepted.

## Acceptance tests (written first; static review only)

| Test | Positive control | Denial |
|---|---|---|
| E1 lifecycle with fakes | `start`, then cycles: coder `ok` → reviewer `GO` → `Held(Done)`. The store holds the exact literal event sequence. | A runner that is never called for a held cycle. The call log is literal. |
| E2 write-ahead | `Assigned` is in the store before `runner.run` is called; the runner's call records the store length it saw | A store that conflicts on the first append → `Halted(store_conflict)` and no runner call |
| E3 recovery | A log ending in an open `Assigned` from an expired lease → the next cycle appends `crash` once, then proceeds per policy (attempt charged) | It never re-runs that assignment and never records `ok` |
| E4 runner failure | The runner raises → `Outcome(crash)` | A conflict on the outcome append → `Halted`, and E3 recovery on a later cycle |
| E5 cooldown ingestion | Coder `quota` from `alpha` at `T` → the next cycle routes `beta`, and at `T + cooldown` routes `alpha` | A return control before the cooldown restores `alpha` early. No cooldown is derived from `timeout`. |
| E6 config binding (RT-3) | `load_config` of a literal mapping → an exact `CoordinatorConfig`, and its digest is a literal | A changed roster or bound after start → `Halted(config_mismatch)`. Bad shapes → `ConfigError`, and constructor errors are mapped, not reimplemented. |
| E7 controls | A Z0 pause from `ControlSource` → `Held(Wait(z0_pause))` with no append and no run | Non-tuple controls from a fake source → `TypeError`, and nothing is appended |
| E8 boundaries | An AST probe: application imports only components and `typing`; adapters import only the application's ports and components | It flags `subprocess`, `os`, `socket`, `pathlib` I/O, `open(`, provider SDKs, `theseus.coordinator`, and any network or git module |
| E9 ownership and idempotency | A cycle holding a valid lease over an open assignment written under that same lease does not recover it. Two successive recovering cycles store exactly one `crash`. | `Busy` → `Held(busy)` with no read-modify and no append. A stale (expired) lease's append → `StoreConflict`, even with a matching `expected`. |
| E10 clock regression | A clock equal to `last_at` proceeds | A clock before `last_at` at step 2, or before `Assigned.at` at step 7 → `Halted(clock_regression)` with nothing further appended. A naive or non-datetime reading → the same. |

## Out of scope

- Real file or database stores, real provider runners, CLI and entry point, scheduling and loops, publication, the Supervisor Agent, and multi-agent roles.
- Component changes, including removal of the 009d redundant check.
- PO-2 and CO-4.

## Z0 decisions (2026-12-29), incorporated

1. **Roles:** Codex implements. Claude reviews correctness, craftsmanship and security.
2. **Real store adapter:** deferred. The persistence contract is defined above.
3. **Recovery:** an abandoned open assignment records a crash. The recovery is idempotent and the abandonment conditions are explicit.
4. **Clock:** a regression gives `Halted(clock_regression)`, with no clamping or normalisation.
