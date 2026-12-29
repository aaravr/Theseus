---
status: brief-accepted-static
coder: codex
reviewer: claude
round: 3-extension
---
# 009e · Runtime cycle: ports, fake adapters, durable assignment and outcome handling (uncredited)

**Authority:** Z0, 2026-12-28, items 7 and 8, and Z0, 2026-12-29, items 4 and 6. Both are quoted verbatim in `docs/reviews/009e-approval-z0.md`. **Implementation is not authorised yet.**

**Roles:**
- **Coder:** Codex.
- **Reviewer:** Claude, in fresh Goldfish sessions, for correctness, craftsmanship and security. The risk is elevated.
- **Brief review:** Codex.
- **Bounded policy:** at most two rounds with one repair. A second CHANGES escalates to Z0.

**Round 3 (an owner-authorised review-budget extension).**
- **History:**
  - Round 1 returned CHANGES ×3 (`009e-brief-round1-codex-*.md`).
  - The single repair was `bfdf73e`.
  - Round 2 returned CHANGES ×3 (`009e-brief-round2-codex-*.md`) and was escalated.
- **The extension:** Z0, 2026-12-29, authorised one exceptional repair-and-review round, restricted to five round-2 findings and the corrections they directly require (`009e-approval-z0.md`).
  - The earlier verdicts and the escalation stand.
  - The counters are not reset, and this sets no precedent.
  - A CHANGES from any reviewer stops the work and escalates.
- **Repair map:** § Repair map (round 2 → round 3) lists where each finding is addressed.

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

`Lease(epoch: int)` is frozen. `Busy()`, `StoreConflict()`, `Released()` and `NotHeld()` are frozen markers. `RunResult(exit_class: str, verdict: str | None)` is frozen.

| Port | Operations |
|---|---|
| `LedgerStore` | `acquire() -> Lease \| Busy`; `read(lease) -> tuple[Record, ...]`; `append(lease, expected: AnchorOk, record: Record) -> AnchorOk \| StoreConflict`; `release(lease) -> Released \| NotHeld` |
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
   - **Every lease expires within a finite, store-defined duration,** whether or not it is released. A failed release therefore cannot block the store forever.
   - The application ring never chooses or extends that duration. The fake models expiry only through its `expire(lease)` hook.
3. **A single atomic commit point.** `append(lease, expected, record)` is one indivisible operation relative to `acquire`, expiry, `release` and other appends. It stores `record` **only if** all three hold together at that point:
   - `lease` is the current valid lease;
   - the stored length and head equal `expected`;
   - `record.seq` and `record.prev` extend that head.

   It then returns the new `AnchorOk(length + 1, record.digest)`, and the record is durable before the return. In every other case it returns `StoreConflict`, stores nothing, and leaves no partial record visible to any reader.
4. **Owner-conditional release.** `release(lease)` works as follows:
   - If `lease` is the current valid lease, it invalidates it and returns `Released()`.
   - Otherwise, because the lease was already released, had expired or was superseded, it changes nothing and returns `NotHeld()`.
   - It never invalidates a successor.
   - It never raises for a stale, expired or already-released lease. A raise is an adapter defect (§ Lease lifecycle).
5. **Faithful read.** `read(lease)` returns a new exact tuple of the complete stored `Record`s in order, with their `seq`, `prev`, `payload` bytes and `digest` exactly as appended. A stale lease's read returns the store's current content too; reads are not fenced. The application ring never sees a path, handle or credential.

**Fake test hooks** (adapter ring only):
- `expire(lease)` models lease loss.
- `conflict_next()` makes the next append return `StoreConflict`.

**Residual risk.** With a real runner, a holder whose lease expired during `run` may still be acting. Contract item 3 stops it from *recording* anything, but nothing here stops it from *acting*. The execution-boundary increment must make lease loss stop the runner, or must show the runner has no side effects.

## Ownership and recovery

**Reading establishes nothing.**
- A `read` is not fenced (contract item 5). A cycle whose lease has already expired can read the current log, including an assignment that a successor appended and is actively running.
- An open assignment seen in a read is therefore only a **recovery candidate**. Reading it neither establishes that it is abandoned nor authorises recovery.

