---
status: escalated-brief-round2-changes
coder: codex
reviewer: claude
round: 2
---
# 009e · Runtime cycle: ports, fake adapters, durable assignment and outcome handling (uncredited)

**Authority:** Z0, 2026-12-28, items 7 and 8, and Z0, 2026-12-29, items 4 and 6. Both are quoted verbatim in `docs/reviews/009e-approval-z0.md`. **Implementation is not authorised yet.**

**Roles:**
- **Coder:** Codex.
- **Reviewer:** Claude, in fresh Goldfish sessions, for correctness, craftsmanship and security. The risk is elevated.
- **Brief review:** Codex.
- **Bounded policy:** at most two rounds with one repair. A second CHANGES escalates to Z0.

**Round 2.** This revision is the single brief repair after round 1 returned CHANGES on all three dimensions (`docs/reviews/009e-brief-round1-codex-*.md`). § Repair map lists where each finding is addressed.

**Base:** this branch has taken merge `b992627` (via `27312ed`) and the 009d confirmation `cd631b3` (via `42f4619`). The pinned component revisions are:

| Component | Revision | sha256 |
|---|---|---|
| `ledger/ledger.py` | `959c8b8` | `2ba80f17813e69a51ef22786a7ec3cb08b5b89fbd71addb54286d5e7d907497a` |
| `policy/policy.py` | `6f4668e` | `87314d0cfee3d0218e1033d3d799b3ae68b9d408ec125ed49b17d35cce1d0c17` |
| `routing/routing.py` | `ad800e1` | `a022e413ee29864b7c265e260183b09c26a17387f58dd03b7225d0d71601197c` |
| `application/coordinator.py` | `0345af3` | `a2734b099cb0f46293bb3dbf1a22f045ef5fcafc1596ac19d89554362afb6db6` |

- **Later accepted prerequisites:** any accepted prerequisite change that lands later is merged in before implementation starts. PO-2 is one example, if approved and accepted. `b61749e` is never a base.

**Boundary (Z0):**
- **No live provider execution, no unattended dispatch and no publication.**
- **No real I/O of any kind:** subprocess, network, filesystem, git or credentials.
- **Fakes only:** no real persistence adapter.
- **No component changes:** the 009d redundant `controls` check stays as it is.
- **Trust assumption:** the application runs in a trusted process. Nothing here defends against arbitrary in-process code.

## Files and rings

| File | Ring | Holds |
|---|---|---|
| `drafts/assurance/application/ports.py` | ports | The four `Protocol`s and their shared boundary values: `Lease`, `Busy`, `StoreConflict`, `RunResult` |
| `drafts/assurance/application/config.py` | application | `load_config`, `digest`, `ConfigError` (RT-3) |
| `drafts/assurance/application/cycle.py` | application | `start`, `AdvanceIncrement`, the result types and their private helpers |
| `drafts/assurance/adapters/fakes.py` | adapter | `InMemoryLedgerStore`, `ScriptedRunner`, `SteppingClock`, `StaticControls` |
| `drafts/assurance/application/tests/test_cycle.py` | tests | E1–E10 |

**Import allowlist** (E8 probes the four new production files only; the coordinator keeps its own C7):

| File | May import |
|---|---|
| `ports.py` | `typing`, `dataclasses`, `datetime`, and the ledger and routing component modules |
| `config.py` | `typing`, `dataclasses`, `datetime`, `hashlib`, `json`, `policy`, `routing`, `application.coordinator` |
| `cycle.py` | `typing`, `dataclasses`, `datetime`, `enum`, the four components, `application.ports`, `application.config` |
| `fakes.py` | `typing`, `dataclasses`, `datetime`, `application.ports`, `ledger` |

Anything else is a finding. That includes `subprocess`, `os`, `sys`, `socket`, `pathlib`, `io`, `open`, `shutil`, `importlib`, any network, http or git module, any provider SDK, and `theseus.coordinator`. `json` is used only for `dumps` of in-memory values.

