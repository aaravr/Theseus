# 009e code review, round 1: security (Claude Goldfish)

**Candidate:**
- tests `18370d7` and production code `b90b049` (both Codex);
- operator gates `06365ac`.

Every reviewed file is byte-identical to the committed revision.

**Session:** a fresh, stateless, read-only session. The command was `claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`, with stdin closed, run in a scratch input folder. The reviewer had no repository access beyond those copies.

**Exposure:** the reviewer received the operator gate report, the accepted brief and the addendum. It did **not** receive any earlier review of this code; this is round 1.

**Run details:** 2026-12-29 09:20:21Z–09:25:19Z. cost USD 1.4611 (as reported by the CLI); output tokens 24783; cache-read 489216; cache-write 108444; duration 255658 ms. Evidence: `~/theseus-evidence/codex-logs/goldfish-009e-code-r1/`, with an input manifest.

Recorded verbatim; the operator did not filter it.

---

I found no blocking issues. Both mandatory obligations are satisfied. There are two should-fix and three nit findings. I reviewed all four production files, the tests, and the pinned components by reading only; nothing was run.

## Mandatory obligation (A): A1.3 structural requirement

`candidate/application/config.py:74-79`:
```python
74 def load_config(raw: object) -> ConfigSnapshot | ConfigError:
75     """Accept only the exact external schema and validate its snapshot."""
76     if type(raw) is dict:
77         snapshot = _load_fields(raw)
78     else:
79         return ConfigError("raw")
```
- **Line 76 comes first.** After argument binding, `type(raw) is dict` is the first operation involving `raw`. `type()` reads the object's own type directly, so it calls none of `raw`'s methods, including `__class__`, `__getattribute__`, `__len__` and `__bool__`. The only line before it is the docstring.
- **Rejection is immediate.** For any other type, line 79 returns `ConfigError("raw")` and does nothing else. On that path there is no `dict(raw)`, no `isinstance` or `Mapping` dispatch, no `len`, `in`, truthiness, indexing, unpacking or attribute access.
- **Mapping work happens only after the check passes.** It is confined to `_load_fields` (`config.py:58-71`), which is called only from line 77. There, the key-type scan (`:58`), the key-set comparison (`:60`) and the value reads (`:63`, `:67`) all run on an object already confirmed to be an exact `dict`.

**Satisfied.**

## Mandatory obligation (B): A1.5 inventory of `datetime` and `timedelta` expressions

**`ports.py`**
- `:8` imports the `datetime` class (no instance).
- `:91` uses `-> datetime` as an annotation only.
- There is no `+` or `-` in the file.

**`config.py`**
- `:10` imports the `timedelta` class.
- `:121` creates a `timedelta` with `timedelta(seconds=seconds)` and passes it straight to `RoutingConfig`. There is no `+` or `-` anywhere in `build` (`:101-124`).
- `:129` sets `duration = config.routing.cooldown`, which is a `timedelta`.
- `:131-132` read `duration.days`, `.seconds` and `.microseconds`, which are all `int`.
  - The `+` at `:131` is int plus int.
  - The `+` at `:132` is int plus int.
- There is no `datetime` value in the file.

**`cycle.py`**
- `:9` imports the `datetime` and `timezone` classes. `:182` uses `timezone.utc`, which is a tzinfo object, not a datetime or timedelta.
- `:179-184` `_valid_now(value)`: `value` may be a `datetime`. It reads `.tzinfo` and `.year` (an int).
- `:189` `now = clock.now()`. At `:192`, `now < facts.last_at` is a comparison.
- `:213` `now = clock.now()`. At `:216`, `now` is passed to `Started(...)`.
- `:244` and `:252` pass `now` into `Outcome(...)`.
- `:266` passes `event.at` into `CooldownStarted`.
- `:278` reads `entry.at`.
- `:294` compares `derived[index].at <= entry.at`.
- `:335`, `:338` and `:343` pass `now` along.
- `:375` and `:379` pass `at` into `Outcome(...)`.
- Every `+` or `-` in the file is integer-only:
  - `:296` `index += 1`;
  - `:143` the unary `-1` index in `updated[-1]`.
  - The slices at `:292` and `:298` contain no arithmetic.
- `cycle.py` never reads `.cooldown` and never handles a `timedelta`.

**`fakes.py`**
- `:8` imports the `datetime` class. `:145` uses it as an annotation.
- `:148` `iter(times)` and `:151` `next(self._times)` return scripted instants unchanged.
- Every `+` or `-` is integer-only:
  - `:50` `self._epoch += 1`;
  - `:66` the `-1` index.

**Result:** none of the four files adds a duration to an instant or subtracts one from an instant. None of them even subtracts one instant from another. The only instant arithmetic is in the pinned component, `routing.py:208` (`at - start < cooldown`), which subtracts two instants and is safe as A1.5 describes.

## Security dimension: what checks out

- **Exact-type checks at every boundary (FP-001), each before any inspection:**
  - store reads in `start` and `run_once`: `cycle.py:109-111`, before `verify_internal`, `if log` and `fold`;
  - both control snapshots: `cycle.py:159-164`;
  - outer `raw`: `config.py:76`;
  - roster: `config.py:68` before the one `tuple(...)` copy at `:71`, with item checks at `:113`;
  - numbers, including `bool` and `int` subclasses: `config.py:45-50`;
  - `ConfigSnapshot`: before `acquire` in `start` (`cycle.py:230`), in `AdvanceIncrement.__post_init__` (`:320`) and again in `build` (`config.py:103`). The `build` check also catches an `object.__setattr__` swap of `self.snapshot`.
