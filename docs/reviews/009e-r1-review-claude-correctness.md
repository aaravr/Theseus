# 009e security remediation R1, review: correctness (Claude Goldfish)

**Candidate:** R1 tests `84a766d` and R1 production change `f900338` (both Codex), operator gates `6b2c7bf`. Every reviewed file is byte-identical to its committed revision, and the input manifest was unchanged after the review.

**Session:** fresh, stateless, read-only; `claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`, stdin closed, run in a scratch input folder with no repository access beyond those copies.

**Exposure:** the reviewer received the R1 specification, the round-1 **security** review (source of S1 and S2), the deferred-obligations list, the brief, addendum A1 and the R1 gate report. It did not receive the round-1 correctness or craftsmanship reviews. This is the single bounded R1 review round; no repair round is authorised.

**Run details:** 2026-12-29T10:39:50Z–2026-12-29T10:42:21Z. cost USD 0.7944 (as reported by the CLI); output tokens 13276; cache-read 323614; cache-write 58008; duration 145445 ms. Evidence: `~/theseus-evidence/codex-logs/goldfish-009e-r1/`, with an input manifest.

Recorded verbatim; the operator did not filter it.

---

The R1 change does what R1-spec.md says, and E13 and E14 trace to passing against this implementation. I found no blocking or should-fix issues. This was a static reading only; nothing was run.

## (A) R1 conformance

**(A1) Lease acquisition: confirmed.** `start` (`candidate/application/cycle.py:243-250`) and `run_once` (`:337-342`) both do:
```python
lease = store.acquire()
if type(lease) is Busy:
    return StartHalted("busy")      # run_once: return BusyResult()
_require_lease(lease)
try:
```
and `_require_lease` (`:107-109`) is:
```python
if type(lease) is not Lease or type(lease.epoch) is not int:
    raise TypeError(...)
```
- **Busy first:** the exact `Busy` check comes before anything else.
- **No attribute access before the type check:** `type()` doesn't go through `__getattribute__`, and `or` short-circuits. So `lease.epoch` is only read once the value is known to be an exact `Lease`.
- **Epoch must be an exact `int`:** `bool` and `int` subclasses fail the check.
- **Rejected before the `try`:** the `TypeError` is raised outside the `try`, so the `finally: store.release(lease)` (`:249-250`, `:361-362`) never sees a malformed value. Nothing is read, appended or passed to the clock, controls or runner first.

**(A2) `_persist` acknowledgement: confirmed** (`:148-158`):
```python
committed = store.append(lease, anchor, updated[-1])
if type(committed) is StoreConflict:
    return Halted(HaltReason.store_conflict)
if type(committed) is not _ledger.AnchorOk:
    raise TypeError(...)
if type(committed.length) is not int or type(committed.head) is not str:
    raise TypeError(...)
expected_ack = _ledger.AnchorOk(len(updated), updated[-1].digest)
if committed != expected_ack:
    raise ValueError(...)
```
- The order is: exact conflict, then exact `AnchorOk`, then exact field types, then equality.
- By the time `!=` runs (the dataclass `__eq__` of `components/ledger.py:519-522`), both sides hold only exact `int`/`str` fields, so a subclass `__eq__` can't spoof it.
- `_ledger.AnchorOk` is the same class `ports.py:11` re-exports, which is what the fake returns (`fakes.py:19,86`). Every component name used exists.

**(A3) The four commit points: confirmed.** A `TypeError` or `ValueError` from `_persist` propagates out of each point, and the only cleanup in its way is the single `finally`, which tries to release the validated lease once:

| Commit point | Where it fails | What can no longer happen |
|---|---|---|
| `Started` | `_start_empty:230`, before `return StartOk(stored[1])` at `:235` | No `StartOk` |
| Recovery `crash` | `_recover:267` | `_dispatch` (`:360`) is never reached, so no `Assigned` append and no runner call |
| `Assigned` | `_dispatch:373`, before `self.runner.run(assigned)` at `:376` | No runner call, no outcome append |
| `Outcome` | `_complete:396`, before `return Ran(...)` at `:399` | No `Ran`; no further append exists in the code |

No path catches these exceptions.

## (B) Previously accepted behaviour

