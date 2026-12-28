# 009a-successor code review · Round 1 · Claude (Elephant–Goldfish)

## Method

Z0 asked for reviews to follow the Elephant–Goldfish model, and assigned Claude as the independent code reviewer in a fresh read-only session.

**The Elephant** is the operator session. It holds the history, writes no code and issues no verdict of its own. It ran four **Goldfish**: fresh, stateless headless Claude sessions. Each was:
- limited to the Read, Grep and Glob tools, with no shell and no execution;
- started with `--permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`;
- run in a scratch directory holding only the approved brief, the approval record, the candidate diff `357fb62..ae3769b` and its two files.

**The four Goldfish:**
1. comprehension;
2. antagonistic review, instance 1;
3. antagonistic review, instance 2;
4. readiness.

**Combination rule:** GO only if the comprehension matches and no Goldfish raises a blocking finding. The Elephant drops, downgrades or overrides nothing.

**Evidence:** the inputs, prompts and outputs are kept under `~/theseus-evidence/codex-logs/goldfish-009a-succ-code-r1/`, with SHA-256 hashes in `SHA256SUMS`. The input hashes:

| File | SHA-256 |
|---|---|
| `brief.md` | `a9d00309a08a416d7bc6f5274413ef63a624e4770b4b2f36e09daa0a24f0632f` |
| `approval.md` | `a013f4961065fe0317c50d756e4ad4c8dd13f867b85b11d56c0d83eda40cddcb` |
| `candidate.diff` | `aa41c3365b6b040ac35b795121512b0f58108b79cc435a7c812e41f16096e99e` |
| `ledger.py` | `65b613f415732b748a3a826222b13132e2c5641d7c4ccbf0a10f18b252acb70c` |
| `test_ledger.py` | `81e1300dbe09dc0e098765faee1b372620c4ad00990a9d736b3e6ec9eec80ebb` |

## Results

| Goldfish | Result | Blocking findings |
|---|---|---|
| Comprehension | `COMPREHENSION: MATCHES` | none |
| Antagonistic 1 | `VERDICT: GO` | none |
| Antagonistic 2 | `VERDICT: GO` | none |
| Readiness | `READINESS: GO` | none. One condition, the tests-first order, was CANNOT TELL from the diff |

## Facts the Elephant checked from the repository

The Goldfish asked for these two checks. They are not judgements.

- **Tests first** ("Done when" item 1): `git log --reverse 357fb62..ae3769b` shows 30e14da, which adds the tests, before ae3769b, which adds `ledger.py`. **Met.**
- **Python version:** `pyproject.toml` requires `>=3.12,<3.13`, so the `str | None` annotations evaluated at runtime are fine.
- **Import path:** the repository has no pytest configuration and no `conftest.py`. The tests import `drafts.assurance.ledger.ledger` as a namespace package, so they need `python -m pytest drafts/assurance/ledger/tests/` run from the repository root. That is Codex's stated invocation. A bare `pytest` would put `tests/` on `sys.path` and fail to collect. This is recorded for Z0's own run, and it isn't a defect within the candidate's scope.

## Combined verdict for round 1: GO

There are no blocking findings, and the comprehension matches. The non-blocking items below are recorded verbatim in the reports. No repair round is needed, so none is used.

**Should-fix** (raised by antagonistic 1 and 2):
1. Some validity checks have no test:
   - year 2000–9999;
   - the values allowed for `role`, `exit_class` and `verdict`;
   - the length of `config_digest`;
   - an empty `increment`.

   A wrong implementation that skipped any of them would still pass.
2. The test command depends on running from the repository root (see above).
3. Tests-first can't be seen from a flat diff (settled above).

**Nits:** see the reports.
- Exception dataclasses can't be hashed.
- `type` is a property.
- The L10 probe has narrow gaps.
- One L8 starting state isn't asserted as a literal.
- `ledger.py` is 426 lines, against about 300 in the guidance.
- No `ValueError` test covers a malformed `expected_head`.

## Acceptance recorded separately from verification

| Kind | State |
|---|---|
| Static code-review acceptance | **GO, round 1.** The code and tests match the brief and Z0's approval, S1 included, **on reading**. |
| Executable verification | **None.** Nothing was executed by Codex, by any Goldfish or by the Elephant. It is not known whether the tests pass. That becomes known only when Z0 runs `python -m pytest drafts/assurance/ledger/tests/` from the repository root personally, or when 0A.R permits agent execution under separate authority. |
| Assurance credit | None. The increment is uncredited. It gives no containment clearance and closes no V obligation. |

## Limitations disclosed

- **The brief review's limitation still stands:** Claude wrote the original 009a rules that the brief carries forward.
- **The Goldfish are Claude sessions,** the same model family as the Elephant. They are independent of this session's context, not of the model.
- **Static review can't detect runtime failures.** Examples are import resolution and the interpreter's int-string limit, which no test can vary because `sys` isn't on the allowlist.

---


## Goldfish report: comprehension (verbatim)

# Goldfish comprehension report: 009a-successor ledger, round 1

Nothing was executed. Everything below comes from reading `brief.md`, `approval.md`, `candidate.diff`, `ledger.py` and `test_ledger.py`. I spot-checked that the diff's copies of `ledger.py` and `test_ledger.py` match the standalone files (for example, `candidate.diff:302` matches `ledger.py:285`, and `candidate.diff:1299` matches `test_ledger.py:850`).

## 1. What `ledger.py` actually does