## Ports (`ports.py`)

`Lease(epoch: int)` is frozen. `Busy()` and `StoreConflict()` are frozen markers. `RunResult(exit_class: str, verdict: str | None)` is frozen.

| Port | Operations |
|---|---|
| `LedgerStore` | `acquire() -> Lease \| Busy`; `read(lease) -> tuple[Record, ...]`; `append(lease, expected: AnchorOk, record: Record) -> AnchorOk \| StoreConflict`; `release(lease) -> None` |
| `AssignmentRunner` | `run(event: Assigned) -> RunResult`. **Contract:** it never raises for provider or execution failure. Translating such failures into an exit class is the adapter's job, at the adapter boundary. An exception from `run` is a programming error. It propagates (§ Failure contract). |
| `Clock` | `now() -> datetime` |
| `ControlSource` | `policy_controls() -> tuple[object, ...]`; `routing_controls() -> tuple[object, ...]` |

## Persistence contract (defined now; a real adapter needs its own approved increment)

A conforming `LedgerStore`, including the fake, guarantees all of the following.

1. **Append-only.** Nothing rewrites, reorders or removes a stored record.
2. **Fresh, exclusive leases.**
   - `acquire` returns `Busy` while another lease is valid.
   - Otherwise it grants a **new** lease, with an epoch strictly greater than any epoch it has ever granted for this store.
   - A lease becomes invalid, irrevocably, when it is released or expires.
3. **A single atomic commit point.** `append(lease, expected, record)` is one indivisible operation relative to `acquire`, expiry, `release` and other appends. It stores `record` **only if** all three hold together at that point:
   - `lease` is the current valid lease;
   - the stored length and head equal `expected`;
   - `record.seq` and `record.prev` extend that head.

   It then returns the new `AnchorOk(length + 1, record.digest)`, and the record is durable before the return. In every other case it returns `StoreConflict`, stores nothing, and leaves no partial record visible to any reader.
4. **Owner-conditional release.** `release(lease)` invalidates `lease` only if it is the current lease. Releasing a stale lease changes nothing, and so can never invalidate a successor.
5. **Faithful read.** `read(lease)` returns a new exact tuple of the complete stored `Record`s in order, with their `seq`, `prev`, `payload` bytes and `digest` exactly as appended. A stale lease's read returns the store's current content too; reads are not fenced. The application ring never sees a path, handle or credential.

**Fake test hooks** (adapter ring only):
- `expire(lease)` models lease loss.
- `conflict_next()` makes the next append return `StoreConflict`.

**Residual risk.** With a real runner, a holder whose lease expired during `run` may still be acting. Contract item 3 stops it from *recording* anything, but nothing here stops it from *acting*. The execution-boundary increment must make lease loss stop the runner, or must show the runner has no side effects.

## Ownership and recovery

- **Ownership inference.** By contract item 2, every lease a cycle acquires is fresh. Any `Assigned` already in the log at the cycle's first read was therefore appended under an earlier lease, which is no longer valid. No valid holder can be running it, so an open assignment found at the first read is **abandoned**.
- **Active ownership.** An assignment is **actively owned** only by the cycle that appended it, under that cycle's own lease, during that same `run_once`. Any other cycle attempting to start meanwhile gets `Busy`, and it does nothing.
- **No extra metadata.** No lease identity is stored in the ledger, and none is needed.
- **Recovery.** For an abandoned assignment, the cycle appends `Outcome(now, open.assignment, open.provider, "crash", None)`, built and persisted through § Write procedure. That charges one 009b attempt. It never re-runs the assignment and never infers success.
- **Idempotency.** Recovery is decided only from the durable log read under a fresh lease.
  - Once the crash is stored, the assignment is closed, and no later cycle recovers it again.
  - A recovery append that returns `StoreConflict` stores nothing and gives `Halted(store_conflict)`. A later cycle decides again from what is durable.