- **E1–E12 unaffected: confirmed.** None of the store doubles in `test_cycle.py` would now be rejected:
  - `_ObservedStore` (`:132-161`), `_ReadRaceStore` (`:1086`) and `_RaisingReadStore` (`:1199`) pass `acquire` and `append` results straight through from the fake.
  - The fake returns exact `Lease(int)` (`fakes.py:50-52`) and exact `AnchorOk(len(self._records), record.digest)` (`:86`).
  - That reply always equals `expected_ack`: `_extends` requires `record.seq == length` (`:70`), so after the append the stored length is `seq + 1 == len(updated)`, and the record is `updated[-1]` itself.
  - The E8 `_Gate` rules aren't triggered by anything R1 adds.
- **No date arithmetic (A1.5): confirmed.** The diff (`r1-cycle.diff`) adds no `datetime` or `timedelta` expression and no `+` or `-`.
- **Scope:** `cycle.py` is exactly 400 lines, so the size trigger (more than 400) isn't hit.

## E13 and E14 traces

**E13, malformed acquisition** (`test_cycle_hardening.py:299-338`, both operations):
- `acquire_script` hands back the bad value and `_require_lease` raises `TypeError` before any read, clock or controls call (`_ObservedInputs.calls == []`) and before any release (`releases == []`).
- For `CountedLease`, building it with frozen `object.__setattr__` doesn't go through `__getattribute__`, and the exact-type short-circuit means `calls == []` holds.
- Defects it would catch:
  - checking `epoch` before the type: `calls == ["epoch"]`, and `None` gives `AttributeError` instead;
  - `isinstance(x, Busy)`: the Busy subclass returns busy instead of raising;
  - checking inside the `try`: `releases` would not be empty.
- **Positive controls:** `start` returns `StartOk(AnchorOk(1, d))` with `DIGEST` (same constant as E1), then `run_once` returns `Ran(X, X_OK, None)` with leases of epoch 1 and 2, each released once. The Busy test gives exactly one acquisition and leaves the holder intact.

**E14, append numbering:** after `reset_observations`, numbering is per operation. Append #1 is `Started`, the recovery `crash` or `Assigned`; append #2 is `Outcome` (`script_append:384`).
- **Not-stored variant:** the fake is untouched and the lease is still current, so release returns `Released()`.
- **Stored variant:** the real fake commits first (`assert type(actual) is AnchorOk` holds, because the lease and anchor are correct), then the reply is swapped.
- **Expected results per point:**
  - Recovery: `Ran(Y, Y_OK, X_CRASH)` with three appends, matching `test_cycle.py:293-297`.
  - Assigned: a bad reply stops it at one append with no runner call.
  - Outcome: two appends, and `runner.calls == (X,)`.
- **Clock:** `(T, T)` is enough on every path.
- Defects it would catch:
  - accepting the echoed anchor: it's an exact type but `AnchorOk(2, …) != AnchorOk(3, …)`, so it must raise `ValueError`;
  - comparing before the field-type checks: the spoof `__eq__` would record a call (`calls == []` asserted), and `AnchorOk(True, h)` at `Started` would compare equal to `AnchorOk(1, h)`;
  - treating a `StoreConflict` subclass as a conflict: it would return `Halted` instead of raising `TypeError`;
  - comparing an `AnchorOk` subclass without the exact check: dataclass eq returns `NotImplemented`, giving `ValueError` where the test expects `TypeError`;
  - a successful-path check by identity rather than value: `distinct_ack` covers it.

**Recovery after a stored but rejected `Assigned` ack** (`:594-607`):
- `append_script` is cleared once used, so `scripted_calls == 0` after the reset.
- The store holds `(START, X)` and no lease is held. The same runner still has its `OK` unused.
- The next cycle, with epoch 3, stores `X_CRASH`, `Y`, `Y_OK` and returns `Ran(Y, Y_OK, X_CRASH)` with `runner.calls == (Y,)`. All literal expectations match.

The positive, conflict and attempt-exhaustion controls (`:423-508`) all trace to their literal expectations as well.

## Findings

- **BLOCKING:** none.
- **SHOULD-FIX:** none.
- **NIT-1** (`test_cycle_hardening.py:308,569`): `assert error.type is exception` duplicates what `pytest.raises` already guarantees, except that it also rules out subclasses. It's harmless; it just reads as if it were the main check.
- **NIT-2** (`test_cycle_hardening.py:525-541`): `malformed_reply` builds every malformed value, including both spoof objects, for every kind. This is correct today because building them never calls `__eq__`. But a later change that compares those objects during setup would make `calls == []` fail for a reason that has nothing to do with the code under test. Building only the requested value would be sturdier.

VERDICT: GO
