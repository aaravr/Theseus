---
status: done
coder: codex
reviewer: claude
round: 1
---
# 009a-R · Ledger remediation (uncredited)

**Authority and roles:**
- **Authority:** Z0's decision of 2026-12-28, which approved the bounded remediation scope R1–R7 (`docs/reviews/009a-r-approval-z0.md`).
- **Brief author:** Claude.
- **Coder:** Codex, in read-only sessions: tests first, then code.
- **Reviewer:** Claude, in fresh Goldfish contexts, one each for **correctness**, **security** and **craftsmanship**. This is elevated risk (baseline §6), and all three dimensions are required for acceptance.
- **Budget:** at most two review rounds with one repair. A second CHANGES escalates to Z0.

**Provenance:**
- **Branch:** `feature/009a-ledger-remediation`, from `9705064`.
- **Subject:** `drafts/assurance/ledger/ledger.py` at `ae3769b`. It was statically accepted at `fb781b7`. Its GO and every later finding are preserved unchanged as research evidence.
- **Contract:** `docs/increments/009a-successor-ledger.md`, the ledger brief. It still governs every rule not changed here.
- **Obligations and scope:** `docs/reviews/009a-successor-ledger-obligations.md`.
- **Baseline:** `docs/architecture/craftsmanship-baseline.md` at `d13eabe`.

**Standing rules:**
- No agent executes repository code or tests.
- No agent pushes, opens a PR or publishes anything.
- Nothing claims executable verification, admission, clearance or V-closure.
- No component that depends on the unresolved ledger defects receives trusted admission.

## Goal

Fix the ledger's material integrity and determinism defects and its two complexity violations. **Preserve the public contract.**

**What stays the same:**
- every public name and signature;
- the event schema;
- the canonical bytes;
- the digest preimage;
- the `Rejection` members and their order of precedence;
- the result of every input inside the contract.