- **Ordering under pause.** Recovery records a fact about the past: an abandoned assignment receives a recorded crash, as Z0 decided. It is **not** dispatch. It therefore happens even while Z0's pause holds dispatch. The pause still prevents any new `Assigned` and any `run`.

## Clock rule

`_valid_now(x)` is exactly the routing predicate (`routing.py:155–160`), and it is the stricter of the two components' predicates:

```
type(x) is datetime and x.tzinfo is timezone.utc and 2000 <= x.year <= 9999
```

- The type is checked first, before any timezone behaviour or comparison.
- A reading **regresses** if it fails `_valid_now`, or if it is earlier than the latest durable instant (`facts.last_at` of the current local log). Equal is allowed.
- A regressing reading gives `Halted(clock_regression)` (`StartHalted(clock_regression)` in `start`), and nothing more is appended.
- **The clock is never clamped, substituted or normalised.**
- The rule applies to every reading: in `start`, at cycle entry (also used for recovery), and before the outcome.

## Configuration boundary (RT-3, `config.py`)

**External schema.** `load_config(raw: object) -> CoordinatorConfig | ConfigError` requires:
- `type(raw) is dict`, with **exactly** the keys `attempt_bound`, `failover_bound`, `roster` and `cooldown_seconds`, no more and no fewer;
- each bound and `cooldown_seconds` to be an exact `int`;
- `roster` to be an exact `list` whose items are exact `str`.

All exact-type checks happen before any traversal, so subclasses of `dict`, `list`, `int` or `str` are refused. `roster` is copied **once** into a tuple, after its container check and before its items are checked, and only that tuple is used from then on. No other parsing or normalisation happens. Any shape failure gives `ConfigError(field)`.

**Construction** goes only through `PolicyConfig(attempt_bound, failover_bound)`, `RoutingConfig(roster, timedelta(seconds=cooldown_seconds))` and `CoordinatorConfig(policy, routing)`. Their `ValueError`/`TypeError` becomes `ConfigError(field)`. No domain rule is added here.

**Digest.** `digest(config: CoordinatorConfig) -> str` raises `TypeError` unless the config is an exact `CoordinatorConfig`. It returns the lowercase hex SHA-256 of these UTF-8 bytes:

```
json.dumps({"attempt_bound": A, "cooldown_microseconds": C, "failover_bound": F, "roster": [..]},
           sort_keys=True, separators=(",", ":"), ensure_ascii=True)
```

- `C` is the exact integer `(days * 86400 + seconds) * 1_000_000 + microseconds` of the cooldown, so nothing is lost.
- `roster` keeps roster order.
- **Literal vector, for E6:** `A=2, F=2, roster=("alpha","beta","gamma")`, a cooldown of 3600 s, gives the bytes `{"attempt_bound":2,"cooldown_microseconds":3600000000,"failover_bound":2,"roster":["alpha","beta","gamma"]}` and the digest `54df53ed7584296bf86f085927db8a2e99d93944a0df97fdb780e9e84d12f518`.
  - The operator computed this with standard-library `hashlib` over the literal bytes, outside the repository. The bytes can be checked statically. The hash is confirmed only by executable verification.

**What the binding claims, and what it doesn't.**
- **It claims:** at each binding check, the encoded values of the configuration about to be used equal those recorded in `Started` at start.
- **It doesn't claim:**
  - that the configuration was constructed honestly before `start`;
  - that frozen objects are immutable;
  - protection against code in the same process changing the config between the check and its use.
- To keep that last window empty, **no port is called between the final binding check and `next_step`**, and the config isn't used after `next_step`.
- RT-3 stays an open obligation until 009e is accepted.

## Write procedure (the only way the cycle writes)

`_persist(store, lease, log, anchor, event) -> (log', anchor', facts') | Halted`:

