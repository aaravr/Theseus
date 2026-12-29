# 009e code review, round 1: correctness (Claude Goldfish)

**Candidate:**
- tests `18370d7` and production code `b90b049` (both Codex);
- operator gates `06365ac`.

Every reviewed file is byte-identical to the committed revision.

**Session:** a fresh, stateless, read-only session. The command was `claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`, with stdin closed, run in a scratch input folder. The reviewer had no repository access beyond those copies.

**Exposure:** the reviewer received the operator gate report, the accepted brief and the addendum. It did **not** receive any earlier review of this code; this is round 1.

**Run details:** 2026-12-29 09:20:21Z–09:26:45Z. cost USD 1.7968 (as reported by the CLI); output tokens 38788; cache-read 371727; cache-write 118335; duration 379619 ms. Evidence: `~/theseus-evidence/codex-logs/goldfish-009e-code-r1/`, with an input manifest.

Recorded verbatim; the operator did not filter it.

---

# 009e code review, round 1: correctness (Claude, Goldfish, static review only)

I read every candidate file, all four pinned components, the brief, A1, FP-001 and the gate report. I ran nothing. I found **no BLOCKING and no SHOULD-FIX issues**, and three NITs. Both mandatory obligations are met.

## (A) A1.3 structural check of `load_config`

`candidate/application/config.py:74-79`:
```python
def load_config(raw: object) -> ConfigSnapshot | ConfigError:
    """Accept only the exact external schema and validate its snapshot."""
    if type(raw) is dict:
        snapshot = _load_fields(raw)
    else:
        return ConfigError("raw")
```
- **The check comes first.** `type(raw) is dict` at `:76` is the first operation involving `raw` after argument binding. Only the docstring comes before it. `type()` with one argument reads the object's type slot and does not call `__class__`, `__getattribute__` or any other hook, so even E12's `__getattribute__`-instrumented outer containers see no calls.
- **The rejection is immediate and touches nothing.** The rejection path (`:78-79`) returns `ConfigError("raw")` straight away. Nothing on that path uses `raw`: no `dict(raw)`, `isinstance`, `len`, `in`, truthiness, indexing, iteration, unpacking or attribute access.
- **Mapping work happens only after the check passes.** `_load_fields(raw)` at `:77` is reached only on the success branch. Its processing follows in order:
  - the key types (`:58`);
  - the key set (`:60`, `raw.keys() != _FIELDS`, which compares a `dict_keys` view with a `frozenset` as sets);
  - the values (`:62-67`).

**The requirement is met.**

## (B) A1.5: datetime and timedelta expressions, and every `+`/`-`

| Location | Expression | Kind |
|---|---|---|
| ports.py:91 | `Clock.now -> datetime` | annotation only; no value is computed |
| config.py:121 | `timedelta(seconds=seconds)`, inside `build`, with `1 ≤ seconds ≤ MAX` | timedelta |
| config.py:129 | `duration = config.routing.cooldown` | timedelta |
| config.py:131–132 | `duration.days`, `.seconds`, `.microseconds` | ints |
| config.py:131 | `duration.days * 86400 + duration.seconds` | **`+`, int + int**. Not a datetime or timedelta |
| config.py:131–132 | `(…) * 1_000_000 + duration.microseconds` | **`+`, int + int** |
| cycle.py:181–183 | `value` (a datetime when valid); `value.tzinfo` (a tzinfo); `value.year` (an int, in a comparison) | no arithmetic |
| cycle.py:189, 192, 194 | `now = clock.now()`; `now < facts.last_at` | datetime **comparison** only |
| cycle.py:213, 214, 216 | `now`, passed to `Started(now, …)` | datetime, passed through |
| cycle.py:244, 252 | parameter `now`, passed to `Outcome(now, …)` | datetime, passed through |
| cycle.py:266 | `event.at` of the decoded `Outcome`, passed to `CooldownStarted` | datetime, passed through |
| cycle.py:278 | `entry.at`, passed to `_valid_now` | datetime or arbitrary object |
| cycle.py:294 | `derived[index].at <= entry.at` | datetime **comparison**. Both sides are valid UTC instants |
| cycle.py:296 | `index += 1` | **`+`, int** |
| cycle.py:335–338, 343 | `now`, passed to `_recover` and `next_step` | datetime, passed through |
| cycle.py:375, 379 | `at = _read_time(…)`, passed to `Outcome(at, …)` | datetime, passed through |
| fakes.py:145, 148, 151 | `times`, `iter(times)`, `next(self._times)` | datetime, returned unchanged |
| fakes.py:50 | `self._epoch += 1` | **`+`, int** |
| fakes.py:66, cycle.py:143 | `[-1]` | a negative integer literal used as an index, not arithmetic |