**Authority comes only from the store's atomic commit.**
- The cycle proposes the crash `Outcome(now, open.assignment, open.provider, "crash", None)` for the candidate.
- It submits the crash through § Write procedure, with its own lease and the anchor of the log it read.
- By contract item 3, the store records it **only if**, at one indivisible commit point, both hold:
  - the cycle's lease is the current valid lease;
  - the stored log is still exactly the log the cycle read.
- Otherwise it returns `StoreConflict`, and the cycle returns `Halted(store_conflict)` with nothing recorded.

**What a committed recovery crash guarantees** (and nothing more). Let the candidate's `Assigned` have been committed under lease `L0`. A successful commit under lease `L`, of the log containing that `Assigned` with no outcome for it, implies:
1. **`L0 ≠ L`.**
   - Every `run_once` acquires its own fresh lease (contract item 2) and attempts recovery only at step 6, before any write of its own.
   - `start` writes only `Started`.
   - So no assignment the cycle can recover was committed under `L`.
2. **`L0` is invalid at the commit point.** At most one lease is valid (contract item 2), and `L` was valid there. Invalidation is irrevocable, so `L0`'s holder can never commit afterwards (contract item 3). In particular it can never record an outcome for that assignment.
3. **Exactly one closing outcome.**
   - The crash is the single outcome recorded for that assignment, because the log the commit extended had none.
   - The ledger itself also rejects any later outcome for a closed assignment (`stale_outcome` / `unknown_assignment`), as a second, independent check.

**What it does not guarantee:** that `L0`'s holder has stopped acting. That is the residual risk under § Persistence contract, which the execution-boundary increment owns.

**The read-to-commit race, enumerated:**

| Interleaving | Outcome |
|---|---|
| The cycle's lease expires after its read and a successor acquires, whether or not the successor then appends an `Assigned` or recovers the candidate itself | The cycle's commit fails on the lease condition → `Halted(store_conflict)`. Nothing is recorded. |
| The cycle's lease is still valid, but the log changed after its read | This is impossible under exclusivity, because only the current lease can commit. If it is observed anyway, the anchor condition fails → `Halted(store_conflict)`. |
| The cycle's lease is still valid and the log is unchanged | The crash commits, with guarantees 1–3 |
| A stale holder (`L0`) tries to commit its outcome after recovery | It fails on the lease condition, even with a matching anchor → its cycle returns `Halted(store_conflict)` |

**Idempotency.**
- A committed crash closes the assignment. Any later cycle reads no candidate, so there is exactly one charge.
- A recovery whose commit failed recorded nothing. A later cycle, under a later fresh lease, decides again from what is durable.

**Ordering under pause.** Recovery records a fact about the past; it is not dispatch. It therefore happens even while Z0's pause holds dispatch. The pause still prevents any new `Assigned` and any `run`.

## Lease lifecycle

- **Release on every exit.** For each successful `acquire`, the public operation (`start` or `run_once`) ensures **exactly one release attempt** on every exit path after it: normal return, any `Halted`/`StartHalted`, and any exception, including one from `read`, a port, `digest`, `ledger` or `run`.
  - The release sits in a `try/finally` that is entered immediately after `acquire` returns a `Lease`.
  - `Busy` is never released.
- **`NotHeld` is not an error.** It means the lease already expired or was superseded during the operation, and it does not change the operation's result. Every write the operation made was fenced, so a write that succeeded was made while the lease was valid.
- **Release failure.** If `release` raises, which the contract forbids, so it is an adapter defect:
  - the exception propagates;
  - if another exception was already propagating, Python's exception chaining keeps it as the context;
  - no exception is suppressed or swallowed.
  - The lease then ends by expiry (contract item 2).
- **Stale-owner release.** A release by a holder whose lease was superseded returns `NotHeld` and cannot affect the successor (contract item 4).

## Clock rule

`_valid_now(x)` is exactly the routing predicate (`routing.py:155–160`), and it is the stricter of the two components' predicates:

```
type(x) is datetime and x.tzinfo is timezone.utc and 2000 <= x.year <= 9999
```

- The type is checked first, before any timezone behaviour or comparison.
- A reading that fails `_valid_now` is **invalid**. It gives `Halted(invalid_clock)` (`StartHalted(invalid_clock)` in `start`).
- A valid reading **regresses** if it is earlier than the latest durable instant: `facts.last_at` of the current local log, which includes the `Assigned` this cycle just stored. Equal is allowed. Regression gives `Halted(clock_regression)`.
- `start` reads the clock only for an empty log, so regression cannot arise there. Only invalidity can.
- In every case nothing more is appended.
- **The clock is never clamped, substituted or normalised.**
- The rule applies to every reading: in `start` (validity only), at cycle entry (also used for recovery), and before the outcome.