### Public API
- **Constants:** `GENESIS = "0"*64` (`ledger.py:9`) and `EMPTY = Facts()` (`ledger.py:96`).
- **Events:** `Started`, `Assigned` and `Outcome` (`ledger.py:21-43`) are frozen dataclasses. Each inherits from the private `_Event` base, whose read-only `type` property returns the class name (`ledger.py:15-18`). `type` is a property, not a dataclass field.
- **Projection types:** `OpenAssignment`, `StepFact`, `OutcomeFact`, `VerdictFact` and `Facts` are all frozen (`ledger.py:49-93`).
- **`Rejection`:** an enum with the 14 reasons, in brief order (`ledger.py:99-113`).
- **Results:** `Accepted(facts)` and `Rejected(reason, facts)` are frozen (`ledger.py:116-124`).
- **Exceptions and verification results:**
  - `MalformedEvent` subclasses `ValueError` (`ledger.py:127`).
  - `LedgerRejection(reason, seq)` (`ledger.py:131-134`) and `IntegrityError(kind, seq)` (`ledger.py:331-334`) are both non-frozen dataclass `Exception` subclasses.
  - `Record`, `IntegrityOk`, `AnchorOk` and `AnchorError` are frozen (`ledger.py:317-347`).
- **Functions:** `apply`, `encode`, `decode`, `verify_internal`, `verify_anchored`, `fold` and `append`.

### Validity (`_valid`, `ledger.py:158-182`)
1. The event's class must be exactly `Started`, `Assigned` or `Outcome`.
2. `at`:
   - `type(at) is datetime`, so subclasses are rejected.
   - The year must be 2000–9999.
   - `utcoffset()` must equal `timedelta(0)`. A naive `at` gives `None`, which is not equal, so it is rejected. Any exception from `utcoffset()` also makes the event invalid.
3. `Started`:
   - `increment` must pass `_text`: an exact `str`, non-empty, and `encode("utf-8", errors="strict")` succeeds (`ledger.py:148-155`).
   - `config_digest` must pass `_hex_digest`: an exact `str` of 64 characters from `0-9a-f` (`ledger.py:137-141`).
4. `Assigned`:
   - `assignment` and `step` must pass `_integer`: `type(v) is int` and 1 ≤ v ≤ 2147483647 (`ledger.py:144-145`). The comparison does no string conversion, so `10**5000` is simply out of range.
   - `provider` must pass `_text`.
   - `role` must be an exact `str` in `{"coder","reviewer"}`.
5. `Outcome`:
   - `assignment` must pass `_integer` and `provider` must pass `_text`.
   - `exit_class` must be an exact `str` in the six-value set.
   - `verdict` must be `None` or an exact `str` in `{"GO","CHANGES"}`.

The enumerated string fields (`role`, `exit_class`, `verdict`, `config_digest`) get no explicit UTF-8 check. Every allowed value is ASCII, so the result is the same.

### `apply` (`ledger.py:185-254`), ordered rules
1. `malformed` if `_valid` fails.
2. `not_started` if not started and the event is not a `Started`.
3. `already_started` if started and the event is a `Started`.
4. `time_regression` if `last_at` is not `None` and `at < last_at`. An equal `at` passes.

An accepted `Started` sets `started`, `increment`, `config_digest` and `last_at`. Nothing else changes.

For `Assigned`, the checks continue in this order:
5. `assignment_open` if an assignment is open.
6. `assignment_sequence` if `assignment != next_assignment`.
7. `step_sequence` if the step is not in `{current_step, current_step+1}`. Step 0 is already invalid, so from `EMPTY` only step 1 passes.
8. `step_role` if `step == current_step` and `steps[-1].role` differs.
9. `step_completed` if `step == current_step` and `steps[-1].completed` is true.

Rules 8 and 9 take the current step as `steps[-1]`; they do not look it up by step number. On acceptance:
- On a retry, the assignment is appended to `steps[-1].assignments`. On an advance, a new `StepFact(step, role, (assignment,), False)` is appended.
- A coder provider is added to `coders` if it is not already there.
- `open_assignment` is set, `next_assignment` goes up by one, `current_step = max(...)` and `last_at = at` (`ledger.py:202-228`).

For `Outcome`, the checks continue in this order:
10. `unknown_assignment` if `assignment >= next_assignment`.
11. `stale_outcome` if nothing is open or the assignment is not the open one.
12. `provider_mismatch` if the provider differs from the open assignment's.
13. `missing_verdict` if the open role is reviewer, `exit_class` is `ok` and `verdict` is `None`.
14. `unexpected_verdict` if `verdict` is not `None` and either the open role is coder or `exit_class` is not `ok`.

On acceptance (`ledger.py:230-254`):
- An `OutcomeFact` is appended.
- A reviewer with a verdict appends `VerdictFact(open.step, open.assignment, open.provider, verdict)`.
- `steps[-1]` is marked completed when (coder and `ok`) or (reviewer and verdict not `None`).
- `open_assignment` is cleared and `last_at = at`.

On every rejection, the `facts` object passed in is returned as is.

### `EMPTY`
`Facts()` with its defaults: `False`, `None`, `None`, `None`, `1`, `None`, `0`, `()`, `()`, `()`, `()` (`ledger.py:83-96`). This matches the brief's table.

### `encode` (`ledger.py:257-265`)
1. Raises `MalformedEvent` if the event is invalid, before any JSON work.
2. Builds a dict from the dataclass fields and adds `"type"`.
3. Replaces `at` with `strftime("%Y-%m-%dT%H:%M:%S.%fZ")`.
4. Returns `json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False).encode("utf-8")`.

A `None` verdict becomes JSON `null`.

### `decode` (`ledger.py:291-314`)
0. Anything that is not exactly `bytes` is malformed. The brief has no such step.
1. Strict UTF-8 decode.
2. `json.loads` with these hooks:
   - `_unique_object` raises on a duplicate key.
   - `parse_float` and `parse_constant` always raise.
   - `_parse_integer` (`ledger.py:281-288`) accepts a token only if it has 1–10 characters, starts with `1`–`9`, is all ASCII digits, and (when it has 10 digits) is lexicographically ≤ `"2147483647"`. Only then does it call `int(token, 10)`. A leading `-` (the token includes the sign) fails the first-digit test.
