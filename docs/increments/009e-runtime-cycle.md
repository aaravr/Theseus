---
status: proposed
coder:
reviewer:
round: 1
---
# 009e · Runtime cycle: ports, fake adapters, durable assignment and outcome handling (uncredited)

**Authority:** Z0, 2026-12-28, item 7: "Prepare the smallest possible runtime increment: explicit ports, fake adapters, durable assignment and outcome handling, and the application-level execution cycle." Item 4 also places RT-3 at "the appropriate runtime configuration construction and validation boundary".

**Status:** proposed. Roles, review dimensions and the start of any review await Z0. The operator suggests that Codex codes (by rotation, since Claude coded 009d) and Claude reviews, for correctness, security and craftsmanship. That is elevated risk, because the increment holds write-ahead ordering and the configuration integrity binding.

**Base:** `feature/009d-application-coordinator` at `cb28225`. The 009-R2 remediations are integrated here once they are accepted, before implementation starts.

**Standing rules and boundary (Z0, item 8):**
- **No live provider execution, no unattended dispatch and no publication.** There is no subprocess, network, real filesystem, git or credential access.
- **The only adapters are fakes:** in-memory and scripted.
- **No real persistence adapter** until the execution boundary and its controls are approved.
- No agent executes code or tests. 0A.R stays the critical path to executable verification.
- This is part of the deterministic governance kernel. It adds no Supervisor Agent and no agent roles.

## Goal

Provide one application-level cycle, `AdvanceIncrement`, behind explicit ports, that:
1. reads the durable log;
2. asks `next_step` (009d) what happens next;
3. **durably records the `Assigned` event before running anything** (write-ahead);
4. runs the assignment through a runner port;
5. **durably records its `Outcome`**.

It also needs:
- **Restart recovery:** after an interruption, recovery is deterministic and fails closed.
- **One runtime configuration boundary (RT-3):** external configuration data becomes a `CoordinatorConfig` at exactly one place, and is bound to the ledger.

## Ports (application ring, `typing.Protocol`, no implementation logic)

| Port | Operations | Contract |
|---|---|---|
| `LedgerStore` | `read() -> tuple[Record, ...]`; `append(expected: AnchorOk, record: Record) -> AnchorOk \| StoreConflict` | `append` succeeds only when the stored log's length and head equal `expected`, which is optimistic concurrency. A successful append is durable before it returns. It never rewrites or removes records. |
| `AssignmentRunner` | `run(event: Assigned) -> RunResult(exit_class, verdict)` | Runs one assignment to completion and returns a ledger exit class. It never raises for provider failures. The cycle maps any exception to `crash`. |
| `Clock` | `now() -> datetime` | Returns exact UTC datetimes. If `now` is earlier than the ledger's `last_at`, the cycle returns `Halted(clock_regression)`. It never clamps or moves time backwards (see decision 4). |
| `ControlSource` | `policy_controls() -> tuple[object, ...]`; `routing_controls() -> tuple[object, ...]` | Z0's pause, resume, grant, return and quarantine inputs, as exact tuples |

**Fake adapters** live in `drafts/assurance/adapters/fakes.py` (adapter ring):
- `InMemoryLedgerStore`, which honours the append contract, including conflicts;
- `ScriptedRunner`, which returns results from a literal script, can raise on command, and records every call;
- `FixedClock` / `SteppingClock`;
- `StaticControls`.

## The cycle (`drafts/assurance/application/cycle.py`)

`AdvanceIncrement(store, runner, clock, controls, config).run_once() -> CycleResult`:

1. `log = store.read()`. Configuration binding: the log's `Started.config_digest` must equal `digest(config)` (below). Otherwise `Halted(config_mismatch)`. **This digest binding is the integrity control.** A frozen Python object is not treated as a security boundary.
2. **Routing history from the durable log.** Each decoded `Outcome` with exit class `quota` or `auth` becomes `CooldownStarted(provider, outcome.at)`. It is merged in time order with `controls.routing_controls()`. This mapping is the "ingestion" that 009c left to the caller. It is defined once, here.
3. **Recovery.** If `facts.open_assignment` is set when a cycle starts, a previous cycle was interrupted between write-ahead and outcome. In a single-process cycle nothing can still be running, so the cycle appends `Outcome(now, open.assignment, open.provider, "crash", None)`. That is the 009b `attempt` charge. It never re-runs the assignment and never infers success.
4. `result = next_step(log, controls.policy_controls(), history, config, now)`. A `Hold` gives `CycleResult.Held(reason)`.
5. For `Proposed(event)`: `store.append(anchor, record_of(event))`. On `StoreConflict` the result is `Halted(store_conflict)`, and nothing runs.
6. `run = runner.run(event)`. An exception gives `crash`. Then `store.append` of `Outcome(clock.now(), …)`. A conflict at this point gives `Halted(store_conflict)`, and the open assignment is recovered by the next cycle.
7. The return value is `CycleResult.Ran(event, outcome)`.

