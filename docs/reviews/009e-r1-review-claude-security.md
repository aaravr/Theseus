# 009e security remediation R1, review: security (Claude Goldfish)

**Candidate:** R1 tests `84a766d` and R1 production change `f900338` (both Codex), operator gates `6b2c7bf`. Every reviewed file is byte-identical to its committed revision, and the input manifest was unchanged after the review.

**Session:** fresh, stateless, read-only; `claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`, stdin closed, run in a scratch input folder with no repository access beyond those copies.

**Exposure:** the reviewer received the R1 specification, the round-1 **security** review (source of S1 and S2), the deferred-obligations list, the brief, addendum A1 and the R1 gate report. It did not receive the round-1 correctness or craftsmanship reviews. This is the single bounded R1 review round; no repair round is authorised.

**Run details:** 2026-12-29T10:39:50Z–2026-12-29T10:42:40Z. cost USD 0.7970 (as reported by the CLI); output tokens 15326; cache-read 281699; cache-write 54257; duration 164237 ms. Evidence: `~/theseus-evidence/codex-logs/goldfish-009e-r1/`, with an input manifest.

Recorded verbatim; the operator did not filter it.

---

I found no blocking issues. All three parts of obligation (A) and both parts of (B) hold, S1 and S2 are fixed, and there are three NITs. This was a static review by reading only: nothing was run, and no file was changed.

# 009e R1: security review (Claude Goldfish)

## (A) R1 conformance

**(A1) The acquisition result is checked before use: confirmed.**

`cycle.py:107-109`:
```python
def _require_lease(lease: object) -> None:
    if type(lease) is not Lease or type(lease.epoch) is not int:
        raise TypeError("store acquisition must yield an exact Lease with an int epoch")
```

`start` (`cycle.py:243-250`):
```python
lease = store.acquire()
if type(lease) is Busy:
    return StartHalted("busy")
_require_lease(lease)
try:
    return _start_empty(store, lease, snapshot, increment, clock)
finally:
    store.release(lease)
```

`run_once` (`cycle.py:337-341`) has the same order: `acquire`, the exact `Busy` check returning `BusyResult()`, then `_require_lease(lease)`, then `try:` at `:341`, with `finally: self.store.release(lease)` at `:361-362`.

- **Order of checks.** `type()` reads the object's type directly and calls none of its methods. The `or` stops at `type(lease) is not Lease`, so `.epoch` is read only from an exact `Lease`. An exact `Lease` uses `object.__getattribute__`, and a value in its instance dict cannot act as a descriptor. `bool` and `int` subclasses fail `type(...) is not int`.
- **Nothing reaches the try/finally.** `_require_lease` raises before the `try`, so `release` is never called with an unvalidated value. No read, append, clock read or control read happens either.

**(A2) The commit acknowledgement is classified correctly: confirmed.**

`cycle.py:148-158`:
```python
committed = store.append(lease, anchor, updated[-1])
if type(committed) is StoreConflict:
    return Halted(HaltReason.store_conflict)
if type(committed) is not _ledger.AnchorOk:
    raise TypeError("store acknowledgement must be an exact AnchorOk")
if type(committed.length) is not int or type(committed.head) is not str:
    raise TypeError("anchor length and head must be exact int and str")
expected_ack = _ledger.AnchorOk(len(updated), updated[-1].digest)
if committed != expected_ack:
    raise ValueError("store acknowledgement does not match the proposed extension")
return updated, committed, facts
```

**Both sides of the comparison are exact.**
- `committed`: its class and both fields have already been checked.
- `expected_ack`, built in-process:
  - `len()` of an exact tuple is an exact `int`;
  - `updated[-1].digest` comes from `hashlib…hexdigest()` (`ledger.py:537`, `:646`), which is an exact `str`.

`AnchorOk` is a plain frozen dataclass (`ledger.py:519-522`). Its generated `__eq__` first checks `other.__class__ is self.__class__`, then compares the fields. So `!=` only ever compares exact `int`s and exact `str`s. A wrong type raises `TypeError`, and a wrong value raises `ValueError`.

**(A3) All four commit points stop at an unrecognised acknowledgement: confirmed.**

| Commit point | Where | What stops |
|---|---|---|
| `Started` | `_persist` raises inside `_start_empty` (`:230`) | The exception propagates, so `StartOk(stored[1])` at `:235` is never reached. `start`'s `finally` (`:249-250`) releases once. |
| Recovery `crash` | `_recover` `:267` raises | `run_once` never reaches `_history`, `next_step` or `_dispatch` (`:355-360`), so there is no `Assigned` append and no runner call. |
| `Assigned` | `_dispatch` `:373` raises | Raises before `self.runner.run(assigned)` at `:376`, so no outcome append. |
| `Outcome` | `_complete` `:396` raises | `Ran(...)` at `:399` is never reached. The runner was called once, before this point. |

There is no `except` in any of these frames. In `run_once`, the exception passes through the single `finally` at `:361-362`, which releases the validated lease once. If that `release` itself raises, its exception replaces the original one, which keeps the earlier A1.2 behaviour and swallows nothing.

## (B) Impact on previously accepted behaviour

**The E1–E12 tests still pass for a conforming store: confirmed.** All of `test_cycle.py` was read; the excerpts below are the test doubles.
- **The test doubles all pass port results straight through from the fake.**
  - `_ObservedStore` (`test_cycle.py:132-161`): `acquire` and `append` just call `super()`.
  - `_ReadRaceStore` (`:1086`) and `_RaisingReadStore` (`:1199`) override only `read`.
  - There are no mocks and no other `acquire` or `append` overrides.