3. The result must be a `dict` whose `"type"` is a `str` naming one of the three classes. The type is popped, and the remaining keys must equal that class's field set, which includes `at`.
4. `at` must be a `str` of length 27. It is parsed with `strptime` and given `tzinfo=utc`.
5. The event is built with `cls(**obj)` and must pass `_valid`. This catches lone surrogates from `\ud800` escapes and `true` arriving as a `bool`.
6. `encode(event) == data` must hold byte for byte.

Any `ValueError` (which includes `MalformedEvent`, `JSONDecodeError` and `UnicodeDecodeError`), `TypeError`, `OverflowError` or `RecursionError` gives `Rejection.malformed`.

### Digest preimage (`ledger.py:350-355`)
`b"theseus-009a-event-v1\n" + str(seq).encode("ascii") + b"\n" + prev.encode("ascii") + b"\n" + payload`, hashed with SHA-256 and returned as hex. This matches the brief exactly.

### `verify_internal` (`ledger.py:358-379`)
Each record is checked by index `i`, in this order:
1. `shape`: the record must be exactly a `Record`, `seq` exactly an `int`, `prev` and `digest` 64-character lowercase hex, and `payload` exactly `bytes`.
2. `seq_gap` if `seq != i`.
3. `prev_link` if `prev` is not the running head, which starts at `GENESIS`.
4. `digest` if the recomputed digest differs.

Failures are returned as values with `seq = i`. On success it returns `IntegrityOk(len, head)`. The docstring states the three limitations.

### `verify_anchored` (`ledger.py:382-396`)
- Raises `ValueError` if `expected_length` is not exactly an `int` or is negative. It checks this first, then the head format.
- Otherwise the precedence is: an internal failure unchanged, then `AnchorError("length", exp, act)`, then `AnchorError("head", exp, act)`, then `AnchorOk`.

### `fold` (`ledger.py:399-412`)
1. Runs `verify_internal` over the whole log and raises the `IntegrityError` on failure.
2. Starting from `EMPTY`, decodes and applies each record.
   - A decode failure raises `LedgerRejection(malformed, record.seq)`.
   - A rejection raises `LedgerRejection(reason, record.seq)`. After verification, `record.seq` equals the index.
3. Returns the final `Facts`.

### `append` (`ledger.py:415-426`)
1. Calls `fold(log)`, which may raise.
2. Calls `apply`. A `Rejected` result is returned unchanged.
3. Otherwise builds `Record(len(log), prev, encode(event), digest)`, where `prev` is the head or the genesis, and returns `(log + (record,), facts')`.

## 2. What `test_ledger.py` covers

- **Fixtures and helpers:**
  - Literal `payload0`–`payload5` (`test_ledger.py:46-71`).
  - `rechain` rebuilds the §4 preimage independently (`:74-89`), and `chain` encodes and then rechains.
  - The `G` fixture also asserts that `chain(G) == rechain(literals)` (`:106-110`).
  - `P6` and `P7`, plus literal `F1`, `F3`, `F4`, `FG` and `FP6`.
  - `assert_rejected` checks equality, the reason by identity, `facts` by identity, and `asdict` unchanged (`:230-236`).