## Configuration boundary (RT-3, `config.py`)

**The trust boundary is `load_config`.** The runtime never accepts a caller's `PolicyConfig`, `RoutingConfig` or `CoordinatorConfig`. It builds its own, from its own snapshot.

**External schema.** `load_config(raw: object) -> ConfigSnapshot | ConfigError` requires:
- `type(raw) is dict`, with **exactly** the keys `attempt_bound`, `failover_bound`, `roster` and `cooldown_seconds`;
- the two bounds and `cooldown_seconds` to be exact `int`;
- `roster` to be an exact `list` of exact `str`.

All exact-type checks run before any traversal. `roster` is copied **once** into a tuple, after its container check and before its items are checked, and only that tuple is used afterwards. Any failure gives `ConfigError(field)`.

**Numeric domain for `cooldown_seconds`** (representability only; positivity stays with `RoutingConfig`):
- `COOLDOWN_SECONDS_MIN = -86_399_999_913_600` and `COOLDOWN_SECONDS_MAX = 86_399_999_999_999`. These are the whole-second limits of `datetime.timedelta`.
- A value outside `[MIN, MAX]` gives `ConfigError("cooldown_seconds")` **before** any conversion, so `OverflowError` cannot arise.
- Inside the range, `timedelta(seconds=n)` cannot raise. `RoutingConfig` then refuses `n ≤ 0` with `ValueError`, which becomes `ConfigError("cooldown_seconds")`.
- The supported domain is therefore `1 ≤ n ≤ 86_399_999_999_999`.
- The bounds' domain is `PolicyConfig`'s exact ints in 1–100. `PolicyConfig` owns it, and no conversion is involved.

**Snapshot.** `ConfigSnapshot` is a frozen dataclass of **primitive immutable values only**: `attempt_bound: int`, `failover_bound: int`, `roster: tuple[str, ...]` and `cooldown_seconds: int`.
- `load_config` returns a snapshot only after building and validating a config from it once, through the constructors. Their `ValueError`/`TypeError` become `ConfigError`.
- **Snapshot semantics:**
  - it is a value, taken once at `load_config`;
  - it shares no mutable object with `raw`: the roster tuple holds `str`, and ints are immutable;
  - it holds no component config object;
  - two snapshots are interchangeable if and only if their four values are equal.

**Rebuild at use.** `build(snapshot) -> CoordinatorConfig | ConfigError` revalidates every time:
1. It checks each snapshot field's exact type, including every roster element and the cooldown domain.
2. It then constructs **fresh** `PolicyConfig(attempt_bound, failover_bound)`, `RoutingConfig(roster, timedelta(seconds=cooldown_seconds))` and `CoordinatorConfig(policy, routing)`. The domain checks run again in their `__post_init__`.

`start` and each `run_once` call `build` once. Each holds the result only in a local variable and passes it only to `digest` and `next_step`, never to a port. **No mutable alias** to a configuration the cycle uses ever exists outside the cycle's own frame. A `ConfigError` from `build` gives `StartHalted(config_invalid)` / `Halted(config_invalid)`. That can happen only if the snapshot was altered in-process.

**Digest.** `digest(config: CoordinatorConfig) -> str` is computed over the freshly built config: lowercase hex SHA-256 of these UTF-8 bytes:

```
json.dumps({"attempt_bound": A, "cooldown_microseconds": C, "failover_bound": F, "roster": [..]},
           sort_keys=True, separators=(",", ":"), ensure_ascii=True)
```

- `C` is the exact integer `(days * 86400 + seconds) * 1_000_000 + microseconds`.
- `roster` keeps roster order.
- **Literal vector:**
  - Input: `A=2, F=2, roster=("alpha","beta","gamma")`, cooldown 3600 s.
  - Bytes: `{"attempt_bound":2,"cooldown_microseconds":3600000000,"failover_bound":2,"roster":["alpha","beta","gamma"]}`.
  - Digest: `54df53ed7584296bf86f085927db8a2e99d93944a0df97fdb780e9e84d12f518`.
  - The operator computed it with standard-library `hashlib`, outside the repository. Only executable verification confirms it.