- **The fake's `acquire` returns an exact `Lease` with an exact `int` epoch:** `Lease(self._epoch)` with `self._epoch += 1` (`fakes.py:50-52`).
- **The fake's `append` returns an exact `AnchorOk` equal to `expected_ack`:** `AnchorOk(len(self._records), record.digest)` (`fakes.py:85-86`).
  - It commits only when `_extends` holds: `expected.length == len(records)` and `record.seq == length` (`:67-72`).
  - The cycle's `anchor.length` is `len(log)`: it comes from `IntegrityOk(len(log), …)` or from an earlier validated acknowledgement.
  - So the fake's length equals `len(updated)`, and its head equals `updated[-1].digest`.
- **Refusals are exact.** The fake's refusals (E9 (c) and (e), `conflict_next`) return an exact `StoreConflict()`.
- **No double's results are now rejected.**

**A1.5: confirmed.** The diff (`r1-cycle.diff`) adds 14 lines and deletes none. It introduces no `datetime` or `timedelta` expression. The only arithmetic it adds is the unary integer index `updated[-1]` at `:155`. Because nothing was deleted, every FP-001 exact-type check (`_read`, `_snapshot_controls`, `_require_snapshot`, `_valid_now`) is untouched.

## Security dimension

**What checks out:**
- **S1 is fixed.** The success branch is now positively classified, so `None`, `False`, `NotHeld()`, `Released()` or a `StoreConflict` subclass can no longer lead to a runner call or a `Ran`/`StartOk`.
- **S2 is fixed.** Any value other than an exact `Busy` or a valid exact `Lease` raises `TypeError` before the `try`, and is never passed back to the store.
- **No overridable hook runs before the exact type is known.** No attribute access, `__eq__`, `__bool__` or `__len__` reaches an unrecognised value first.
- **Fail-closed on every new path.** Nothing is defaulted, no new `except` is added, and every error propagates.
- **No false success.** A wrong type or value always raises instead of returning a result.
- **No new overclaims.**
  - The R1 code messages and the hardening docstring (`test_cycle_hardening.py:5-7`) claim neither durability nor epoch freshness.
  - The existing "Success acknowledges durability" (`ports.py:72`) states the store's obligation and is unchanged.

**The E13/E14 fixtures do catch the defects they target:**
- **`CountedLease`** (`test_cycle_hardening.py:229-235`, `:333-338`):
  - code that read `.epoch` before checking the type would record a call;
  - `isinstance` would accept the subclass and then read `.epoch`;
  - building the frozen dataclass sets fields with `object.__setattr__` and records nothing, so `calls == []` is a valid baseline.
- **`SpoofLength` and `SpoofHead`** (`:352-367`):
  - without the field type checks, the dataclass `__eq__` would call the spoofed `__eq__`, which returns `True`, so no exception is raised and the test fails twice (`pytest.raises` and `calls == []`);
  - a field-wise `!=` uses the inherited `int.__ne__`/`str.__ne__` and raises `ValueError`, which `error.type is TypeError` (`:569`) also catches.
- **`AnchorOk(True, …)`** at the `Started` point (expected length 1) separates a missing exact-`int` check from a value check. At the other points, the required `TypeError` versus `ValueError` makes the same distinction.
- **`_AnchorSubclass`** would otherwise reach a `ValueError`, which the required `TypeError` excludes.
- **Script numbering is right.** For `outcome` the scripted append is number 2 (`:384`), which is the second write after `X`.
- **The downstream checks are complete.** `assert_writes` checks the number of appends and the one release that returns `Released()` with no lease left afterwards (`:160-182`). `assert_stopped_at` checks runner calls per point (`:463-494`).

## Findings

**NIT-1: E13 (c) does not cover special-method hooks.**
- **Evidence:** `test_cycle_hardening.py:229-235` instruments only `__getattribute__`.
- **Gap:** Python looks up `__bool__`, `__len__` and similar implicitly, on the type, bypassing `__getattribute__`.
- **Failure scenario:** a future change adds `if not lease:` before `_require_lease`. A `Lease` subclass defining `__bool__` would then run adapter code before its type is known, and E13 (c) would still pass.
- **Status:** the current code has no such operation (`cycle.py:243-246`, `:337-340`). This is a gap in regression strength only.

**NIT-2: the validated acknowledgement object is the store's own object, not one built by the application.**
- **Evidence:** `cycle.py:158` returns `committed`, and `:235` returns `StartOk(stored[1])`. `release` then runs in the `finally` at `:249-250`.
- **Failure scenario:**
  1. A hostile store keeps a reference to its acknowledgement.
  2. During `release`, it runs `object.__setattr__(ack, "length", …)`.
  3. The caller receives a `StartOk.anchor` that no longer equals the value that was checked.
- **Impact:** inside a cycle, the anchor only goes back to the same store, so the effect is limited to the `StartOk` report. It is no worse than before R1, and it is like the residual `object.__setattr__` case in FP-001.
- **Fix:** return `expected_ack`, the object the application built, instead of `committed`.

**NIT-3: a malformed exact instance raises `AttributeError`, not `TypeError`.**
- **Evidence:** `cycle.py:108` (`lease.epoch`) and `:153` (`committed.length`).
- **Failure scenario:** `object.__new__(Lease)` has no `epoch`, so it raises `AttributeError`. That still happens before the `try`, with no release, so it is fail-closed. The `AnchorOk` case raises inside the `try` and still releases once.
- **Gap:** this departs from the letter of R1.2 (3) and R1.3 (3), "raise `TypeError`". No other behaviour changes, and E13/E14 do not test it.

VERDICT: GO