- **L1** (`:266-290`): the three literal payloads; record 0 against the literal digest; the six `MalformedEvent` denials.
- **L2** (`:293-307`): both positives and all six integrity denials, with the brief's kinds and seqs.
- **L3** (`:310-343`): both positives; truncation, extension and the rewrite H, each first passing `verify_internal`; the damaged log with anchors (`"1"*64`, 4) giving `digest` 2; `ValueError` for -1.
- **L4** (`:346-396`):
  - `append` onto `G[:3]` equals `G[:4]` and returns `F4`.
  - `F3` is unchanged after `apply`.
  - The collections are tuples, the nested `assignments` are int tuples (`(1,)`, `(2,)` and P6's `(1,2)`).
  - Setting any field of an event, a `Record`, `Facts`, `StepFact`, `OutcomeFact`, `VerdictFact` or `OpenAssignment` raises `FrozenInstanceError`.
- **L5** (`:399-404`): `fold(G)` twice; swapping payloads 1 and 2 gives `unknown_assignment` at seq 1.
- **L6** (`:407-445`): the `FP6` positive and the gemini retry; reuse and gap; `assignment_open`; `stale_outcome`.
- **L7** (`:448-513`): retry and advance positives; `step_role`; `step_sequence` for step 3, then for steps 1 and 4 after the timeout closure; `step_completed`.
- **L8** (`:516-558`): the GO, CHANGES and timeout positives; all five denials.
- **L9** (`:561-636`):
  - Positives: `EMPTY` as a literal, `fold(())`, `F1`, and acceptance at an equal `at`.
  - Five denials, each also checking that `append` returns the same `Rejected` and leaves the log unchanged.
- **L10** (`:639-691`): an `ast` probe over the sorted `*.py` files directly in the ledger directory. It skips level-1 relative imports, flags level ≥ 2 imports, and covers the `import json` positive and the five denials.
- **L11** (`:694-728`): the round trip; the ten malformed replacements, each first passing `verify_internal`; integrity before semantics, with `IntegrityError("digest", 4)`.
- **L12** (`:731-839`): the string positives; both escaped lone surrogates, at seqs 1 and 0; the three maximum-integer rows; the three rows one above the bound; the 5,001-digit token.
- **S1** is **L13**, `test_l13_s1_canonical_non_ascii_utf8` (`test_ledger.py:842-873`):
  - Positive: `"é"` written as raw `\xc3\xa9` is accepted by `apply`, equals `encode`, round-trips through `decode`, and folds to the literal expected `Facts`.
  - Denial: the escaped `\u00e9` form passes `verify_internal`, but `decode` gives malformed and `fold` raises `LedgerRejection(malformed, 1)`.
  - This matches `approval.md:32-34`.

## 3. Where my reading differs from the brief, or where I can't say what happens

I found no rule where the code's behaviour on valid, reachable inputs contradicts the brief. The points below are extensions or ambiguities:

1. **`decode` type gate.** `decode` returns malformed for any non-`bytes` input, including `bytearray` (`ledger.py:292-293`). The brief has no such step. This only narrows what is accepted.
2. **`type` is a property, not a field** (`ledger.py:15-18`). The brief says every event "has a `type`". Setting `.type` raises `AttributeError`, not `FrozenInstanceError`. L4 only iterates `fields()`, so this isn't tested and the brief doesn't decide it.
3. **Exact-type checks.** `Record` and `datetime` are checked with `type(x) is` (`ledger.py:161`, `:367`), so subclasses are rejected. The brief says "is a `Record`" and "is a `datetime`". For `at`, its "exactly the stated type" rule supports this. For `Record` it is ambiguous.
4. **`verify_anchored` and `bool`.** `expected_length` is checked with `type(...) is int`, so `True` raises `ValueError`. The brief says "not an `int` ≥ 0" and doesn't say whether `bool` counts here. The order of the two `ValueError` checks isn't observable except in the message.
5. **Current step from `steps[-1]`.** `step_role`, `step_completed`, the retry append and Outcome completion all use `steps[-1]` (`ledger.py:210`, `:250`), not a lookup by step number. This is equivalent for every `Facts` that `apply` can reach. For a hand-built, inconsistent `Facts` (for example `current_step=1` with empty `steps`, or an open assignment with no steps), it would raise `IndexError`. The brief doesn't define `apply` on such inputs.
6. **Exceptions used as values.** `IntegrityError` and `LedgerRejection` are non-frozen dataclass exceptions. They are therefore unhashable (`eq=True` sets `__hash__=None`) and mutable. They are returned as values (`verify_internal`) and also raised. The brief doesn't specify this, and I can't tell by reading whether it causes problems in pytest's exception handling.
7. **Python version.** Annotations such as `str | None` are evaluated at class definition, with no `from __future__ import annotations` (`ledger.py:43`, `:84`). This needs Python ≥ 3.10, which the brief doesn't state.
8. **Import path.** The tests import `drafts.assurance.ledger.ledger` (`test_ledger.py:11`). The diff adds no `__init__.py` or conftest, so the import only resolves if the repository root is on `sys.path`. I can't confirm that from these files.
9. **Conversion limit not exercised.** The brief requires identical results "with any interpreter integer-string conversion limit, including a disabled limit". The code satisfies this by reading: tokens are rejected before `int()`, and accepted tokens have ≤ 10 digits. But no test changes the limit, and the test import allowlist excludes `sys`, so none could. The brief's own wording leaves this as a static claim.
10. **Test-first commit order.** "Done when" item 1 can't be checked from a single combined diff, and git lists `ledger.py` before the tests for alphabetical reasons. The front-matter change `todo` → `review` (`candidate.diff:7-8`) is inside the allowed scope.
11. **Unspecified exceptions in `decode`.** Exceptions other than `ValueError`, `TypeError`, `OverflowError` and `RecursionError` (for example `MemoryError`) would escape. The brief says "any failure gives malformed" without listing exception types. I found no ordinary input that raises anything else.

COMPREHENSION: MATCHES


## Goldfish report: antagonistic-1 (verbatim)

I read all five files and executed nothing. I found no BLOCKING issues: on reading, the code and tests match the brief and approval S1. Two coverage gaps are worth fixing. A GO here only means the code and tests match the brief when read. It is not evidence that the tests pass, and the increment gets no assurance credit.

# Goldfish review: 009a-successor candidate diff (static, read-only)

**Method.** I read `brief.md`, `approval.md`, `candidate.diff`, `ledger.py` and `test_ledger.py`. Every result below comes from reading the code. The two loose `.py` files match the diff in line count (hunks of 426 and 873 lines, `candidate.diff:17,449`) and in the key lines I spot-checked.

## What I checked and found to match the brief

- **Event classes and field order** match §1 (`ledger.py:21-43`). `Facts`, `EMPTY` and the fact dataclasses match §2, with tuple defaults (`ledger.py:49-96`).
- **Validity.** Integers are strict `int` (so `True`/`False` are rejected) and within the inclusive bounds (`ledger.py:144-145`). Strings must be non-empty and strictly UTF-8 encodable (`ledger.py:148-155`). `at` must be exactly a `datetime` with year 2000–9999 and `utcoffset() == timedelta(0)`; a naive `at` gives `None != timedelta(0)` and is rejected (`ledger.py:161-167`). The same check `_valid` is used by `apply` (`ledger.py:186`), `encode` (`ledger.py:258`) and `decode` (`ledger.py:310`).
- **Rejection rules.**
  - Rules 1–4 are in order (`ledger.py:186-193`), and rules 5–9 are in order (`ledger.py:203-214`). Using `steps[-1]` is correct: steps are only ever added at `current_step + 1`, so the last step is always the current one.
  - Rules 10–14 are in order (`ledger.py:230-239`). Rule 11 also covers the case where nothing is open (`opened is None`).
  - Every rejection returns the same `facts` object it was given.
- **Effects of accepted events** match §2, including coders being added only for role `coder`, the reviewer `VerdictFact`, and the completion conditions (`ledger.py:194-254`).
- **`encode`** validates before serialising, then calls `json.dumps` with exactly the brief's arguments. `verdict=None` comes out as `null` (`ledger.py:257-265`).
- **`decode` steps 1–6** (`ledger.py:291-314`):
  - Duplicate keys, floats and `NaN`/`Infinity` are all rejected by their hooks.
  - `parse_int` checks the token as text before calling `int()`: 1–10 ASCII digits, no leading zero, and 10-digit tokens compared as strings against `"2147483647"` (`ledger.py:281-288`).
  - The key set must match exactly, `at` must be 27 characters and parse with `strptime`, then UTC is attached.
  - The decoded event is validated, which catches a lone surrogate from `\ud800`, and must re-encode byte for byte.
  - `MalformedEvent` is a subclass of `ValueError`, so failures raised inside the hooks are caught as malformed.
- **Digest preimage** matches §4 exactly (`ledger.py:350-355`).
- **`append`** runs fold, then apply (returning a `Rejected` result unchanged), then builds the next record (`ledger.py:415-426`).
- **`verify_internal`** checks shape, seq gap, prev link and digest in that order, reports the index `i`, and its docstring states the limitations (`ledger.py:358-379`).
- **`verify_anchored`** raises `ValueError` before anything else, then applies the brief's precedence (`ledger.py:382-396`).
- **`fold`** checks integrity first and raises `LedgerRejection(reason, seq)` (`ledger.py:399-412`).
- **Imports and scope.**
  - Production imports are all on the allowlist (`ledger.py:3-7`), and so are the test imports (`test_ledger.py:3-11`).
  - There is no I/O in production, no subprocess or network use, and nothing about retries, routing or orchestration.
  - The diff touches only `drafts/assurance/ledger/` and the brief's front matter (`candidate.diff:1-16,444-448`).
- **Tests L1–L12.** I traced every fixture and expected value against the brief.
  - Expected values are literals, or are recomputed from literal payloads with a test-side copy of the preimage (`test_ledger.py:74-89`).
  - The `G` fixture checks `chain(...)` against `rechain(G_PAYLOADS)` (`test_ledger.py:109`).
  - Every rejection is checked for the exact reason, for returning the same object, and for leaving that object unchanged (`test_ledger.py:230-236`).
  - I worked out the expected result of every L2, L3, L11 and L12 denial by hand, and each matches what the code returns.
- **S1 (L13)** has a positive test with the raw bytes `\xc3\xa9` (apply, encode, decode and fold) and a denial for the escaped form `\\u00e9` (decode and fold) (`test_ledger.py:842-873`). The code handles both correctly: the escaped form decodes to `"é"`, but re-encoding gives the raw bytes, so step 6 rejects it.

## BLOCKING

None.

## SHOULD-FIX

1. **Some validity rules in §1 are not tested at all.** A wrong implementation that skipped any of these checks would still pass every test:
   - the year range 2000–9999 (`ledger.py:161`);
   - `role` must be one of its two values (`ledger.py:174-175`);
   - `exit_class` and `verdict` must be among their allowed values (`ledger.py:177-181`);
   - `config_digest` must be 64 characters (only the uppercase case is tested, `test_ledger.py:285`);
   - `increment` must be non-empty.

   **Change:** extend the L1 denial list with, for example:
   - `Started(datetime(1999,12,31,23,59,59,tzinfo=timezone.utc), "009a-demo", "a"*64)`
   - `role="admin"`
   - `exit_class="ok2"`
   - `verdict="MAYBE"`
   - `config_digest="a"*63`
   - `increment=""`

   For the year case, also add a rechained L11-style payload with `"1999-12-31T23:59:59.000000Z"`, which should be malformed.

2. **The test import path depends on an environment I can't see.** `test_ledger.py:11` imports `drafts.assurance.ledger.ledger`, but the diff adds no `__init__.py` or `conftest.py`. Under pytest's default import mode, the `tests/` directory goes on `sys.path`, not the repo root. A plain `pytest` run would then fail with `ModuleNotFoundError`, unless the repo already sets `pythonpath` or has a conftest at the root. `python -m pytest` from the repo root would work, using namespace packages. I can't confirm either way from these inputs.

   **Change:** state the intended command for Z0 (for example `python -I -m pytest drafts/assurance/ledger/tests` from the repo root), or point to the existing pytest configuration that makes the import work.

## NIT

1. **The oversized-integer test can't tell whether the token is checked before conversion.** If an implementation converted with `int()` first, the conversion-limit `ValueError` would be caught at `ledger.py:313` and still give malformed. With the limit disabled, its range check would give malformed too. This follows from how the brief designed the fixture. Reading `ledger.py:281-288` confirms the code does check before converting.
2. **`ValueError` for an invalid `expected_head` is not tested** (`ledger.py:387-388`). The brief only requires the `-1` length case.
3. **`IntegrityError` and `LedgerRejection` have equality but no hash** (`ledger.py:131-134,331-334`). Because they are `@dataclass` exceptions, `__eq__` is generated and `__hash__` becomes `None`. Also, `args` is only filled when they are built with positional arguments. This doesn't break anything today. Consider `@dataclass(frozen=True)` or `unsafe_hash=True`.
4. **`type` is a read-only property** (`ledger.py:15-18`). Assigning to it raises `AttributeError`, not `FrozenInstanceError`. The brief lists `type` apart from the fields, so this is acceptable.
5. **The test depends on `GENESIS`, which the brief doesn't name** (`test_ledger.py:13,268`). The test is still correct.
6. **The L10 import probe has small gaps** (`test_ledger.py:651-671`). It only catches a bare `__import__(...)` call, so `builtins.__import__` or a `getattr` route would get through. It also flags `from collections import abc` even though `collections.abc` is allowlisted. Both are beyond what the brief requires.
7. **Python 3.10 or later is needed.** `str | None` in the dataclass annotations is evaluated when the class is created (`ledger.py:43,70,84-88`).
8. **`ledger.py` is 426 lines,** against the brief's guidance of about 300.
9. **I can't check that tests were committed before code ("Done when" item 1) from a flat diff.** The diff lists `ledger.py` before the test file only because the paths are in alphabetical order (`candidate.diff:12,444`). The commit history needs checking separately.

VERDICT: GO


## Goldfish report: antagonistic-2 (verbatim)

# Goldfish review: 009a-successor ledger, candidate diff, round 1

I only read the files. Nothing was executed: no Python, no tests, no shell. Every expected result below comes from reading the code. A GO here is static acceptance only, as `approval.md:37-44` requires, and it is not evidence that the tests pass.

The code and tests follow the brief closely and I found no BLOCKING issue. One SHOULD-FIX is a collection risk that can't be settled from the diff alone.

## What I checked and found consistent

**Scope**
- The diff touches only `drafts/assurance/ledger/ledger.py`, `drafts/assurance/ledger/tests/test_ledger.py`, and the brief's front matter (`candidate.diff:1-11`, status todo→review). That matches Done-when item 2.
- `ledger.py` and `test_ledger.py` match the diff: 97 top-level definition and import lines in each.
- Nothing goes beyond the ledger. There are no retries, routing, orchestration, I/O, subprocess or network calls.

**Imports**
- Production imports are only `hashlib`, `json`, `dataclasses`, `datetime` and `enum` (`ledger.py:3-7`).
- Test imports are only `ast`, `hashlib`, `dataclasses`, `datetime`, `pathlib`, `pytest` and the ledger module (`test_ledger.py:3-39`).

**Validity (rule 1)**
- `bool` is not accepted as an integer: `_integer` uses `type(v) is int` (`ledger.py:144-145`).
- Strings must be non-empty and strictly UTF-8 encodable (`ledger.py:148-155`).
- `at` must have exactly type `datetime`, year 2000–9999 and `utcoffset()==0`. A naive `at` gives `None != timedelta(0)` and is rejected (`ledger.py:161-167`).
- `role`, `exit_class` and `verdict` are type-checked before the membership test, so `str` subclasses are rejected (`ledger.py:174-181`).
- Constructors do no validation: there is no `__post_init__`.

**Rejection rules 1–14**
- They run in the brief's order (`ledger.py:186-239`).
- Using `steps[-1]` for rules 8 and 9 and for marking a step completed is sound. A new `StepFact` is only created at `current_step + 1`, and no `Assigned` can arrive while an assignment is open, so the open assignment's step is always the last one.
- Rules 10 and 11 split outcomes exactly (`ledger.py:230-233`).
- A rejection returns the same `facts` object it was given.

**Effects and `EMPTY`**
- These match brief §2 (`ledger.py:194-198, 215-228, 241-254`). `EMPTY = Facts()` holds the brief's defaults (`ledger.py:81-96`).

**`encode`**
- It validates before serialising and uses the exact `json.dumps` call from the brief (`ledger.py:257-265`).
- `type` is a property, not a field, so the key set is the type plus the fields.
- A `None` verdict is written as `null`.

**`decode`**
- All six steps are present in order (`ledger.py:291-314`).
- In `parse_int`, the C scanner passes the raw token to the custom hook. The token is checked as text (length 1–10, first digit 1–9, and for 10 digits `<= "2147483647"`) before `int(token, 10)` runs (`ledger.py:281-288`). So the 5,001-digit token never reaches conversion and the conversion limit never applies.
- The floats, constants and duplicate-key hooks are correct.
- The hooks raise `MalformedEvent`, a `ValueError`, and the code catches it along with `JSONDecodeError`, `UnicodeDecodeError` and `RecursionError`.
- Step 6, the canonical check, also catches anything `strptime` is lenient about (for example Unicode digits matched by `\d`) and the `\u00e9` escape.

**Digest, `append`, `verify_internal`, `verify_anchored`, `fold`**
- The digest preimage is byte-exact (`ledger.py:350-355`).
- `verify_internal` checks shape, then `seq_gap`, then `prev_link`, then digest, and its docstring states the limits (`ledger.py:358-379`).
- `verify_anchored` raises `ValueError` before anything else (rejecting `bool` lengths), then applies the precedence (`ledger.py:382-396`).
- `fold` puts integrity first and reports `LedgerRejection(reason, seq)` (`ledger.py:399-412`).
- `append` folds, applies, then encodes (`ledger.py:415-426`).

**Tests**
- I traced every L1–L12 fixture against the brief and every expected value is a literal from the brief:
  - L2 deletion and swap give `seq_gap` at 2, and the inserted copy gives `seq_gap` at 3 (`test_ledger.py:298-307`).
  - L5's swap gives `unknown_assignment` at 1.
  - L7's `step_role` and `step_completed` cases reach the intended rule.
  - L12's maximum-integer rows reach rules 6, 7 and 10 in turn.
- Digest expectations are rebuilt by `rechain` from literal pieces (`test_ledger.py:74-89`), not taken from the code under test. The `G` fixture cross-checks `chain` (which uses `encode`) against the literal payloads (`test_ledger.py:109`).
- **S1 is covered** by L13 (`test_ledger.py:842-873`).
  - The positive case uses raw bytes `\xc3\xa9`. Grep confirms the source holds a precomposed U+00E9, not `e` plus a combining U+0301.
  - The denial is the `\\u00e9` escape, which must give `decode`→malformed and `fold`→`LedgerRejection(malformed, 1)`.

## BLOCKING

None.

## SHOULD-FIX

**S-1. The test import path relies on repository configuration outside the diff.**
- **Evidence:** `test_ledger.py:11` imports `from drafts.assurance.ledger.ledger import ...`. The diff adds no `__init__.py`, `conftest.py` or pytest configuration (`candidate.diff:12,444`).
- **Why it matters:** in pytest's default `prepend` import mode, pytest puts `drafts/assurance/ledger/tests/` on `sys.path`, not the repository root. `import drafts` will then fail at collection unless one of these holds:
  - the repo already sets something like `pythonpath = .`,
  - there is a conftest at the root,
  - Z0 runs `python -m pytest` from the root.
- **Fix:** before Z0 runs the tests, confirm the existing repository configuration puts the root on `sys.path`. If it doesn't, the change must stay inside `drafts/assurance/ledger/`: add `drafts/assurance/ledger/tests/conftest.py` with no imports beyond the allowlist, or document the required invocation in the handoff.

**S-2. "Tests committed before code" (Done-when item 1) can't be checked from this artefact.**
- **Evidence:** `candidate.diff` is one combined diff with no commit boundaries, and git's path order lists `ledger.py` before the test file (`candidate.diff:12,444`).
- **Fix:** whoever holds the bundle should check this with `git log --reverse --name-status` on the bundle's range. This review makes no claim about it.

## NIT

- **N-1.** The L11 positive check `decode(encode(e)) == e` (`test_ledger.py:695-696`) and the L12 check `decode(payload) == event` use dataclass `==`, where `1 == True == 1.0`. On their own they can't catch type confusion. Other tests cover this: `fold(G) == FG` goes through `_valid`, and the L11 `1.0` and `true` denials. Optionally add `type(decoded.step) is int` assertions.
- **N-2.** The L8 row starting from `fold(G[:2])` (`test_ledger.py:555-558`) uses a start state from the code under test without first asserting it equals a literal. The other starting states are checked: L6 at `test_ledger.py:430`, L7 at `454`, L8 at `517`. Add `fold(G[:2]) == replace(F3, last_at=T(1), …)` or a full literal.
- **N-3.** The L10 probe (`test_ledger.py:651-671`) only spots `__import__` called by bare name. It misses `__builtins__.__import__(...)`, `getattr(..., "__import__")`, and `exec` or `eval` of import strings. This is beyond the brief's denial list but would harden the static boundary.
- **N-4.** Untested: `verify_anchored` raising `ValueError` for a malformed `expected_head`, and `ValueError` taking precedence over an integrity failure. The code handles both (`ledger.py:385-388`); the brief only lists the `-1` case.
- **N-5.** The `str | None` annotations on dataclass fields and in signatures are evaluated at import time, so they need Python 3.10 or later. Adding `from __future__ import annotations` (it is on the allowlist) would remove that dependency, or the handoff could record the minimum version.
- **N-6.** `IntegrityError` and `LedgerRejection` are `@dataclass` exceptions with `eq=True` (`ledger.py:131-134, 331-334`), so they can't be hashed. That's harmless for current traceback and pytest code, which track exceptions by `id`. `eq=False` with explicit tests on the attributes would avoid the issue entirely.
- **N-7.** `ledger.py` is 426 lines against the brief's guideline of about 300 (`brief.md:278`). This is a guideline only.

VERDICT: GO


## Goldfish report: readiness (verbatim)

# Goldfish readiness report: 009a-successor ledger candidate

**Basis.** I only read `brief.md`, `approval.md`, `candidate.diff`, `ledger.py` and `test_ledger.py`. I executed nothing, and every expected result below comes from reading the code. Line numbers: `ledger.py` line N is `candidate.diff` line N+17, and `test_ledger.py` line N is `candidate.diff` line N+449.

## Conditions

| # | Condition | Verdict | Evidence |
|---|---|---|---|
| 1 | Tests committed before the code they cover | **CANNOT TELL** | `candidate.diff` is one combined diff with no commit headers, hashes or dates. It has only `diff --git` and `index` lines (`candidate.diff:1-2,12-14,444-446`). The file order (ledger.py at `:12`, tests at `:444`) is git's path order and says nothing about commit order. Someone needs to confirm this from `git log` on the branch. |
| 2 | Diff touches only `drafts/assurance/ledger/` and the brief's front matter | **MET** | There are three paths. The brief change is front matter only, one line `status: todo` → `status: review` (`candidate.diff:5-11`). The other two are `drafts/assurance/ledger/ledger.py` (`:12`) and `drafts/assurance/ledger/tests/test_ledger.py` (`:444`). |
| 3 | Production imports within the allowlist | **MET** | The only imports are `hashlib`, `json`, `dataclasses`, `datetime` and `enum` (`ledger.py:3-7`), all on the brief's list (`brief.md:260-270`). There are no relative imports and no `__import__`. |
| 4 | Test imports within the allowlist | **MET** | The tests import `ast`, `hashlib`, `dataclasses`, `datetime`, `pathlib`, `pytest` and the ledger's own module (`test_ledger.py:3-11`), all allowed by `brief.md:272-276`. |
| 5 | Every public name the tests import exists with a compatible signature | **MET** | All 27 names imported at `test_ledger.py:11-39` are defined in ledger.py:<br>• constants: `GENESIS` :9, `EMPTY` :96<br>• events: `Started(at, increment, config_digest)` :22, `Assigned(at, assignment, step, role, provider)` :29, `Outcome(at, assignment, provider, exit_class, verdict)` :38<br>• facts: `OpenAssignment` :50, `StepFact` :58, `OutcomeFact` :66, `VerdictFact` :74, `Facts` :82<br>• results and errors: `Rejection` :99, `Accepted` :117, `Rejected(reason, facts)` :122, `MalformedEvent` :127, `LedgerRejection(reason, seq)` :132, `Record(seq, prev, payload, digest)` :318, `IntegrityOk` :326, `IntegrityError(kind, seq)` :332, `AnchorOk` :338, `AnchorError(kind, expected, actual)` :344<br>• functions: `apply` :185, `encode` :257, `decode` :291, `verify_internal` :358, `verify_anchored(log, expected_head, expected_length)` :382, `fold` :399, `append(log, event)` :415<br>Field order matches the brief's tables (`brief.md:62-66,98-103`) and the positional calls in the tests. |
| 6a | L1 canonical form | **MET** | `test_ledger.py:266-290`. It compares literal payloads 0–2 and checks the record 0 digest from a rebuilt preimage. The denial covers all six listed changes. |
| 6b | L2 internal integrity | **MET** | `test_ledger.py:293-307`. It has both positive controls and all six denial rows with exact kind and seq. |
| 6c | L3 anchored integrity | **MET** | `test_ledger.py:310-343`. It checks both positive controls; truncated, extended and rewritten logs each pass `verify_internal` and then return the exact `AnchorError`. It also checks that internal integrity takes precedence and that a negative length raises `ValueError`. |
| 6d | L4 immutability | **MET** | `test_ledger.py:346-396`. It checks the append result and the exact facts, that `F3` is unchanged after `apply`, `FrozenInstanceError` on all seven dataclass kinds, tuple collections, and the `(1,)`, `(2,)` and `(1, 2)` assignments with `type is int`. |
| 6e | L5 replay | **MET** | `test_ledger.py:399-404`. It folds G twice. The swapped payloads pass integrity and then give `unknown_assignment` at seq 1. |
| 6f | L6 assignment identity | **MET** | `test_ledger.py:407-445`. It checks the exact `FP6` and the accepted third assignment, plus reuse, gap, `assignment_open` and a stale outcome from the same provider. |
| 6g | L7 step structure | **MET** | `test_ledger.py:448-513`. It checks the retry and the advance, plus `step_role`, `step_sequence` (steps 3, 1 and 4) and `step_completed`. |
| 6h | L8 outcome binding | **MET** | `test_ledger.py:516-558`. It has the three accepted outcomes and the five denial rows. |
| 6i | L9 startup, time and precedence | **MET** | `test_ledger.py:561-636`. It checks `EMPTY`, `fold(())`, `F1`, and acceptance at an equal `at`. The five denials go through both `apply` (same object returned) and `append` (log not extended). |
| 6j | L10 import boundary | **MET** | `test_ledger.py:651-691`. The production set is a non-recursive `glob("*.py")` that must be non-empty and include ledger.py. The probe accepts `import json` and flags all five denial fixtures. By reading, the probe also passes `ledger.py:3-7`. |
| 6k | L11 strict decoding | **MET** | `test_ledger.py:694-728`. It checks the round trip and all ten replacement payloads (each passes integrity, `decode` returns malformed and `fold` raises at seq 1). It also checks that an integrity failure wins over an earlier semantic error. |
| 6l | L12 canonical encoding domain | **MET** | `test_ledger.py:755-839`. It covers the string positive control and both escaped lone surrogates. It checks the maximum integer in three positions, each with exact `encode`, `decode`, `apply` and `fold` results, and one above the bound in three positions. The oversized 5,001-digit token is built arithmetically and from bytes. The code rejects that token by length before calling `int` (`ledger.py:281-288`). |
| 6m | S1, valid non-ASCII UTF-8 and rejection of the escaped form (`approval.md:11,32-34`) | **MET** | `test_ledger.py:842-873`. `"é"` as raw `\xc3\xa9` gets exact `apply`, `encode`, `decode` and `fold` results. `"\u00e9"` passes integrity but `decode` returns malformed and `fold` raises at seq 1. The code rejects it through the canonical re-encode check (`ledger.py:310`). |
| 7 | Nothing outside the ledger scope | **MET** | There is no `decide`, status, counter, retry, routing, persistence or orchestration anywhere in `ledger.py:1-426`. |
| 8 | No execution, publishing or PR path | **MET** | The production code makes no subprocess, network or file I/O calls. The only I/O in the tests is L10 reading the package's own sources (`test_ledger.py:681`), which the brief requires. The push named at `approval.md:13` is Z0's action and is not part of the candidate. |
| 9 | No claim that tests passed | **MET** | Neither file contains a pass claim. The test file's docstring (`test_ledger.py:1`) only describes scope. Done-when items 3–5 (the reviewer's GO, no push or PR by agents, tests left unexecuted) can't be checked from this candidate. |