**No expression in the four files adds a duration to an instant, or subtracts one from an instant.** Durations exist only in `build` (where they are created) and `digest` (where they are taken apart into integer fields). Every operation on an instant is a comparison or a pass-through.

## Correctness checks against the brief and A1

### The fake store and the persistence contract

| Requirement | Evidence | Result |
|---|---|---|
| Fresh epochs | `acquire` returns `Busy` while a lease is held; otherwise it increments `_epoch` and returns a new `Lease` (`fakes.py:47-52`) | ✓ |
| Exclusivity and irrevocable invalidation | an invalidated `Lease` object never becomes current again | ✓ |
| Atomic fenced commit | `append` (`:74-86`) checks the scripted conflict, then that the lease is the current one, then that `expected.length`, `expected.head`, `record.seq` and `record.prev` all match the real tail (`:63-72`). Only then does it store the record and return `AnchorOk(len, digest)` | ✓ |
| Owner-conditional release | `release` (`:88-97`) returns `NotHeld` for any lease that isn't current and never touches a successor | ✓ |
| Scripted release failure | the scripted error is raised before any state change, as A1.2 requires | ✓ |
| Faithful, unfenced read | `read` returns a new `tuple(self._records)`. The scripted fault (`:56-60`) passes its value through without touching it | ✓ |
| Test hooks, and no time (A1.1) | `expire` and `conflict_next` behave as specified, and the fake has no clock | ✓ |

### `_persist` (`cycle.py:131-146`)

The procedure matches § Write procedure:
1. `ledger.append` first; a `Rejected` gives `Halted(ledger_rejected, reason)`.
2. `store.append(lease, anchor, updated[-1])`.
3. A `StoreConflict` gives `Halted(store_conflict)` and the local state is discarded.
4. On success it returns `(updated, committed, facts)`.

✓

### `_load` (`:115-128`)

- The FP-001 check `type(log) is tuple` runs before anything inspects the log (`:110`).
- `verify_internal` supplies the anchor; an `IntegrityError` gives `integrity`.
- `fold`; a `LedgerRejection` gives `integrity`.
- An empty log gives `not_started`.
- The same tuple object is used throughout.

✓

### `start`, steps 1–6 (`:200-237`)

- The `TypeError` check on the snapshot runs before `acquire`.
- `Busy` gives `StartHalted("busy")` and is not released.
- Inside the `try/finally`, in order: the read with the FP-001 check; `not_empty`; `build` (`config_invalid`); `now` (validity only, giving `invalid_clock`); `_persist` against `AnchorOk(0, GENESIS)`; `StartOk(stored[1])`.
- A halt from `_persist` maps to `store_conflict` or `ledger_rejected`, which are the only reasons `_persist` can return.

✓

### `run_once`, steps 1–12 (`:322-385`)

1. `acquire`. `Busy` gives `BusyResult()` with no release.
2. Load.
3. Controls snapshot: `pc` is checked as an exact tuple before `rc` is even fetched. All of this happens before any write.
4. Build and bind, before the clock is read and before any write.
5. `_read_time`: validity is checked first, then regression with `now < last_at`, so equal readings are allowed. Nothing is clamped.
6. `_recover`: the crash is submitted at `now` through `_persist`. `recovered` is set to the stored crash.
7. `_history` is computed over the extended `current[0]`.
8. `next_step` gets the local `config`. A `Hold` gives `Held(reason, recovered)`.
9. `_dispatch`: the write-ahead commit happens before `run`.
10. `run` is not caught.
11. `_complete` checks the clock against the facts after the `Assigned`, then persists the outcome.
12. `Ran` is returned only after the outcome commit is acknowledged.