- **Each value is read once and passed on as the same object:**
  - the read tuple flows `_load` → `_recover`/`_persist` → `_history`/`next_step`;
  - `pc` goes to `next_step` as the same object;
  - the roster is copied once, and `build` checks and uses that one tuple.
- **No mutable configuration alias reaches a port.** `config` lives only in `run_once`'s frame and goes only to `digest` and `next_step` (`cycle.py:332-343`). Ports receive only ledger events, `Lease` and `AnchorOk`. The roster tuple shared with the snapshot holds only exact ASCII `str`, which is immutable.
- **Recovery is authorised only by the fenced commit.** `recovered` is set only after `_persist` succeeds (`cycle.py:254-257`). A read only produces a candidate.
- **Ordering before writes is as the brief requires.** The controls snapshot, build, binding and clock all happen before the first write (`:331-338`). The runner is called only after the `Assigned` append returns (`:359-362`), and `Ran` is returned only after the outcome append (`:382-385`), subject to SHOULD-FIX S1.
- **Fail-closed behaviour:**
  - The only `except` clauses are narrow: `LedgerRejection` → `integrity` (`cycle.py:124`), and constructor `ValueError`/`TypeError` → `ConfigError` (`config.py:96`, `:118`, `:123`).
  - Nothing is clamped or defaulted.
  - Every acquired lease has exactly one `release`, in a `finally` entered right after the `Busy` check (`:234-237`, `:327-348`).
- **Cooldown domain is checked before conversion.** `1 <= seconds <= 252_455_616_000` (`config.py:51`) runs before `timedelta(...)` (`:121`), both in `load_config` and in `build`. There is no lower-bound constant.
- **Digest encoding matches the brief.** It uses `sort_keys`, separators `(",", ":")`, `ensure_ascii`, UTF-8, lowercase SHA-256 hex, an exact integer for microseconds and roster order (`config.py:129-143`).
- **Imports stay within the allowlist,** with no I/O, no dynamic code and no reflection. `typing.cast` (`fakes.py:60`) does nothing at runtime.
- **The fake keeps the contract and doesn't weaken it:**
  - lease checks use object identity, so a forged equal `Lease` is refused (`fakes.py:81`, `:94`);
  - commits check the lease, the anchor and the extension together (`:63-86`);
  - a scripted `release` failure raises before any state change (`:90-93`), as A1.2 requires;
  - it has no time source, and its docstring (`:3-4`, `:25-27`) does not claim finite expiry.
- **Tests E7, E11 and E12** use counters held outside the input, and each case required by A1.3 is present.
  - "Unconsumed" is asserted with `next(...)`, and "zero calls" with every counter empty after the call.
  - The limitation the addendum accepts is stated, not overclaimed (`test_cycle.py:1660-1662`).
  - E7 runs both with and without an open assignment (`:684`).
  - E9 (g) never claims that the lease ends without `expire`.

## Findings

**SHOULD-FIX S1: anything except an exact `StoreConflict` counts as a store acknowledgement.**
- **Evidence:** `cycle.py:143-146` (`if type(committed) is StoreConflict: … return updated, committed, facts`). The exact-type check guards the failure branch instead of the success branch.
- **Failure scenario:** a defective adapter returns `None`, `False`, `NotHeld()` or a `StoreConflict` subclass from `append` without storing anything.
  - At `:362` the cycle runs the runner with no durable write-ahead record.
  - At `:385` it returns `Ran` for an outcome that was never recorded.
  - `StartOk(stored[1])` (`:223`) would also report that bad value as the anchor.
- **Why it is not blocking:** a conforming store must return exactly `AnchorOk | StoreConflict` (contract item 3). The brief does not name this as an FP-001 boundary. A store that lies by returning a well-formed `AnchorOk` cannot be stopped by any type check.
- **Fix:** require `type(committed) is AnchorOk and committed == AnchorOk(len(updated), updated[-1].digest)`. Otherwise raise `TypeError`, treating it as an adapter defect in the same way as `_read`.

**SHOULD-FIX S2: the `acquire` result is not checked to be a `Lease`.**
- **Evidence:** `cycle.py:231-233` and `:324-326` reject only an exact `Busy`. Every other value is treated as a lease, and `release` is attempted on it.
- **Failure scenario:** a defective adapter returns a `Busy` subclass or `None` while another holder is valid. The cycle goes on to read, and authority now depends entirely on the store's fence.
- **Why it is not blocking:** the value only ever goes back to the store, which does the fencing.
- **Fix:** `type(lease) is not Lease` → raise `TypeError`, before the `try` block.

**NIT N1: the runner result is not type-checked.**
- **Evidence:** `cycle.py:378-381` reads `result.exit_class` and `result.verdict` without first checking `type(result) is RunResult`.
- **Effect:** this is fail-closed in practice. A missing attribute raises `AttributeError`, and the ledger validates the values. Still, any object with those two attributes is accepted.

**NIT N2: `assert_unread` proves nothing for the plain-list case.**
- **Evidence:** `test_cycle.py:667-670`, as called at `:700` and `:1432`. For `kind == "list"` the `calls == []` check is trivially true.
- **Effect:** this is not an overclaim against the addendum, because E11 does not require the list to be shown unread. But the helper's name suggests more than it shows (see FP-001's note on precision for plain lists).

**NIT N3: the fake's test hooks are public on the store class.**
- **Evidence:** `fakes.py:108-114`. `read_next` and `fail_release_next` go beyond the brief's two named hooks.
- **Effect:** they are needed for E9 (g) and E11, and are acceptable in the adapter ring. They should never be part of a production adapter's interface.

VERDICT: GO