**What this establishes, and what it doesn't.**
- **It establishes:**
  - the configuration `next_step` receives was constructed and validated, by the accepted constructors, inside the same `run_once`, from immutable snapshot values;
  - its encoded values equal those bound in `Started`;
  - no port ever held a reference to it.
- **It doesn't establish:**
  - that the external `raw` data was what the owner intended;
  - protection against arbitrary code in the same process. That is the trust assumption. Exact types and frozen dataclasses are not relied on as evidence of validity.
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

- `StartResult = StartOk(anchor) | StartHalted(reason)`, where `reason` is one of `busy`, `not_empty`, `invalid_clock`, `config_invalid`, `store_conflict` or `ledger_rejected`.
- `CycleResult` is one of:
  - `Ran(assigned, outcome, recovered)`;
  - `Held(reason, recovered)`, where `reason` is the 009d `Hold.reason`;
  - `BusyResult()`;
  - `Halted(reason, detail)`.
- `recovered` is the stored crash `Outcome`, or `None`.
- `HaltReason` is one of `not_started`, `config_invalid`, `config_mismatch`, `invalid_clock`, `clock_regression`, `store_conflict`, `ledger_rejected` or `integrity`. `detail` carries the ledger `Rejection` or `None`.
- `Ran` is returned **only** after the outcome append was acknowledged.

## `start(store, snapshot, increment, clock) -> StartResult`

`snapshot` must be an exact `ConfigSnapshot`; anything else raises `TypeError`, before `acquire`.

1. `acquire`. `Busy` gives `StartHalted(busy)`. From here on, § Lease lifecycle applies.
2. `read` with the FP-001 check. A non-empty log gives `not_empty`.
3. `config = build(snapshot)`. `ConfigError` gives `config_invalid`.
4. `now`, checked for validity by the clock rule.
5. `_persist` of `Started(now, increment, digest(config))` against `AnchorOk(0, GENESIS)`.
6. Return `StartOk(anchor)`. The `finally` makes the release attempt.

## The cycle: `AdvanceIncrement(store, runner, clock, controls, snapshot).run_once() -> CycleResult`

The numbered list fixes **orchestration order**.
- `AdvanceIncrement` raises `TypeError` unless `snapshot` is an exact `ConfigSnapshot`. It stores only the snapshot.
- `run_once` keeps lease ownership and the high-level sequence visible. § Lease lifecycle applies.
- The work is done by cohesive private helpers that keep within baseline §5: `_load`, `_snapshot_controls`, `_check_binding`, `_recover`, `_history`, `_persist` and `_complete`.
- No `Busy` value is ever released.

1. **Acquire.** `lease = store.acquire()`. `Busy` gives `BusyResult()`. Nothing is read or appended.
2. **Load** (§ Write procedure). An empty log gives `Halted(not_started)`.
3. **Snapshot controls, before any write.** `pc = controls.policy_controls()` and `rc = controls.routing_controls()`. Each must be an exact tuple, checked before it is inspected, or the cycle raises `TypeError`. Nothing has been appended at this point. These two snapshot objects are the only control values used in the cycle.
4. **Build and bind.** `config = build(snapshot)`. `ConfigError` gives `Halted(config_invalid)`. Then `facts.config_digest` must equal `digest(config)`, otherwise `Halted(config_mismatch)`. This happens before any write. `config` stays local and goes to no port.
5. **Clock.** `now = clock.now()`, checked by the clock rule.
6. **Recovery.** If `facts.open_assignment` is set, it is a recovery candidate (§ Ownership and recovery). Submit its crash `Outcome` at `now` through `_persist`. Only a successful fenced commit recovers it; `StoreConflict` gives `Halted(store_conflict)`. On success, and set `recovered` to it. Steps 7–11 then use the extended `(log', anchor', facts')`, never the initial read.
7. **History** (`_history(log, rc)`):
   - Each ledger `Outcome` with exit class `quota` or `auth` gives `CooldownStarted(provider, outcome.at)`, in ledger order. These are the derived entries.
   - They are **merged** with `rc` by a stable two-way merge that **never reorders either source**.
   - At equal instants, derived entries come first, so a `ProviderReturned` at the same instant as a cooldown is applied after it.
   - To read an `rc` element's instant, the merge requires `type(e)` to be exactly one of `CooldownStarted`, `ProviderReturned` or `Quarantined`, and `_valid_now(e.at)`. If an element fails, the merge stops interleaving and appends that element and every later `rc` element unchanged, in source order. The router then rejects them with its own reason.
   - A decreasing `rc` is never sorted, so the router still sees it as a regression.
   - The result is an exact tuple. Provider, range, regression and stale-return validation stay entirely with `routing.choose`.
