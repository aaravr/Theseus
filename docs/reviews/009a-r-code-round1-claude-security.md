# 009a-R code review — Security, round 1 (Claude Goldfish)

Fresh headless Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence --strict-mcp-config --output-format json`) in a scratch folder holding only the remediation brief, approval record, ledger brief, obligations record, baseline (d13eabe), candidate diff 7779a56..222bb3b, commit-order log and the candidate files; `ledger-before.py` (ae3769b) was added for contract comparison, beyond the brief's materials list (disclosed). Three dimensions ran in parallel, 2026-12-28T22:35:43Z–22:39:32Z. Cost $0.60; duration 106 s; output tokens 9,972; cache read 162,060; cache write 46,147. Evidence: `~/theseus-evidence/codex-logs/goldfish-009ar-code-r1/`. Recorded verbatim; the operator did not filter it.

---

No blocking findings: M1 and L1 are closed with no residual bypass I could find, and the new time codec is fixed-position, total and fails closed. I read the materials only and executed nothing.

## What I checked

**M1: one immutable record sequence**
- `_require_log` (`files/ledger.py:482-484`) checks `type(log) is not tuple` and raises `TypeError`. It is the first statement of `verify_internal` (`:504`) and `verify_anchored` (`:530`).
- `fold` reaches it through `verify_internal` (`:552`) before anything is iterated. `append` reaches it through `fold` (`:578`) before it encodes or reads anything.
- Iterators, generators, lists, `None`, plain tuple subclasses and subclasses that override `__iter__` all raise before any record is read.
- `fold` verifies (`:552`) and decodes (`:556`) the same exact tuple. Iterating a built-in tuple runs no user code, and every `Record` is checked to be the exact type with exact-type fields (`:487-492`).
- Between verifying and decoding there is no callback to caller code: only the ledger's own JSON hooks, `hashlib` and frozen dataclasses run. So without in-process concurrent mutation, which is outside the threat model, there is no time-of-check/time-of-use window.
- `append` extends the same tuple: `log + (record,)` and `log[-1]` (`:587-589`).
- X1 and X2 cover all four functions. The `HostileTuple.iterated` check proves `__iter__` is never called.

**L1: canonical time and append/replay equality**
- `_valid_at` (`:180-187`) checks, in order: exact `datetime`, year range, `type(at.tzinfo) is timezone`, and only then `utcoffset()`.
  - `timezone` cannot be subclassed and its offset is fixed, so no caller-supplied `utcoffset` is ever called.
  - The `VaryingOffset` and `ZeroOffset` cases in X3 are rejected before any offset is read.
- Dropping the old `try/except` around `utcoffset` is sound, because an exact `timezone` cannot raise there.
- The time-order comparison at `:238` now only sees `timezone`-aware values: the event's from validation, and `facts.last_at` from ledger-produced `Facts`.
- `append` encodes first, then applies `decode(payload)`, then stores that same `payload` (`:580-589`).
  - The event that is applied is exactly the event that is stored. That makes the returned `Facts` equal to `fold` of the returned log, including `last_at.tzinfo is timezone.utc`.
  - The PEP 495 `fold` attribute and named zero-offset zones are normalised the same way.
  - If decoding ever failed after encoding succeeded, `apply` would get `Rejection.malformed`, which is not a valid event, and return `Rejected(malformed, facts)`. That fails closed.
- Precedence for malformed proposals is unchanged: `encode` raises `MalformedEvent`, which becomes `Rejected(malformed, facts)` with the same `facts` as before.

**R7: the time codec**
- `_format_at` (`:333-337`) uses integer format specs with fixed widths. These ignore locale (only the `n` presentation type reads it) and never look at `tzinfo`. For years 2000–9999 the output is byte-identical to the old `strftime` format, and it is only called after `_valid` has passed.
- `_parse_at` (`:340-357`) accepts only `YYYY-MM-DDTHH:MM:SS.ffffffZ`:
  - It requires an exact `str` of length 27 and literal, case-sensitive separators at fixed positions.
  - It requires the joined digit fields to pass both `isascii()` and `isdigit()`. That excludes the forms `int()` would otherwise accept: signs, whitespace, `_`, and non-ASCII digits such as Arabic-Indic, full-width or superscript.
  - Out-of-range fields (month 13, February 30, hour 24, second 60, year 0000) are turned from the constructor's `ValueError` into malformed. Years 1000–1999 construct, then fail `_valid`.
  - The canonical re-encode check is kept (`:432`), so no ambiguous or alternative spelling can be accepted.
- Nothing reads the environment, locale or TZ: no `strftime`, `strptime`, `_strptime` or `tzset` remains.

**Decoding stays total**
- In `decode` (`:413-434`), every parse step is inside the `try`.
- `_valid` and `encode` now run outside the `try` (`:432`), but on a decoded event they cannot raise:
  - Every field check tests the exact type first.
  - `_text` catches lone surrogates.
  - `encode` only serialises after `_valid` has passed, and the values are only `str`, `int` and `None`.
- The `_event_from_object` key-set check guarantees that `obj["at"]` exists and that `cls(**obj)` cannot raise `TypeError`.

**No new attack surface compared with `ledger-before.py`**
- The `_EVENTS` tuple is immutable.
- The integer bound now uses one shared definition, with the same token logic as before.
- The digest preimage, the canonical bytes and the order of the integrity checks are unchanged.
- The only behaviour changes are for inputs outside the contract.
- Process checks: the interval touches only `ledger.py` and the new test file, the tests were committed before the code (22:32 and then 22:35), and `test_ledger.py` is unchanged.

## BLOCKING

None.

## SHOULD-FIX

None.

## NIT

1. **A new import, contrary to the brief's wording.** `files/ledger.py:12` adds `from typing import TypeGuard, get_args`, while the brief (`brief.md:115`) says "The new code needs no new import."
   - `typing` is on the production allowlist (`ledger-brief.md:269`) and is pure, so this has no security effect and breaks no boundary.
   - It does contradict the brief's statement, which matters if someone later reads that statement as a rule. The approval record should note it.
2. **The `apply` precondition docstring is slightly understated.** `files/ledger.py:229-230` names only `IndexError` for hand-built `Facts`. A hand-built `Facts` whose `last_at` is naive raises `TypeError` at `:238`. One whose `last_at` carries a custom `tzinfo` runs that caller's code during the comparison.
   - This is outside the stated precondition ("EMPTY or ledger-produced Facts") and behaves the same as `ledger-before.py:192`, so it is not a regression. The docstring could say "may raise" without naming one exception type.

VERDICT: GO