There is exactly one `release` per successful acquire, in the `finally` block. The `NotHeld` result is ignored. An exception from `release` propagates, with the in-flight exception kept as `__context__`. ✓

### History merge (`:281-299`)

- The merge is stable, and `<=` puts derived entries first at equal instants.
- Neither source is reordered.
- `.at` is read only after the exact-type check (`:272-278`).
- A failing element and its whole `rc` suffix are appended unchanged.
- A decreasing `rc` is never sorted.

✓

### Configuration

| Requirement | Evidence | Result |
|---|---|---|
| Exact types | checked before any traversal (`:45-50`, `:58-68`) | ✓ |
| Cooldown domain | `1 ≤ n ≤ 252_455_616_000` is checked before any conversion (`:51`), in both `load_config` and `build` | ✓ |
| Roster copy | the roster is copied once with `tuple()` after its list check, and its items are checked in `build` | ✓ |
| Build at load | `load_config` builds a config before returning the snapshot | ✓ |
| Fresh constructors | `build` re-checks every field, then constructs fresh components | ✓ |
| Error mapping | `_policy_error` correctly isolates which bound failed, because both bounds share `PolicyConfig`'s domain | ✓ |
| Digest | uses `C = (days*86400+seconds)*10⁶+µs` and `json.dumps(sort_keys, separators, ensure_ascii=True)`. That produces exactly the brief's literal bytes, so the vector depends only on `hashlib` | ✓ |
| No lower bound | there is no `COOLDOWN_SECONDS_MIN` | ✓ |

### Component names and results

- Every component name used by the production code and the tests exists in the pinned components.
- The result vocabularies match the brief: the `StartHalted` reasons, `HaltReason`, `Ran`, `Held`, `BusyResult` and `Halted(reason, detail)`.

## Hand traces of the tests

- **E1:**
  - `start` uses clock reading 1 and returns `StartOk(anchor_of(START))`.
  - The first cycle chooses `coder` step 1 with `alpha`, so the proposal equals `X`. The outcome equals `X_OK` (clock readings 2–3).
  - The second cycle: `_launch` moves to `reviewer` step 2, and `choose` excludes `alpha` as a coder, so it routes to `beta`. The events equal `REVIEW` and then `GO` (readings 4–5).
  - The third cycle: `_approved`, so `Held(Done(), None)` (reading 6).
  - All six readings are used. The four leases are released exactly once each.
  - **Passes.**
- **E3:**
  - The crash is committed under the fresh lease.
  - `_charge(crash)` counts as an attempt: one attempt is below A=2, so the retry is `coder` step 1 with `alpha`, which equals `Y`. The test expects `Ran(Y, Y_OK, X_CRASH)` and the literal sequence.
  - With A=1, `max_step_attempts` (1) reaches the bound, giving `Held(Blocked(attempt_exhausted), X_CRASH)`. The next cycle gives `Held(…, None)`.
  - **Passes.**
- **E9 (c):**
  1. A's read under L2 fires the callback. The log equals `(START, X)` and L2 is current.
  2. The test expires L2.
  3. B acquires L3, reads `(START, X)` (the callback is already cleared), commits the crash and then `Y`, and runs `Y`. The runner raises; B's `finally` releases L3 with `Released`.
  4. Back in A: the read is an exact tuple, and step 5 uses A's single clock reading T. Recovery builds the identical crash record. `store.append(L2, …)` finds `_current` is `None`, so it returns `StoreConflict`, giving `Halted(store_conflict)`. A's release returns `NotHeld`.
  - The test's `acquisitions[1:] == [L2, L3]`, the three trailing appends and `releases == [L3, L2]` (the seed lease was expired, not released) all match.
  - **Passes.**
- **E9 (g):**
  1. The runner scripts the release failure and raises `runner_defect`.
  2. `finally` calls `release`. The observed store records the call, then the fake raises before any state change.
  3. `__context__` is `runner_defect`, and `current_lease` is still the owner, so `acquire` returns `Busy` twice.
  4. After `expire`, a new lease with epoch 3 is granted.
  - **Passes.**