8. **Decide.** `next_step(log, pc, history, config, now)`, with the `config` from step 4. No port has held a reference to it (§ Configuration boundary). A `Hold` gives `Held(hold.reason, recovered)`. A pause therefore holds here, after any recovery.
9. **Write-ahead.** `_persist` the proposed `Assigned`. Any `Halted` returns before `run`.
10. **Run.** `result = runner.run(assigned)`. It is not caught (§ Failure contract).
11. **Complete** (`_complete`):
    - `at = clock.now()`, checked by the clock rule against the `Assigned` just stored.
    - `_persist` `Outcome(at, assigned.assignment, assigned.provider, result.exit_class, result.verdict)`.
    - `Halted(store_conflict)`, `Halted(invalid_clock)`, `Halted(clock_regression)` or `Halted(ledger_rejected, reason)` record nothing. This last case covers an invalid runner result, such as reviewer `ok` without a verdict.
12. Return `Ran(assigned, outcome, recovered)`.

**One cycle runs at most one assignment.** There is no loop and no scheduler.

## Failure contract

- After a halt at step 11, or an exception from `run`, the failing cycle records no outcome. It attempts release (§ Lease lifecycle) and returns or propagates.
- Whether the assignment is still open is decided only by the durable state that a later cycle reads under a fresh lease. If a successor already recovered it while this cycle's lease was expired, it is closed. Otherwise it is a recovery candidate for the next cycle, whose fenced commit (§ Ownership and recovery) records the `crash`.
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
| E6 RT-3 | `load_config` of the literal dict → a `ConfigSnapshot` whose `build` digest equals the literal vector. Mutating `raw`'s roster list after `load_config` changes nothing. `cooldown_seconds` = 1 and = `86_399_999_999_999` are accepted. | A snapshot with different values after start → `Halted(config_mismatch)` at step 4. A snapshot altered in-process (`object.__setattr__` with a list roster of the same strings) → `Halted(config_invalid)`, with no append. Extra or missing key, a `bool` or `int` subclass, a `tuple` roster, a `list` subclass → `ConfigError`. `cooldown_seconds` = `86_399_999_999_999 + 1` and `10**30` → `ConfigError("cooldown_seconds")` with no `OverflowError`. 0 and -1 → `ConfigError` mapped from `RoutingConfig`. `COOLDOWN_SECONDS_MIN - 1` → `ConfigError`. |
| E7 controls | A pause in `pc` with no open assignment → `Held(Wait(z0_pause), None)`, with no append and no run | Separate fixtures: (a) a generator, an iterator, a list or an instrumented tuple subclass as `pc` or `rc` → `TypeError`, with nothing appended, each shown unread or unconsumed, including with an open assignment present; (b) a pause with an abandoned assignment → the crash is stored, then `Held(Wait(z0_pause), crash)`, with no run |
| E8 boundaries | An AST probe of the four new files against the allowlist | Synthetic sources that import each forbidden module, or call `open`, are flagged |
| E9 ownership and lifecycle | Cycle A's runner, during `run`, starts cycle B → `BusyResult()`, and B reads and appends nothing. After A ends, the store reports no valid lease (A's release returned `Released`). | (a) `expire(A)` during A's run; B recovers A's assignment once; A's outcome append → `StoreConflict` → `Halted`, with exactly one `crash`. (b) **A stale lease with a matching anchor:** `expire(A)` with no successor write, then A's append with the unchanged `expected` → `StoreConflict`. (c) **The read-to-commit race:** the log holds an abandoned candidate X. A reads X, then A's lease expires. B acquires, commits X's `crash`, and commits a new `Assigned` Y, then runs it. A's recovery commit for X → `StoreConflict`. The store holds exactly one `crash` (B's, for X), and Y stays open with no outcome from A. (d) A's stale `release` after B acquired → `NotHeld`, and B can still append. (e) `conflict_next()` on a recovery append → `Halted`, then the next cycle stores exactly one `crash`. (f) `start` over a non-empty log, and `start` whose `read` raises → a release attempt is recorded and the store has no valid lease afterwards. (g) A fake `release` that raises propagates, with an earlier in-flight exception kept as its context. |
| E10 clock | A reading equal to `last_at` proceeds | (a) A started log with `last_at = T` and `SteppingClock` returning `T - 1 µs` at step 5 → `Halted(clock_regression)`, with the store unchanged, no runner call and the lease released. (b) `SteppingClock` returning `T` at step 5, then `T - 1 µs` at step 11 → `Halted(clock_regression)`, with the `Assigned` stored, no outcome, and the next cycle (clock `T`) recovering it as `crash`. (c) Naive, a `datetime` subclass, `timezone(timedelta(0), "Z")`, a custom `tzinfo` or year 1999, read in `start` (empty log) → `StartHalted(invalid_clock)`; and at step 5 → `Halted(invalid_clock)`. Nothing is stored in either case. |