**Records are built only through `ledger.append`,** applied to the read log, so ledger validation is never duplicated. The store receives the record that `append` produced.

**One cycle runs at most one assignment.** There is no loop and no scheduler. Repeated calls are the caller's business, and unattended dispatch is not part of this increment.

## RT-3 · Runtime configuration boundary (`drafts/assurance/application/config.py`)

`load_config(raw: Mapping[str, object]) -> CoordinatorConfig | ConfigError` is the **only** place where external configuration data becomes typed configuration.
- It checks the external shapes exactly: keys present, `int`, `str`, `tuple`/`list` of `str`, and ISO-8601 durations of a fixed form.
- It builds the configuration **only** through `PolicyConfig`, `RoutingConfig` and `CoordinatorConfig`, whose constructors keep all domain validation. It maps their `ValueError`/`TypeError` to `ConfigError`.
- It adds **no domain rule**.

`digest(config) -> str` is the SHA-256 of a canonical, fixed-key encoding of the typed values, bound into `Started.config_digest`. `start(store, config, increment, clock)` appends `Started` with that digest, and only to an empty log.

**What RT-3 claims, and what it doesn't:**
- **It claims** that every configuration a cycle uses was built through the constructors at one boundary, and that it matches what the ledger recorded at start. Any later mutation or substitution makes the digest differ, and the cycle halts.
- **It doesn't claim** that a frozen object can't be mutated in-process. The digest check is what detects that.

## Acceptance tests (written first; static review only)

| Test | Positive control | Denial |
|---|---|---|
| E1 lifecycle with fakes | `start`, then cycles: coder `ok` → reviewer `GO` → `Held(Done)`. The store holds the exact literal event sequence. | A runner that is never called for a held cycle. The call log is literal. |
| E2 write-ahead | `Assigned` is in the store before `runner.run` is called; the runner's call records the store length it saw | A store that conflicts on the first append → `Halted(store_conflict)` and no runner call |
| E3 recovery | A log ending in an open `Assigned` → the next cycle appends `crash` for it, then proceeds per policy (retry `Launch`, attempt charged) | It never re-runs that assignment and never records `ok` |
| E4 runner failure | The runner raises → `Outcome(crash)` is recorded | A conflict on the outcome append → `Halted`, and recovery happens on the next cycle (E3) |
| E5 cooldown ingestion | Coder `quota` from `alpha` at `T` → the next cycle routes `beta`, and at `T + cooldown` routes `alpha` | A routing return control before the cooldown restores `alpha` early. No cooldown is derived from `timeout`. |
| E6 config binding (RT-3) | `load_config` of a literal mapping → an exact `CoordinatorConfig`, and its digest is a literal | A changed roster or bound after start → `Halted(config_mismatch)`. Bad shapes → `ConfigError`, and constructor errors are mapped, not reimplemented. |
| E7 controls | A Z0 pause from `ControlSource` → `Held(Wait(z0_pause))` with no append and no run | Non-tuple controls from a fake source → `TypeError` (from 009d or 009b), and nothing is appended |
| E8 boundaries | An AST probe: application imports only components and `typing`; adapters import only the application's ports and components | It flags `subprocess`, `os`, `socket`, `pathlib` I/O in production, `open(`, provider SDKs, `theseus.coordinator`, and any network or git module |

## Out of scope

- Real file or database stores, real provider runners, CLI and entry point, scheduling and loops, publication, the Supervisor Agent, and multi-agent roles.
- Changes to components, apart from integrating the accepted 009-R2.

## Decisions for Z0 before implementation

1. Roles and dimensions. The suggestion is Codex codes, Claude reviews, for correctness, security and craftsmanship.
2. Whether a durable **real** store adapter belongs in this increment (needing filesystem I/O, and so an execution-boundary approval) or a later one. The suggestion is a later one: fakes only now.
3. The recovery rule in step 3: crash for an interrupted assignment. It is a policy-relevant choice, and the alternative is to hold for Z0.
4. The `Clock` rule when `now < last_at`. The suggestion is `Halted(clock_regression)`, with no clamping.
