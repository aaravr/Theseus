# 009a-R code review — Correctness, round 1 (Claude Goldfish)

Fresh headless Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence --strict-mcp-config --output-format json`) in a scratch folder holding only the remediation brief, approval record, ledger brief, obligations record, baseline (d13eabe), candidate diff 7779a56..222bb3b, commit-order log and the candidate files; `ledger-before.py` (ae3769b) was added for contract comparison, beyond the brief's materials list (disclosed). Three dimensions ran in parallel, 2026-12-28T22:35:43Z–22:39:32Z. Cost $0.83; duration 139 s; output tokens 14,187; cache read 223,707; cache write 63,011. Evidence: `~/theseus-evidence/codex-logs/goldfish-009ar-code-r1/`. Recorded verbatim; the operator did not filter it.

---

No blocking findings in the correctness dimension. Everything here comes from reading the files; nothing was executed.

## 1. Public contract preserved (`ledger.py` against `ledger-before.py` and `test_ledger.py`)

I compared the two versions side by side and found no change to anything inside the contract.

- **Public names and signatures:** unchanged. The public classes (events, `Facts` and its parts, `Rejection`, `Record`, the result and error types) and the functions `apply`, `encode`, `decode`, `verify_internal`, `verify_anchored`, `fold` and `append` keep their names, fields, field order and parameters. Only docstrings and private annotations were added.
- **`Rejection` members** (`ledger.py:117-133`): identical, in the same order.
- **Digest preimage** (`ledger.py:474-479`): byte-identical to `ledger-before.py:350-355`.
- **Canonical bytes:** `_format_at` (`ledger.py:333-337`) gives the same output as `strftime("%Y-%m-%dT%H:%M:%S.%fZ")` for every year from 2000 to 9999: zero-padded fixed widths, 6-digit microseconds and a literal `Z`. The JSON call is unchanged (`:372-374`).
- **Decode acceptance:** the old and new parsers accept the same set of canonical 27-character strings. Anything non-canonical is still rejected by the re-encode check (`:432`). `_valid` and `encode` now sit outside the `try` block (`:432`), but neither can raise on an event built from JSON:
  - type checks come before every membership test;
  - `_text` rejects surrogates before `json.dumps` sees them;
  - integers are already bounded by `_parse_integer`.
- **Precedence of the 14 rules:**
  - Rules 1-4 (`:232-239`): `facts.started == starting` is equivalent to the two old tests for `bool` `started`.
  - Rules 5-9 (`:275-281`, `:258-269`): same order. `current_step=event.step` (`:290`) equals the old `max(...)`, because rule 7 has already limited `step` to `current_step` or `current_step + 1`.
  - Rules 10-14 (`:305-313`): same order. `_verdict_rejection` gives exactly the old conditions for rules 13 and 14.
- **Effects of an accepted `Outcome`** (`:319-326`): the new code completes the step on `exit_class == ok`, where the old code used "coder and ok, or reviewer with a verdict". Under rules 13 and 14 these are equivalent:
  - a reviewer with `ok` must carry a verdict (rule 13);
  - a verdict implies a reviewer with `ok` (rule 14).

  The same reasoning shows the `VerdictFact` condition is unchanged.
- **`append`** (`:578-589`): `encode` runs first, so an invalid event returns `Rejected(malformed, facts)` with the same `facts` object, exactly as the old `apply`-first order did. A valid event is applied as `decode(encode(event))`, which equals the caller's event in every field. The only difference is that `at` becomes the `timezone.utc` instance. So every in-contract rejection reason and every accepted `Facts` (by `==`) is unchanged.
- **Old oracle:** `test_ledger.py` only passes exact-tuple logs and `timezone.utc`, naive or UTC+1 times. Its L10 allowlist includes `typing` (`test_ledger.py:647`).

## 2. R1, R2, R5, R6 and R7 against the brief

- **R1:** `_require_log` uses `type(log) is tuple` (`:482-484`). It is called before any record is read in `verify_internal` (`:504`) and `verify_anchored` (`:530`). `fold` and `append` get the check through `verify_internal` (`:552`, `:578`). `fold` iterates the same exact tuple, whose `__iter__` cannot be overridden. `append` extends that same tuple (`:586-589`). The docstrings say all this.
- **R2:** `_valid_at` (`:180-187`) has the four conditions in the brief's order. The exact-class check comes before `utcoffset()`, so a hostile `tzinfo` is never called. `append` applies the event it stores (`:583`).
- **R5:**
  - Each public function states its precondition, return value, exceptions and limits. `apply` covers ledger-produced `Facts` and `IndexError` (`:225-231`).
  - The module docstring no longer claims purity (`:1-5`).
- **R6:** each rule has one definition:
  - the integer bound and its token (`:15-16`, `:391`);
  - the event-class set `_EVENTS`, now an immutable tuple (`:58`);
  - the role, exit-class and verdict vocabularies (`:17-22`);
  - the "step completes" predicate, defined only at `:325`.
- **R7:** `_parse_at` (`:340-357`):
  - checks the seven fixed separator positions (uppercase `T` and `Z`) and that the digits are ASCII;
  - builds the time with `tzinfo=timezone.utc`;
  - turns a constructor `ValueError` into `MalformedEvent`.

  The re-encode check is still there. No `strftime`, `strptime` or environment access remains.

## 3. Tests X1-X11

Each test matches its row in the brief. Every expected value is a literal or is rebuilt from the preimage by `rechain`. The imports stay within the allowlist. Each test fails a plausible wrong implementation:

- **X1** (`:148-168`): checks `next(iterator) == log[0]` after each call. This proves nothing was consumed, so it catches a fix that copies with `tuple(log)`.
- **X2** (`:181-200`): uses an `iterated` flag. This catches `isinstance` checks and any fix that iterates the log.
- **X3** (`:222-255`): a `VaryingOffset` with offsets 0 and then -1h accepts `earlier` under the old code, so the test fails the old ledger as required. `ZeroOffset` catches a fix that only checks the offset.
- **X4** (`:258-320`): a named zero-offset zone plus an `is timezone.utc` check at each of the five prefixes. This catches code that still applies the caller's object, which `==` alone would miss.
- **X5-X10:** cover the brief's positive and negative values. X9's positive digest includes all 16 hex characters.
- **X11:** the Arabic-Indic year is still 27 characters, so it gets past the length check and reaches the parser's ASCII check.

## 4. Done-when criteria 1-3 and 6

1. **Met.** The tests are in `83ea73f` (22:32:52), before the code in `222bb3b` (22:35:21).
2. **Met.** `test_ledger.py` doesn't appear in the log or the diff.
3. **Met.** Only `ledger.py` and the new test file are touched (`candidate.diff:1`, `:557`).
6. **Met.** Both commit messages say "not executed" and "No execution or verification claimed". `approval.md` lists GOs as pending.

## Findings

**BLOCKING:** none.

**SHOULD-FIX:** none.

**NIT**
1. **New import despite the brief.** `ledger.py:12` adds `from typing import TypeGuard, get_args`, while the brief's Boundaries section says "The new code needs no new import." `typing` is on the ledger brief's allowlist, so L10 still passes and the contract holds. Writing `_EVENTS = (Started, Assigned, Outcome)` would remove the import and the indirection.
2. **TypeError check reached only by delegation.** `fold` (`:552`) and `append` (`:578`) get the exact-tuple check only through `verify_internal`. It is correct now, but if `verify_internal` were ever changed to skip the check, both would fail open without warning. X1 and X2 would catch that.
3. **Docstring gaps.** The `fold` docstring (`:546-551`) only implies that it raises `IntegrityError` and `LedgerRejection` ("takes precedence over"); it doesn't state it. The `apply` docstring names `IndexError` but not `AttributeError` for non-`Facts` input.
4. **X3 control is trivial on CPython.** `timezone(timedelta(0))` (`test_ledger_remediation.py:225`) is the same object as `timezone.utc`, so the "identical encodings" control passes automatically. X4's named zone covers the case that matters.
5. **X11 and X5 can't fully isolate the parser.** Through the public API, the length check and the re-encode check also reject every X11 denial, and X5's year-10000 case (28 characters, `:349`). So a lenient parser alone wouldn't fail these tests. This is inherent to testing through `decode`, and the denials match the brief as written.

VERDICT: GO