## Reconciliation with the ledger and coordinator contracts

| Contract | Relationship |
|---|---|
| **The ledger chain** (`Record`, `verify_internal`, `GENESIS`) | Store commit condition 3 ("`record.seq` and `record.prev` extend that head") is the ledger's own chain rule, `seq == length` and `prev == head`, with `prev = GENESIS` for an empty log. The store's anchor is the ledger's `AnchorOk(length, head)`, with the same meaning as in `verify_anchored`. The store neither re-encodes nor interprets payloads. Payload validity is decided only by `ledger.append` before submission, and by `fold` on read. |
| **Ledger events and facts** | No new event or field. Leases exist only in the store; the ledger has no ownership concept. Recovery uses the ledger's own `Outcome` with exit class `crash`, which the 009b policy charges as an attempt. The ledger's rejection of a second outcome for a closed assignment, and of `time_regression`, is a second, independent check behind fencing and the clock rule. It is not relied on as the primary control. |
| **Ledger integrity limits** | `verify_internal` cannot detect a removed tail or a rewrite with recomputed digests. Against those, the store contract's append-only and faithful-read items are the controls. A real adapter must show them. No external anchor is introduced here. |
| **Coordinator** (`next_step`, `CoordinatorConfig`, `Hold`, `Proposed`) | `next_step` stays pure and is called once per cycle with exact tuples. Its `TypeError` on controls stays as it is; the cycle's snapshot check runs first, and is not a replacement. `Proposed`'s precondition, `now ≥ facts.last_at`, is what the clock rule enforces at step 5. The coordinator writes nothing, and all writes go through § Write procedure. `CoordinatorConfig`'s documented RT-3 residual is now addressed by § Configuration boundary: the cycle rebuilds its own config. The coordinator is unchanged. |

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

## Repair map (round 2 → round 3, Z0 extension)

| Round-2 finding(s) | Where addressed |
|---|---|
| Correctness B2; security N2 (ownership inferred from an unfenced read) | § Ownership and recovery, rewritten: reading confers no authority, recovery is conditional on the fenced atomic commit, guarantees are limited to the store contract, the race is enumerated. E9 (b), (c). |
| Correctness S2 (stale write with a matching anchor) | E9 (b). This is a direct consequence of the fencing finding. |
| Correctness B6; security N3; craftsmanship S (lease release in `start`) | New § Lease lifecycle; persistence contract items 2 and 4 (finite expiry, `Released`/`NotHeld`, no raise for stale); § `start`; E9 (f), (g) |
| Correctness B8; security N4; craftsmanship S (`timedelta` overflow) | § Configuration boundary, numeric domain; E6 boundary cases |
| Craftsmanship B; correctness S5 (E10 `start` regression unreachable) | § Clock rule (invalid versus regression; `start` checks validity only); `HaltReason`/`StartHalted` add `invalid_clock`; E10 (a)–(c), all reachable |
| Security B2 (constructor provenance) | § Configuration boundary: `ConfigSnapshot` of primitives, `build` revalidates and constructs fresh at each use, no alias escapes, explicit snapshot semantics. `config_invalid` added. Step 8's second binding check is replaced by the no-alias argument. E6. |
| Z0: reconcile with the ledger and coordinator contracts | New § Reconciliation |
| **Not addressed (outside the extension's scope):** security B3, a SHOULD-FIX (an FP-001 denial matrix for store reads and the `load_config` mapping) | The FP-001 production rules in § Write procedure and § Configuration boundary are unchanged. The extra test matrix remains open as a recorded SHOULD-FIX. |