1. `extended = ledger.append(log, event)`. A `ledger.Rejected` gives `Halted(ledger_rejected, reason)`, and nothing is stored. Ledger validation is never duplicated.
2. Otherwise `(log', facts') = extended`, and `record = log'[-1]`.
3. `store.append(lease, anchor, record)`. `StoreConflict` gives `Halted(store_conflict)`, and the local state is discarded. On success the result is `(log', anchor', facts')`, which is the basis for any next write in the same cycle.

**The initial state** comes from `log = store.read(lease)`:
- **FP-001:** `type(log) is tuple` is checked first, before anything inspects it. Otherwise the cycle raises `TypeError`.
- `ledger.verify_internal(log)` gives `IntegrityOk(length, head)`, so `anchor = AnchorOk(length, head)`. An `IntegrityError` gives `Halted(integrity)`.
- `facts = ledger.fold(log)`. A `LedgerRejection` gives `Halted(integrity)`.
- The **same** tuple object is passed to `verify_internal`, `fold`, `append` and `next_step`. The ledger checks each record's exact shape.

## Results

- `StartResult = StartOk(anchor) | StartHalted(reason)`, where `reason` is one of `busy`, `not_empty`, `clock_regression`, `store_conflict` or `ledger_rejected`.
- `CycleResult` is one of:
  - `Ran(assigned, outcome, recovered)`;
  - `Held(reason, recovered)`, where `reason` is the 009d `Hold.reason`;
  - `BusyResult()`;
  - `Halted(reason, detail)`.
- `recovered` is the stored crash `Outcome`, or `None`.
- `HaltReason` is one of `not_started`, `config_mismatch`, `clock_regression`, `store_conflict`, `ledger_rejected` or `integrity`. `detail` carries the ledger `Rejection` or `None`.
- `Ran` is returned **only** after the outcome append was acknowledged.

## `start(store, config, increment, clock) -> StartResult`

1. `acquire`. `Busy` gives `StartHalted(busy)`.
2. `read` with the FP-001 check. A non-empty log gives `not_empty`.
3. `now`, checked by the clock rule.
4. `_persist` of `Started(now, increment, digest(config))` against `AnchorOk(0, GENESIS)`.
5. `release`.

`config` must be an exact `CoordinatorConfig`, and `digest` enforces that. Constructor-only provenance follows, because each nested config validates in `__post_init__` and `CoordinatorConfig` refuses subclasses.

## The cycle: `AdvanceIncrement(store, runner, clock, controls, config).run_once() -> CycleResult`

The numbered list fixes **orchestration order**.
- `run_once` keeps lease ownership and the high-level sequence visible, in a `try/finally` that releases every successfully acquired lease.
- The work is done by cohesive private helpers that keep within baseline §5: `_load`, `_snapshot_controls`, `_check_binding`, `_recover`, `_history`, `_persist` and `_complete`.
- No `Busy` value is ever released.

1. **Acquire.** `lease = store.acquire()`. `Busy` gives `BusyResult()`. Nothing is read or appended.
2. **Load** (§ Write procedure). An empty log gives `Halted(not_started)`.
3. **Snapshot controls, before any write.** `pc = controls.policy_controls()` and `rc = controls.routing_controls()`. Each must be an exact tuple, checked before it is inspected, or the cycle raises `TypeError`. Nothing has been appended at this point. These two snapshot objects are the only control values used in the cycle.
4. **First binding check.** `Started.config_digest` (from `facts.config_digest`) must equal `digest(config)`. Otherwise `Halted(config_mismatch)`.
5. **Clock.** `now = clock.now()`, checked by the clock rule.
6. **Recovery.** If `facts.open_assignment` is set, it is abandoned (§ Ownership). `_persist` its crash `Outcome` at `now`, and set `recovered` to it. Steps 7–11 then use the extended `(log', anchor', facts')`, never the initial read.
7. **History** (`_history(log, rc)`):
   - Each ledger `Outcome` with exit class `quota` or `auth` gives `CooldownStarted(provider, outcome.at)`, in ledger order. These are the derived entries.
   - They are **merged** with `rc` by a stable two-way merge that **never reorders either source**.
   - At equal instants, derived entries come first, so a `ProviderReturned` at the same instant as a cooldown is applied after it.
   - To read an `rc` element's instant, the merge requires `type(e)` to be exactly one of `CooldownStarted`, `ProviderReturned` or `Quarantined`, and `_valid_now(e.at)`. If an element fails, the merge stops interleaving and appends that element and every later `rc` element unchanged, in source order. The router then rejects them with its own reason.
   - A decreasing `rc` is never sorted, so the router still sees it as a regression.
   - The result is an exact tuple. Provider, range, regression and stale-return validation stay entirely with `routing.choose`.