**What changes:** only inputs outside the contract (a non-tuple log, or a timestamp whose `tzinfo` isn't `datetime.timezone`) now fail closed. Existing logs keep their bytes and digests.

There is no speculative refactoring. Every change below traces to a recorded obligation.

## Changes

### R1 · One immutable record sequence (M1)
- `verify_internal`, `verify_anchored`, `fold` and `append` require `type(log) is tuple`. Anything else, including tuple subclasses, iterators, generators, lists and `None`, raises `TypeError` before any record is read.
- `fold` verifies and then decodes **the same exact tuple**. `append` folds and extends that same tuple.
- Docstrings state this.

### R2 · Canonical time and append/replay equality (L1)
- An event's `at` is valid only if all of these hold:
  - `type(at) is datetime`;
  - the year is 2000–9999;
  - `type(at.tzinfo) is timezone` (the standard library's final class);
  - `at.utcoffset() == timedelta(0)`.

  Any other `tzinfo` (a custom subclass, `ZoneInfo`, a hostile object) makes the event malformed. `encode` raises `MalformedEvent` and `apply` returns `Rejected(malformed, facts)`.
- `append` applies `decode(encode(event))`, the event it stores, not the caller's object. So the `Facts` it returns always equal `fold` of the log it returns.

### R3 · Cohesive decomposition of `apply` and `_valid` (CO-1, CO-2)
Reduce complexity by **domain responsibility**, not by extracting small helpers to hit the metrics:
- **`apply`** keeps the common guards (validity, started, time order) and dispatches by event kind to one transition per event:
  - start;
  - assignment, which owns rules 5–9 and the step and coder effects;
  - outcome, which owns rules 10–14 and the outcome, verdict and completion effects.
- **`_valid`** becomes a common time check plus one validator per event kind.
- The order of rejection precedence is unchanged.

Each function must be within the §5 maxima. A helper is justified only by naming a ledger concept, not to satisfy a metric. The existing E1 (`decode`) and E2 (`verify_internal`) exceptions may stand, or lapse if R7 or R1 simplifies those functions.

### R4 · Regression tests (written first)
These go in a **new** file, `drafts/assurance/ledger/tests/test_ledger_remediation.py`. `test_ledger.py` stays **unchanged** as the behavioural oracle.

**Required tests**, each with a positive control and a denial:

| Test | Positive control | Denial |
|---|---|---|
| X1 iterator exhaustion | `fold` of an exact tuple gives the literal `Facts` | `fold(iter(log))`, a generator, `verify_internal(iter(log))`, `verify_anchored(iter(log), …)` and `append(iter(log), e)` each raise `TypeError`. None returns `EMPTY` or `IntegrityOk`. |
| X2 tuple subclass | The same records as an exact tuple fold normally | A `tuple` subclass whose `__iter__` yields a different, valid chain from its stored items raises `TypeError` in all four functions. So does a plain tuple subclass. So do a `list` and `None`. |
| X3 unsupported timezone | `timezone.utc` and `timezone(timedelta(0))` are valid, and their encodings are identical | A custom `tzinfo` with offset zero, and a `tzinfo` whose offset changes between calls, make `encode` raise `MalformedEvent` and `apply` return `Rejected(malformed, facts)`. `append` doesn't store them, and `time_regression` can't be bypassed. |
| X4 append equals replay | For a five-event history, every intermediate result of `append` equals `fold` of its log, including `last_at` with `tzinfo is timezone.utc` | n/a |
| X5–X10 (RO-1..RO-6) | year 2000 and 9999; roles `coder` and `reviewer`; all six exit classes; verdicts `GO`, `CHANGES` and `None`; a 64-character lowercase hex digest; a one-character `increment` | year 1999 and 10000 (where constructible); role `Coder` and `""`; exit class `OK` and `quota ` (trailing space); verdict `go` and `""`; 63 and 65 characters and uppercase hex; empty `increment` |
| X11 time codec (R7) | The encoded `at` of `datetime(2000,1,1,0,0,0,0,utc)` and `datetime(9999,12,31,23,59,59,999999,utc)` are the literal 27-character strings | `decode` rejects as malformed: a lowercase `t` or `z`; non-ASCII digits (for example `"٢٠٢٦"`); a missing fraction; a month of 13; February 30 |

**Test rules:**
- Expected values are literals or are recomputed from the brief's rules, never by calling the code under test on the same input.
- Test imports stay within the ledger brief's test allowlist.

### R5 · Contract docstrings (L3, L4)
- Every public function states its precondition: an exact tuple log, or ledger-produced `Facts` for `apply`. It also states what it returns, what it raises and its limits.
- The module docstring no longer overstates purity.

### R6 · One definition per rule (duplication)
Each rule has one definition, shared by validation, decoding and application:
- the integer bound;
- the event-class set;
- the role, exit-class and verdict vocabularies;
- the "step completes" predicate.

`_EVENTS` becomes immutable.

### R7 · Pure time codec (L2)
Replace `strftime`/`strptime` with a fixed-position ASCII formatter and parser:
- They produce **identical bytes**.
- The parser accepts only `YYYY-MM-DDTHH:MM:SS.ffffffZ`: ASCII digits at fixed positions, with `-`, `T`, `:`, `.` and `Z` literal and uppercase.
- The parser builds `datetime(..., tzinfo=timezone.utc)` and maps a constructor `ValueError` to malformed.
- The canonical re-encode check stays.

No environment, locale or TZ access remains.

## Boundaries

- **Production imports:** unchanged from the ledger brief. The new code needs no new import.
- **Location:** only `drafts/assurance/ledger/ledger.py`, the new test file, and this brief's front matter.
- **Out of scope:**
  - L5, Unicode provider identity: a constraint on 009c.
  - The security assessment's non-material items: O(N²) append, exception values, import-probe gaps (beyond R7) and `kind` enums.
  - Any change to 009b.

## Review and Done when

**Review materials:** each Goldfish gets only:
- this brief;
- the approval record;
- the ledger brief;
- the obligations record;
- the baseline;
- the candidate interval diff, from the approval commit (exclusive) to the last implementation commit;
- `git log --reverse --name-status` for that interval;
- the full candidate files.

**`done` means statically accepted only.** All of these must hold:
1. The tests were committed before the code.
2. `test_ledger.py` is unchanged.
3. The interval touches only the locations above.
4. Correctness, security and craftsmanship each return GO with no blocking finding, recorded verbatim. Any exception is independently approved.
5. The standing rules held throughout.
6. Executable verification and assurance admission are recorded as pending.