- **E10 (b):**
  - Entry reading T and outcome reading `T−1µs` against `last_at = T` (the `Assigned`) give `clock_regression`. `START` and `X` are stored and `runner.calls == (X,)`.
  - The next cycle recovers the crash and runs `Y`, giving `Ran(Y, Y_OK, X_CRASH)` and `calls == (X, Y)`.
  - The variant with `later` then T also regresses against the new `Assigned`.
  - **Passes.**
- **E11:**
  - The scripted read reaches `_read` untouched, and the type check raises `TypeError` before `if log:` in `start` and before `verify_internal` in `run_once`.
  - `CountedTuple` construction iterates its source tuple, not itself, so its counters stay at zero.
  - `reads == [lease]` and the lease is released.
  - (e): `_well_shaped` fails, giving `Halted(integrity)`. `start` returns `not_empty` before reading the clock.
  - **Passes.**
- **E12:**
  - (a)–(f) all fail the exact-dict check without any instrumented call.
  - (g): the roster is fetched by `raw["roster"]` and `type(roster)`, so the subclass is not read and the generator and iterator are not consumed.
  - (h): rejected by `build`'s item check. (i): rejected by `_numbers`. (j): the snapshot's roster is a detached tuple.
  - **Passes.**

### Other traces

- **E2, E4 and E5:**
  - At equal instants the derived cooldown is applied before `ProviderReturned`; its elapsed time is 0, under 1 h, so `alpha` is restored.
  - The decreasing-controls case merges to `(alpha@T, beta@T+2, gamma@T+1)`, and the router rejects it with `time_regression` at index 2.
- **E6 and E6 (m):** traced.
- **E7:** the controls check comes before recovery, so the crash is not appended.
- **E9 (a), (b), (d), (e) and (f):** traced.
- **E10 (c):** `timezone(timedelta(0), "Z")` is not `timezone.utc`.
- **E8:** run by hand against the test's own `_Gate`, the four files raise no flags. `timedelta` appears only inside `build`, and `.cooldown` is read only inside `digest`.

**Every test I traced would pass against this implementation.** They would also catch plausible defects:
- reading controls after recovery (E7 with an abandoned assignment);
- binding after the clock is read (E6 altered snapshot with an empty `SteppingClock`);
- putting derived entries after `rc` at ties (E5 same-instant `ProviderReturned`);
- comparing the timezone with `==` (`"Z"`);
- checking the cooldown domain after conversion (0 would then map to `ConfigError("roster")` through `config.py:123`, and `10**30` would raise `OverflowError`);
- a missing `finally` (`assert_released`).

## Findings

**NIT-1: the malformed-suffix path in the merge is never tested.** No E1–E12 test passes a malformed `rc` element through `_history` (`cycle.py:291-293`, `:298`). The code matches the brief, and any leftover derived entries go after the suffix, where the router never reaches them because it stops at the malformed element. But a regression would go unnoticed. For example, an implementation that sorted or dropped malformed elements would pass every test, provided that change didn't also break the existing decreasing-`rc` test. The brief's E5 does not require this test, hence a NIT.

**NIT-2: `_persist` treats any non-`StoreConflict` reply as a successful commit** (`cycle.py:143-146`). The store's reply becomes the next anchor without an exact `AnchorOk` check. This doesn't matter with the conforming fake. With a defective adapter that returned, say, `None`, the next `store.append` would receive `None` as `expected`. That gives a confusing failure, not a fail-closed `Halted`.

**NIT-3: two tests assert less than the brief specifies.**
- `test_e6_missing_or_extra_key_is_refused` (`test_cycle.py:543-547`) checks only `type(...) is ConfigError`, not the field. A defect that mapped key-set errors to some other field would still pass.
- The brief's E6 positive control asks for the literal-dict digest, and that is covered. But no test asserts which field a `PolicyConfig` range failure (for example `attempt_bound=0` or `101`) maps to, so `_policy_error` (`config.py:88-98`) is never exercised.

VERDICT: GO