8. **Final binding check, then decide.** Repeat step 4. Then `next_step(log, pc, history, config, now)`, with no port call in between. A `Hold` gives `Held(hold.reason, recovered)`. A pause therefore holds here, after any recovery.
9. **Write-ahead.** `_persist` the proposed `Assigned`. Any `Halted` returns before `run`.
10. **Run.** `result = runner.run(assigned)`. It is not caught (§ Failure contract).
11. **Complete** (`_complete`):
    - `at = clock.now()`, checked by the clock rule against the `Assigned` just stored.
    - `_persist` `Outcome(at, assigned.assignment, assigned.provider, result.exit_class, result.verdict)`.
    - `Halted(store_conflict)`, `Halted(clock_regression)` or `Halted(ledger_rejected, reason)` record nothing. This last case covers an invalid runner result, such as reviewer `ok` without a verdict.
12. Return `Ran(assigned, outcome, recovered)`.

**One cycle runs at most one assignment.** There is no loop and no scheduler.

## Failure contract

- After a halt at step 11, or an exception from `run`, the failing cycle records no outcome. It releases its lease and returns or propagates.
- Whether the assignment is still open is decided only by the durable state that a later cycle reads under a fresh lease. If a successor already recovered it while this cycle's lease was expired, it is closed. Otherwise it is abandoned, and the next cycle recovers it as `crash`.
- That is fail-closed: an execution failure is never silently turned into success, and an unexpected application defect is not mistaken for an execution failure.

## Acceptance tests (`test_cycle.py`, written first; static review only)

The shared fixture is the E6 literal config: `A=2, F=2`, roster `alpha, beta, gamma`, cooldown 1 h, `T = 2026-12-28 12:00 UTC`. Every expected store content and runner call log is a literal.