## Non-blocking notes (no bearing on the verdict)

- **N-a, import resolution.** The tests import from `drafts.assurance.ledger.ledger` (`test_ledger.py:11`), and the diff adds no `__init__.py` or conftest. So the import only works if the repo root is on `sys.path`, through namespace packages plus `python -m pytest` or a `pythonpath`/rootdir conftest. Nothing here shows whether that is set up. It matters only when Z0 runs the tests.
- **N-b, Python version.** Annotations such as `str | None` in the dataclasses are evaluated at runtime with no `from __future__ import annotations` (`ledger.py:43,70,84-93`). That needs Python 3.10 or later. The repo's Python version can't be seen here.
- **N-c, integer limit.** The tests can't vary the interpreter's integer-string conversion limit, because `sys` isn't on the test allowlist. So the claim that the result is the same at any limit rests on reading `ledger.py:282-288`: the length check comes before `int()`, so the claim holds.
- **N-d, size.** ledger.py is 426 lines against the brief's guide of about 300 (`brief.md:278`). The brief calls that guidance, not a requirement.

## Blocking gaps

None among the conditions that can be checked statically. One condition is not established by this review: Done-when item 1, that the tests were committed before the code. The commit order isn't visible in `candidate.diff`, so Z0 or the Elephant must confirm it from git history before accepting.

READINESS: GO