| Test | Positive control | Denial |
|---|---|---|
| E1 lifecycle | `start` → coder `alpha` `ok` → reviewer `beta` `ok`/`GO` → `Held(Done)`. The literal store sequence is asserted. | A held cycle doesn't call the runner, and its call log is unchanged |
| E2 write-ahead | The runner sees the store already holding exactly the stored `Assigned` (it asserts the record, not only the length) | `conflict_next()` before the assignment append → `Halted(store_conflict)`, with no runner call and the store unchanged |
| E3 recovery and budget | A log ending in an open `Assigned` from an expired lease; `A=2` → one `crash` is stored, then a retry `Assigned` for the same step, as a literal sequence; `A=1` → one `crash`, then `Held(Blocked(attempt_exhausted))` with no new `Assigned` | It never re-runs the recovered assignment and never stores `ok` for it |
| E4 runner failure | A `RunResult("crash", None)` is stored | A raising runner propagates. Nothing is stored for the assignment, the lease is released, and the next cycle recovers it once (E3) |
| E5 cooldown ingestion | Separate seeded logs for `quota` and `auth` from `alpha` at `T`, with `F=2` and the step still a coder retry → route `beta` at `T + 59 min`, and `alpha` at `T + 1 h` (inclusive expiry) | `timeout` derives no cooldown. A `ProviderReturned("alpha", T)` in `rc` at the same instant is applied after the derived cooldown and restores `alpha`. A decreasing `rc` → the router's own `time_regression`, unsorted. |
| E6 RT-3 | `load_config` of the literal dict → an exact config whose `digest` equals the literal vector | A changed roster or bound after start → `Halted(config_mismatch)` at step 4. Extra or missing key, a `bool` or `int` subclass bound, a `tuple` roster, a `list` subclass → `ConfigError`. A cooldown of 0 → a mapped `ConfigError` from `RoutingConfig`. |
| E7 controls | A pause in `pc` with no open assignment → `Held(Wait(z0_pause), None)`, with no append and no run | Separate fixtures: (a) a generator, an iterator, a list or an instrumented tuple subclass as `pc` or `rc` → `TypeError`, with nothing appended, each shown unread or unconsumed, including with an open assignment present; (b) a pause with an abandoned assignment → the crash is stored, then `Held(Wait(z0_pause), crash)`, with no run |
| E8 boundaries | An AST probe of the four new files against the allowlist | Synthetic sources that import each forbidden module, or call `open`, are flagged |
| E9 ownership | Cycle A's runner, during `run`, starts cycle B → `BusyResult()`, and B reads and appends nothing | `expire(A)` during A's run; B recovers A's assignment once; A's outcome append → `StoreConflict` → `Halted`, with exactly one `crash` stored. A's stale `release` after B acquired leaves B able to append. `conflict_next()` on a recovery append → `Halted`, then the next cycle stores exactly one `crash`. |
| E10 clock | A reading equal to `last_at` proceeds | Earlier than `last_at` at step 5, or earlier than `Assigned.at` at step 11, in `start` → the clock-regression result, with nothing further stored. Naive, a `datetime` subclass, `timezone(timedelta(0), "Z")`, a custom `tzinfo`, year 1999 → the same. |

## Out of scope

Real stores and runners, CLI, scheduling and loops, publication, the Supervisor Agent, multi-agent roles, component changes (including the redundant 009d check), PO-2 and CO-4.

## Repair map (round 1 → round 2)

| Finding(s) | Where addressed |
|---|---|
| Correctness B1; security S2; craftsmanship B3 (transaction, `record_of`, anchors, rejection) | § Write procedure; § Results |
| Correctness B2; craftsmanship S2; security B1 (ownership, E9 reachability, atomic fencing, stale release) | Persistence contract items 2–4; § Ownership; E9 |
| Correctness B3; security S3; craftsmanship B4 (merge contract, ties, malformed elements) | Cycle step 7; E5 |
| Correctness B4; security B3 (controls before writes; FP-001 at the store and controls) | Cycle steps 2–3; § Write procedure; E7 |
| Correctness B5; security B2; craftsmanship B2 (RT-3 schema, encoding, vector, claim) | § Configuration boundary; cycle steps 4 and 8; E6 |
| Correctness B6 (start and failure paths, invalid runner result) | § `start`; § Results; cycle step 11; § Failure contract |
| Correctness B7; security S4; craftsmanship B1 (E8 allowlist) | § Files and rings; E8 |
| Correctness S1; security S1 (exact clock predicate) | § Clock rule; E10 |
| Correctness S2 (recovery and budget evidence) | E3; E9 |
| Correctness S3 (cooldown fixture isolation) | E5 |
| Correctness S4 (conflict postconditions) | § Failure contract |
| Craftsmanship S1 (`run_once` decomposition) | § The cycle, preamble |
| Craftsmanship S3 (runner exception contract) | `AssignmentRunner` contract; step 10; § Failure contract; E4 |
| Correctness N1 (lease cleanup), N2 (record fidelity) | Cycle preamble; contract item 5 |
| Craftsmanship N1 (ports module) | § Files and rings |
| Security N1; craftsmanship N2 (items 7–8 provenance) | `009e-approval-z0.md` now quotes items 7–8 |
