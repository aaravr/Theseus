---
status: done
coder: codex
reviewer: claude
round: 1
---
# 009a-successor · State and event ledger (uncredited)

**Authority.** Z0's decision of 2026-12-28 authorises this successor brief on `feature/009a-successor-ledger`, based on `develop` at `0ba2cd7`. Codex is the brief author. Claude is the read-only brief reviewer.

**Provenance.** The following documents are on `feature/009a-state-event-ledger` at `bdbe728`:

- `docs/increments/009a-state-event-ledger.md` (round 2, permanently blocked).
- `docs/reviews/009a-brief-round1-codex.md` (CHANGES).
- `docs/reviews/009a-brief-round2-codex.md` (CHANGES).

The round 2 review resolved B1, B3 and S1–S3. The remaining findings were B2, the canonical encoding domain, and S4, the collection rule. This successor carries forward the accepted ledger rules in full. The blocked brief and its reviews remain unchanged.

This increment is **uncredited**.

- It executes no provider, and no agent executes repository code.
- It creates no PR and publishes nothing.
- It satisfies no Phase 0A or 0B step and verifies no invariant.

The Hyper-V bring-up stays closed, and its criterion 4 is not reopened.

## Changes from 009a

1. **Strict UTF-8 strings (B2).** Every event string must be strictly UTF-8 encodable. Rule 1, `encode` and `decode` reject lone surrogates, including those obtained from JSON escapes.
2. **Fixed integer bounds (B2).** `assignment` and `step` are integers in the inclusive range 1–2,147,483,647. Decoding checks decimal tokens against that range before integer conversion, independently of the interpreter's integer-string conversion limit.
3. **Immutable collections (S4).** Collections in `Facts`, including nested collections, are tuples whose elements are frozen dataclasses, strings or integers. `StepFact.assignments` is a tuple of integers.

L4 and L12 cover these corrections.

## Goal

A pure, append-only record of what happened in one increment and a pure projection of those facts.

The ledger answers three questions.

- Is this log intact?
- Is this event well-formed and consistent with what came before?
- What facts does the log establish?

It decides nothing. It assigns no statuses such as `done` or `blocked`, implements no policy counters, limits or holds, determines no provider eligibility or selection, and has no `decide` function.

## Execution and publication rules

- **No agent executes repository code or candidate tests.** This includes the new tests, `pytest`, `make check` and any interpreter on repository files.
  - The ordinary `make check` steps in `OPERATING.md` ("Coding" step 3 and "Reviewing" step 1) are suspended for this increment.
  - Any agent execution needs a separate, explicit Z0 exception. This brief asks for none.
- **No provider execution.** No provider CLI, model, subprocess or network invocation in the code or in the work.
- **Agents never push, never open, update or merge pull requests, and never publish checks, statuses or assurance results.** This has no exception. Agents hand work over only as git bundles under `docs/architecture-contract.md` §2. Any push or PR is Z0's or the authorised external publisher's.
- Z0 may run the tests personally. That is Z0's own action. It supplies no evidence and is not a completion condition.

## In scope (only this)

### 1. Events and their validity

Every event is a frozen dataclass with a `type` and an `at`. This schema defines exactly three types. Adding types requires a new schema version.

| Type | Fields (all required, no others) |
|---|---|
| `Started` | `at`, `increment` (non-empty string), `config_digest` (exactly 64 characters from `0-9a-f`, opaque to the ledger) |
| `Assigned` | `at`, `assignment` (integer 1–2,147,483,647), `step` (integer 1–2,147,483,647), `role` (`"coder"` \| `"reviewer"`), `provider` (non-empty string) |
| `Outcome` | `at`, `assignment` (integer 1–2,147,483,647), `provider` (non-empty string), `exit_class` (`"ok"` \| `"semantic_failure"` \| `"quota"` \| `"auth"` \| `"timeout"` \| `"crash"`), `verdict` (`"GO"` \| `"CHANGES"` \| `None`) |

**Validity (rule 1, `malformed`).** An event is valid when all of the following hold.

- It is one of the three classes.
- Each field has exactly the stated type. Integer means `type(v) is int`, so `True` and `False` are not integers.
- Every value is in its stated range. Both integer bounds are inclusive.
- Every string field is strictly UTF-8 encodable. `v.encode("utf-8", errors="strict")` must succeed for each string `v`. A lone surrogate is invalid.
- `at` is a `datetime` with `at.utcoffset() == timedelta(0)` and year 2000–9999.

Event constructors do no validation. `apply` at rule 1, `encode` and `decode` enforce the same validity conditions. For an invalid event, `apply` returns `Rejected(Rejection.malformed, facts)` and `encode` raises `MalformedEvent`. Decoding an invalid event returns `Rejection.malformed`.

The integer bounds apply to event fields. The projection still computes `next_assignment` by adding one to the last accepted assignment number.

**Identity.**

- A **step** is the logical unit of work, one coding round or one review.
- An **assignment** is one launch within a step. A retry or failover of the same step is a new assignment with the same step.
- Assignment numbers are issued 1, 2, 3 … with no gaps and no reuse.
- An `Outcome` names its assignment, never its step. A delayed outcome from an earlier launch, even by the same provider, is recognisable and rejected.

### 2. Facts (the projection)

`Facts` is a frozen dataclass. Every collection in it, including collections nested in its dataclasses, is a tuple whose elements are frozen dataclasses, strings or integers, as specified by the field declarations. In particular, `StepFact.assignments` is a `tuple[int, ...]`. There are no lists, dicts or sets. A `Facts` value can never change after it is returned.

| Field | Type | Meaning | In `EMPTY` |
|---|---|---|---|
| `started` | `bool` | A `Started` was accepted | `False` |
| `increment` | `str \| None` | From `Started` | `None` |
| `config_digest` | `str \| None` | From `Started` | `None` |
| `last_at` | `datetime \| None` | `at` of the last accepted event | `None` |
| `next_assignment` | `int` | Number the next `Assigned` must carry | `1` |
| `open_assignment` | `OpenAssignment(assignment, step, role, provider) \| None` | The assignment with no `Outcome` yet | `None` |
| `current_step` | `int` | Highest step assigned so far | `0` |
| `steps` | `tuple[StepFact, ...]`, ordered by `step` | `StepFact(step, role, assignments: tuple[int, ...], completed: bool)` | `()` |
| `outcomes` | `tuple[OutcomeFact, ...]`, ordered by `assignment` | `OutcomeFact(assignment, provider, exit_class, verdict)`, closed assignments only | `()` |
| `coders` | `tuple[str, ...]` | Each provider named in an `Assigned` with role `coder`, whatever its outcome, once, in first-seen order | `()` |
| `verdicts` | `tuple[VerdictFact, ...]`, in acceptance order | `VerdictFact(step, assignment, reviewer, verdict)` | `()` |

`EMPTY` is the module constant holding the values in the last column. `fold(())` returns `EMPTY`.

`apply(facts, event)` returns `Accepted(facts')` or `Rejected(reason, facts)`. On rejection, `facts` is the same object it was given.

**Effects of accepted events.**

- `Started` sets `started = True`, `increment`, `config_digest` and `last_at`. Nothing else changes.
- `Assigned`:
  - sets `open_assignment`, increments `next_assignment` by one and sets `current_step = max(current_step, step)`;
  - appends the assignment number to the step's `StepFact`, creating it with `completed = False` if it is new;
  - adds `provider` to `coders` if the role is `coder` and the provider is not already there.
- `Outcome`:
  - clears `open_assignment` and appends an `OutcomeFact`;
  - marks the step `completed` if the role is `coder` and `exit_class` is `ok`, or if the role is `reviewer` and `verdict` is not `None`;
  - in that reviewer case, also appends a `VerdictFact` with the open assignment's step, assignment number and provider, and the outcome's verdict.
- Every accepted event sets `last_at = at`.

Nothing else is derived. Repair, attempt and failover counts and statuses are outside the projection.

### 3. Event rejection rules and precedence

`apply` checks these rules **in order** and returns the **first** that applies. A rejected event is never appended. Each reason is a member of one `Rejection` enum.

| # | Reason | Applies when |
|---|---|---|
| 1 | `malformed` | The event is invalid under §1. Checked first, before and after `Started` |
| 2 | `not_started` | `facts.started` is `False` and the event is a valid non-`Started` event |
| 3 | `already_started` | `facts.started` is `True` and the event is a `Started` |
| 4 | `time_regression` | `facts.last_at` is not `None` and `event.at < facts.last_at`. An equal `at` passes |
| 5 | `assignment_open` | `Assigned` and `open_assignment` is not `None` |
| 6 | `assignment_sequence` | `Assigned` and `assignment != next_assignment` (reuse or a gap) |
| 7 | `step_sequence` | `Assigned` and `step` is neither `current_step` nor `current_step + 1`. With `current_step` 0 the step must be 1. Returning to any step below `current_step` is rejected |
| 8 | `step_role` | `Assigned`, `step == current_step`, and that step's `role` differs |
| 9 | `step_completed` | `Assigned`, `step == current_step`, and that step is `completed` |
| 10 | `unknown_assignment` | `Outcome` and `assignment >= next_assignment` (never issued) |
| 11 | `stale_outcome` | `Outcome`, the assignment was issued, and it is not the open assignment, so it already has its outcome |
| 12 | `provider_mismatch` | `Outcome` and `provider != open_assignment.provider` |
| 13 | `missing_verdict` | `Outcome`, the open role is `reviewer`, `exit_class` is `ok`, and `verdict` is `None` |
| 14 | `unexpected_verdict` | `Outcome`, `verdict` is not `None`, and either the open role is `coder` or `exit_class` is not `ok` |

A first, valid `Started` applied to `EMPTY` passes rules 1–4 and is accepted. Rule 4 does not apply because `last_at` is `None`.

Rules 10 and 11 split every `Outcome` exactly. Its assignment is either never issued (10), issued and closed (11), or open (continue to rules 12–14). If there is no open assignment, every issued assignment is closed.

The ledger enforces only structure. It does not determine whether a retry or an advance past an incomplete step is permitted, whether a reviewer is eligible, or whether the task is finished. For example, assigning a reviewer whose provider appears in `coders` is structurally valid here.

### 4. Encoding, decoding and digests

**Canonical encoding.** `encode(event) -> bytes` first validates the event under §1. It raises `MalformedEvent` for any invalid event, including an unencodable string or an out-of-range integer, before attempting JSON serialisation.

Otherwise it returns exactly:

```python
json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
```

`obj` is a dict holding:

- `"type"`, the class name;
- every field, with `at` rendered as `at.strftime("%Y-%m-%dT%H:%M:%S.%fZ")`, always 27 characters with microseconds and the literal `Z`;
- for an `Outcome` with `verdict=None`, the key `"verdict"` with JSON value `null`.

**Strict decoding.** `decode(data: bytes) -> Event | Rejection.malformed` applies the following steps in order. Any failure gives `Rejection.malformed`.

1. Decode `data` with `data.decode("utf-8")` in strict mode.
2. Parse with `json.loads(...)` using all the following hooks.
   - An `object_pairs_hook` rejects duplicate keys.
   - A `parse_float` rejects any number with a fraction or exponent.
   - A `parse_constant` rejects `NaN`, `Infinity` and `-Infinity`.
   - A `parse_int` checks the decimal token as text before conversion. Accept only a token of 1–10 ASCII digits with the first digit in `1`–`9`. For a 10-digit token, also require that it be lexicographically no greater than `"2147483647"`. Reject every other integer token before conversion. Convert only an accepted token to `int` in base 10. The result must be independent of the interpreter's integer-string conversion limit, including when that limit is disabled.
3. Require a JSON object whose `"type"` is one of the three names. Its key set is exactly `type`, `at` and that type's fields.
4. Require `at` to be a 27-character string that `datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ")` parses. Make the result UTC-aware with `.replace(tzinfo=timezone.utc)`.
5. Require the resulting event to be valid under §1. This includes checking the decoded string values for strict UTF-8 encodability. In particular, a JSON escape `\ud800` that yields a lone surrogate is malformed even though the bytes spelling the escape are valid UTF-8.
6. Require `encode(event) == data`, byte for byte. This canonical check rejects extra whitespace, a different key order, `\u` escapes where `ensure_ascii=False` would emit the character, and any other non-canonical form.

**Digest bytes.** For record `i`:

- `seq` is the Python `int` `i`.
- `prev` is a 64-character lowercase hex `str`. For record 0 it is the genesis `"0" * 64`. Otherwise it is record `i-1`'s `digest`.
- The preimage is exactly:

```python
b"theseus-009a-event-v1\n" + str(seq).encode("ascii") + b"\n" + prev.encode("ascii") + b"\n" + payload
```

`str(seq)` is decimal, with no sign, padding or quotes. `prev` is unquoted.

- `digest = hashlib.sha256(preimage).hexdigest()`. The digest never covers itself.

**Records and append.** `Record(seq, prev, payload: bytes, digest)` is a frozen dataclass. A log is a tuple of records.

`append(log, event)` works in order.

1. Compute `fold(log)`, which raises `IntegrityError` or `LedgerRejection` if the log is bad.
2. Call `apply` on the resulting facts and the event. Return any `Rejected` result unchanged.
3. Otherwise construct the next record with `seq = len(log)`, the previous head or genesis, `payload = encode(event)` and the digest above. Return `(log + (record,), facts')`.

The input log is never mutated.

### 5. Verification and its error precedence

**`verify_internal(log) -> IntegrityOk(length, head) | IntegrityError(kind, seq)`**

`head` is the last record's digest or the genesis for an empty log.

Check records by index `i = 0, 1, …`. Check each record in the following order and return the first failure.

1. `shape` if the record is not a `Record`, `seq` is not an `int`, `prev` or `digest` is not a 64-character lowercase hex string, or `payload` is not `bytes`.
2. `seq_gap` if `seq != i`.
3. `prev_link` if `prev` is not the expected value.
4. `digest` if the recomputed digest differs.

`IntegrityError.seq` is always the index `i`. On success return `IntegrityOk(len(log), head)`.

This function checks only internal consistency. It cannot detect a removed tail, an extension or a wholesale rewrite with recomputed digests. Its docstring states these limitations.

**`verify_anchored(log, expected_head, expected_length) -> AnchorOk | IntegrityError | AnchorError(kind, expected, actual)`**

Raise `ValueError` if `expected_length` is not an `int` ≥ 0 or if `expected_head` is not a 64-character lowercase hex string.

Otherwise use this precedence.

1. Return any `verify_internal` failure unchanged.
2. Return `AnchorError("length", expected_length, len(log))` when the lengths differ.
3. Return `AnchorError("head", expected_head, actual_head)` when the heads differ.
4. Return `AnchorOk(length, head)`.

The anchors are kept apart from the log. In this increment they are plain test inputs. There is no claim about the anchors' own integrity, authorship, authenticity or evidence value.

**`fold(log)`**

1. Run `verify_internal` over the whole log. On failure raise the returned `IntegrityError`.
2. Start with `EMPTY`. Decode and apply each record in order. A decoding failure raises `LedgerRejection(Rejection.malformed, seq)`. A rejected application raises `LedgerRejection(reason, seq)`. Stop at the first such rejection.
3. Return the resulting `Facts`.

An integrity failure anywhere takes precedence over a semantic rejection earlier in the log. An integrity failure is never reported as a rejection, nor the reverse.

## Out of scope

- Statuses, `decide`, repair, attempt and failover counters, limits and holds.
- Pause and resume events.
- Eligibility, roster, cooldowns, quarantine and provider-return events.
- Provider adapters and `classify`.
- Persistence, files, SQLite, scheduling, locks, notifications and publication.
- Any VM or VSOCK work.
- Any new dependency. The core uses only the standard library. The tests use pytest.
- Changes to `theseus/`, `OPERATING.md`, `tools/`, the contract, the invariants, or the earlier blocked briefs and their reviews.

## Location

- **Production modules** are the `.py` files directly in `drafts/assurance/ledger/`.
- **Tests** are in `drafts/assurance/ledger/tests/`.

Z0 confirmed this location in decision D-a2. `docs/architecture-contract.md` §8 permits agents to draft runner (Z1) code only under `drafts/assurance/`. `docs/execution-invariants.md` §3 step 3 refuses code under `src/theseus/domain` or `src/theseus/application` until both Phase 0 exit tags exist.

**Production imports** may come only from this allowlist.

- `__future__`
- `collections.abc`
- `dataclasses`
- `datetime`
- `enum`
- `hashlib`
- `json`
- `typing`
- Relative imports within the package

**Test imports** may come only from this allowlist.

- Anything in the production allowlist
- `pytest`, `ast` and `pathlib`
- The ledger's own modules

Size guidance is about 300 lines of production code.

## Acceptance tests

Write the tests first. Review them statically only. No agent runs them.

Each test has a positive control and a denial. Ledger tests L4–L9, L11 and the ledger assertions of L12 assert the exact `Facts` or the exact `Rejection` with the input `Facts` object returned unchanged. Standalone functions in L1–L3, L10 and L12 assert exact return values, exceptions or findings.

Expected values are literals written from this brief. Where a digest is needed, the test rebuilds the preimage from the literal pieces in §4 and hashes it. No expected value is produced by running the code under test.

In the fixtures below, an unqualified rejection reason denotes the corresponding `Rejection` member. Integrity failure pairs denote `IntegrityError(kind, seq)`. Cases with the same starting prefix are independent unless a sequence of operations is explicitly stated.

### Fixtures

`T(i)` is `datetime(2026, 12, 28, 0, 0, i, tzinfo=timezone.utc)`.

`chain(events)` builds a log from events through `encode` and the §4 digest rule. It is a test helper and does not use `append`. `rechain(payloads)` does the same from raw payload bytes.

**G** is the standard log.

| seq | Event |
|---|---|
| 0 | `Started(T(0), "009a-demo", "a"*64)` |
| 1 | `Assigned(T(1), 1, 1, "coder", "codex")` |
| 2 | `Outcome(T(2), 1, "codex", "ok", None)` |
| 3 | `Assigned(T(3), 2, 2, "reviewer", "gemini")` |
| 4 | `Outcome(T(4), 2, "gemini", "ok", "GO")` |

**FG** is the exact expected value of `fold(G)`.

```python
Facts(
    started=True,
    increment="009a-demo",
    config_digest="a"*64,
    last_at=T(4),
    next_assignment=3,
    open_assignment=None,
    current_step=2,
    steps=(
        StepFact(1, "coder", (1,), True),
        StepFact(2, "reviewer", (2,), True),
    ),
    outcomes=(
        OutcomeFact(1, "codex", "ok", None),
        OutcomeFact(2, "gemini", "ok", "GO"),
    ),
    coders=("codex",),
    verdicts=(VerdictFact(2, 2, "gemini", "GO"),),
)
```

**P6** is the log of retries in step 1.

| seq | Event |
|---|---|
| 0 | `Started(T(0), "009a-demo", "a"*64)` |
| 1 | `Assigned(T(1), 1, 1, "coder", "codex")` |
| 2 | `Outcome(T(2), 1, "codex", "timeout", None)` |
| 3 | `Assigned(T(3), 2, 1, "coder", "codex")` |
| 4 | `Outcome(T(4), 2, "codex", "auth", None)` |

`P6[:4]` ends with assignment 2 open.

**P7** is the log with step 1 incomplete and nothing open.

| seq | Event |
|---|---|
| 0 | `Started(T(0), "009a-demo", "a"*64)` |
| 1 | `Assigned(T(1), 1, 1, "coder", "codex")` |
| 2 | `Outcome(T(2), 1, "codex", "crash", None)` |

### L1. Canonical form

**Positive control.** The encodings of the events at G records 0, 1 and 2 equal the following literal payloads, respectively.

```python
payload0 = (
    b'{"at":"2026-12-28T00:00:00.000000Z","config_digest":"'
    + b"a"*64
    + b'","increment":"009a-demo","type":"Started"}'
)
payload1 = b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z","provider":"codex","role":"coder","step":1,"type":"Assigned"}'
payload2 = b'{"assignment":1,"at":"2026-12-28T00:00:02.000000Z","exit_class":"ok","provider":"codex","type":"Outcome","verdict":null}'
```

G's record 0 digest equals:

```python
hashlib.sha256(b"theseus-009a-event-v1\n0\n" + b"0"*64 + b"\n" + payload0).hexdigest()
```

**Denial.** `encode` raises `MalformedEvent` for each of the following individual changes to an otherwise valid event.

- `step=1.0`
- `step=True`
- A naive `at`
- `at` at UTC+1
- `config_digest="A"*64`
- `provider=""`

### L2. Internal integrity

**Positive control.**

- `verify_internal(G) == IntegrityOk(5, G[4].digest)`
- `verify_internal(()) == IntegrityOk(0, "0"*64)`

**Denial.** Make each change independently without recomputing digests.

| Change to G | Exact result |
|---|---|
| Change one byte of record 2's payload | `IntegrityError("digest", 2)` |
| Delete record 2 | `IntegrityError("seq_gap", 2)` |
| Swap records 2 and 3 | `IntegrityError("seq_gap", 2)` |
| Insert a copy of record 2 between records 2 and 3 | `IntegrityError("seq_gap", 3)` |
| Give record 0 `prev="1"*64` | `IntegrityError("prev_link", 0)` |
| Give record 1 `seq="1"` | `IntegrityError("shape", 1)` |

### L3. Anchored integrity

**Positive control.**

- `verify_anchored(G, G[4].digest, 5) == AnchorOk(5, G[4].digest)`
- `verify_anchored((), "0"*64, 0) == AnchorOk(0, "0"*64)`

**Denial.** Use anchors `(G[4].digest, 5)` for each of these logs.

| Log | Exact result |
|---|---|
| `G[:4]` | `AnchorError("length", 5, 4)` |
| G plus a validly chained sixth record carrying `Assigned(T(5), 3, 3, "coder", "codex")` | `AnchorError("length", 5, 6)` |
| `H`, G rechained with `"gemini"` replaced by `"claude"` in records 3 and 4 | `AnchorError("head", G[4].digest, H[4].digest)` |

All three pass `verify_internal`, demonstrating its documented limit. The actual heads are determined from the corresponding literal payloads and §4.

With one byte of G record 2's payload edited without rechaining and anchors `("1"*64, 4)`, return `IntegrityError("digest", 2)`. Internal integrity comes first.

`verify_anchored(G, G[4].digest, -1)` raises `ValueError`.

### L4. Immutability

**Positive control.** `append(G[:3], G[3] event)` returns a new log of length 4 equal to `G[:4]` and the corresponding facts. `G[:3]` is unchanged.

Let `F3 = fold(G[:3])`. After `apply(F3, G[3] event)`, `F3` still equals its original value. Its startup fields are those of FG with `last_at=T(2)`. Its remaining fields are `next_assignment=2`, `open_assignment=None`, `current_step=1`, `steps=(StepFact(1,"coder",(1,),True),)`, `outcomes=(OutcomeFact(1,"codex","ok",None),)`, `coders=("codex",)` and `verdicts=()`.

**Denial.** Setting any field of an event, a `Record`, `Facts`, `StepFact`, `OutcomeFact`, `VerdictFact` or `OpenAssignment` raises `dataclasses.FrozenInstanceError`.

Every collection field of FG is a tuple. The nested `assignments` fields are tuples `(1,)` and `(2,)`, respectively, with `type(v) is int` for every element. The assignment history of the first step of `fold(P6)` is the tuple `(1, 2)` with the same element type.

### L5. Replay

**Positive control.** `fold(G) == FG`, field by field as listed above, twice.

**Denial.** `rechain` of G's payloads with payloads 1 and 2 swapped passes `verify_internal`. `fold` raises `LedgerRejection(unknown_assignment, 1)`.

### L6. Assignment identity

**Positive control.** `fold(P6)` has the startup fields of FG, `last_at=T(4)`, `next_assignment=3`, `open_assignment=None`, `current_step=1`, `steps=(StepFact(1,"coder",(1,2),False),)`, `outcomes=(OutcomeFact(1,"codex","timeout",None), OutcomeFact(2,"codex","auth",None))`, `coders=("codex",)` and `verdicts=()`.

Then `Assigned(T(5), 3, 1, "coder", "gemini")` is accepted. The changed fields are `last_at=T(5)`, `coders=("codex","gemini")`, `steps=(StepFact(1,"coder",(1,2,3),False),)`, `next_assignment=4` and `open_assignment=OpenAssignment(3,1,"coder","gemini")`.

**Denial.**

| Starting facts | Event | Reason |
|---|---|---|
| `fold(P6)` | `Assigned(T(5), 2, 1, "coder", "gemini")` | `assignment_sequence` (reuse) |
| `fold(P6)` | `Assigned(T(5), 4, 1, "coder", "gemini")` | `assignment_sequence` (gap) |
| `fold(P6[:4])` | `Assigned(T(4), 3, 1, "coder", "gemini")` | `assignment_open` |
| `fold(P6[:4])` | `Outcome(T(4), 1, "codex", "timeout", None)` | `stale_outcome` |

The last case is a delayed outcome from the same provider as the open assignment.

### L7. Step structure

**Positive control.** Start each case from `fold(P7)`.

- `Assigned(T(3), 2, 1, "coder", "codex")` is accepted as a retry on the current incomplete step. The changed fields are `last_at=T(3)`, `next_assignment=3`, `open_assignment=OpenAssignment(2,1,"coder","codex")` and `steps=(StepFact(1,"coder",(1,2),False),)`.
- `Assigned(T(3), 2, 2, "reviewer", "gemini")` is accepted as an advance past the incomplete step. The changed fields are `last_at=T(3)`, `next_assignment=3`, `open_assignment=OpenAssignment(2,2,"reviewer","gemini")`, `current_step=2` and `steps=(StepFact(1,"coder",(1,),False), StepFact(2,"reviewer",(2,),False))`.

**Denial.**

- On `fold(P7)`, `Assigned(T(3), 2, 1, "reviewer", "gemini")` gives `step_role`.
- On `fold(P7)`, `Assigned(T(3), 2, 3, "reviewer", "gemini")` gives `step_sequence`.
- After the advance above and `Outcome(T(4), 2, "gemini", "timeout", None)`, returning with `Assigned(T(5), 3, 1, "coder", "codex")` gives `step_sequence`. From that same closed prefix, `Assigned(T(5), 3, 4, "coder", "codex")` also gives `step_sequence`.
- On `fold(G[:3])`, `Assigned(T(3), 2, 1, "coder", "codex")` gives `step_completed`.

### L8. Outcome binding

**Positive control.** Start each case from `fold(G[:4])`.

- `Outcome(T(4), 2, "gemini", "ok", "GO")` is accepted, giving FG.
- `Outcome(T(4), 2, "gemini", "ok", "CHANGES")` is accepted, giving FG with `"CHANGES"` in the second `OutcomeFact` and in `VerdictFact(2,2,"gemini","CHANGES")`.
- `Outcome(T(4), 2, "gemini", "timeout", None)` is accepted, giving FG with the second step `StepFact(2,"reviewer",(2,),False)`, the second outcome `OutcomeFact(2,"gemini","timeout",None)` and `verdicts=()`.

**Denial.**

| Starting facts | Event | Reason |
|---|---|---|
| `fold(G[:4])` | `Outcome(T(4), 2, "claude", "ok", "GO")` | `provider_mismatch` |
| `fold(G[:4])` | `Outcome(T(4), 2, "gemini", "ok", None)` | `missing_verdict` |
| `fold(G[:4])` | `Outcome(T(4), 2, "gemini", "timeout", "GO")` | `unexpected_verdict` |
| `fold(G[:4])` | `Outcome(T(4), 9, "gemini", "ok", "GO")` | `unknown_assignment` |
| `fold(G[:2])` | `Outcome(T(2), 1, "codex", "ok", "GO")` | `unexpected_verdict` |

### L9. Startup, time and precedence

**Positive control.**

- From `EMPTY`, `Started(T(0), "009a-demo", "a"*64)` is accepted. Call the expected facts `F1`. They have `started=True`, `increment="009a-demo"`, `config_digest="a"*64`, `last_at=T(0)` and every other field as in `EMPTY`.
- On FG, `Assigned(T(4), 3, 3, "coder", "codex")` is accepted at equal `at`. The changed fields are `next_assignment=4`, `open_assignment=OpenAssignment(3,3,"coder","codex")`, `current_step=3` and `steps` extended by `StepFact(3,"coder",(3,),False)`. `last_at` remains `T(4)`.

**Denial.**

| Starting facts | Event | Reason |
|---|---|---|
| `EMPTY` | `Assigned(T(0).replace(tzinfo=None), 1, 1, "coder", "codex")` | `malformed` |
| `EMPTY` | `Assigned(T(0), 1, 1, "coder", "codex")` | `not_started` |
| FG | `Started(T(3), "009a-demo", "a"*64)` | `already_started` (rule 3 before 4) |
| FG | `Assigned(T(3), 3, 3, "coder", "codex")` | `time_regression` |
| `fold(P6[:4])` | `Assigned(T(4), 2, 1, "reviewer", "x")` | `assignment_open` (rules 5, 6 and 8 overlap) |

In every rejection, `apply` returns the input object and `append` does not extend the log.

### L10. Import boundary

**Positive control.** The probe finds the production set, the sorted `*.py` files directly in `drafts/assurance/ledger/`. It asserts that the set is non-empty, parses each file with `ast` and finds only allowlisted imports. The same probe accepts the fixture source `import json`.

**Denial.** The same probe flags each of these fixture sources.

- `import subprocess`
- `import os`
- `import anthropic`
- `from theseus import coordinator`
- A call to `__import__("os")`

Files under `tests/` are outside the production set.

### L11. Strict decoding

**Positive control.** `decode(encode(e)) == e` for every event of G. `fold(G)` succeeds with FG.

**Denial.** For each fixture, replace G's record 1 payload and rechain the payloads. Each resulting log passes `verify_internal`. Each replacement gives `Rejection.malformed` from `decode` and makes `fold` raise `LedgerRejection(malformed, 1)`.

Use the following replacement payloads or individual changes to L1's `payload1`.

- `b"\xff"`
- `b"{"`
- A duplicate `"type"` key with value `"Assigned"`
- `"step":1.0` in place of `"step":1`
- `"step":true` in place of `"step":1`
- `"step":NaN` in place of `"step":1`
- `at` without microseconds, `"2026-12-28T00:00:01Z"`
- A space after the first comma
- An extra key `"x":1`
- `"type":"Paused"` in place of `"type":"Assigned"`

**Integrity before semantics.** Rechain G with record 1 carrying `Assigned(T(1), 1, 2, "coder", "codex")`, a `step_sequence` violation. Then edit one byte of record 4's payload without recomputing its digest. `fold` raises `IntegrityError("digest", 4)` even though the earlier semantic violation would otherwise give `LedgerRejection(step_sequence, 1)`.

### L12. Canonical encoding domain

Use L1's literal `payload0` and L9's exact `F1`. The following byte expressions specify raw payloads independently of `encode`. In a Python string literal `"\ud800"` denotes the lone surrogate. In a bytes literal `b"\\ud800"` denotes the six ASCII bytes spelling the JSON escape.

For each case below, build the log with `rechain` from the specified payloads. Every such log passes `verify_internal`. Assert every rejection from `apply` with the original input `Facts` object unchanged.

**Positive control for strings.** With `e = Started(T(0), "009a-demo", "a"*64)`:

- `apply(EMPTY, e) == Accepted(F1)`
- `encode(e) == payload0`
- `decode(payload0) == e`
- `fold(rechain((payload0,))) == F1`

**Escaped lone surrogate in a payload.** Use:

```python
e = Assigned(T(1), 1, 1, "coder", "\ud800")
p = b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z","provider":"\\ud800","role":"coder","step":1,"type":"Assigned"}'
```

- `apply(F1, e) == Rejected(Rejection.malformed, F1)`
- `encode(e)` raises `MalformedEvent`.
- `decode(p) == Rejection.malformed`
- `fold(rechain((payload0, p)))` raises `LedgerRejection(malformed, 1)`.

**Lone-surrogate increment at startup.** Use:

```python
e = Started(T(0), "\ud800", "a"*64)
p = (
    b'{"at":"2026-12-28T00:00:00.000000Z","config_digest":"'
    + b"a"*64
    + b'","increment":"\\ud800","type":"Started"}'
)
```

- `apply(EMPTY, e) == Rejected(Rejection.malformed, EMPTY)`
- `encode(e)` raises `MalformedEvent`.
- `decode(p) == Rejection.malformed`
- `fold(rechain((p,)))` raises `LedgerRejection(malformed, 0)`.

**Integer fixtures.** The following literal byte pieces define the complete payloads. Concatenation inserts the decimal token without quotes. `A(x)` places it in `assignment`, `S(x)` in `step`, and `O(x)` in an outcome's `assignment`.

```python
A(x) = (
    b'{"assignment":' + x
    + b',"at":"2026-12-28T00:00:01.000000Z","provider":"codex","role":"coder","step":1,"type":"Assigned"}'
)
S(x) = (
    b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z","provider":"codex","role":"coder","step":'
    + x + b',"type":"Assigned"}'
)
O(x) = (
    b'{"assignment":' + x
    + b',"at":"2026-12-28T00:00:01.000000Z","exit_class":"ok","provider":"codex","type":"Outcome","verdict":null}'
)
```

These are fixture definitions in mathematical notation. The payload bytes come solely from the displayed literal pieces.

**Accepted maximum integer.** Each event below passes validity. From `F1`, the indicated structural rule is the first one that applies.

| Event `e` | Literal payload `p` | Exact `apply(F1, e)` result | Exact exception from `fold(rechain((payload0, p)))` |
|---|---|---|---|
| `Assigned(T(1), 2147483647, 1, "coder", "codex")` | `A(b"2147483647")` | `Rejected(Rejection.assignment_sequence, F1)` | `LedgerRejection(assignment_sequence, 1)` |
| `Assigned(T(1), 1, 2147483647, "coder", "codex")` | `S(b"2147483647")` | `Rejected(Rejection.step_sequence, F1)` | `LedgerRejection(step_sequence, 1)` |
| `Outcome(T(1), 2147483647, "codex", "ok", None)` | `O(b"2147483647")` | `Rejected(Rejection.unknown_assignment, F1)` | `LedgerRejection(unknown_assignment, 1)` |

For every row, `encode(e) == p` and `decode(p) == e`. The maximum integer is valid even when the supplied history prevents acceptance.

**One above the bound.** Use each of the following pairs independently.

| Event `e` | Literal payload `p` |
|---|---|
| `Assigned(T(1), 2147483648, 1, "coder", "codex")` | `A(b"2147483648")` |
| `Assigned(T(1), 1, 2147483648, "coder", "codex")` | `S(b"2147483648")` |
| `Outcome(T(1), 2147483648, "codex", "ok", None)` | `O(b"2147483648")` |

For every row:

- `apply(F1, e) == Rejected(Rejection.malformed, F1)`
- `encode(e)` raises `MalformedEvent`.
- `decode(p) == Rejection.malformed`
- `fold(rechain((payload0, p)))` raises `LedgerRejection(malformed, 1)`.

**Oversized decimal token.** Use exactly 5,001 decimal digits, a `1` followed by 5,000 zeros. Construct the event's integer arithmetically and the raw token from bytes, without converting the oversized integer to or from a decimal string.

```python
e = Assigned(T(1), 1, 10**5000, "coder", "codex")
p = S(b"1" + b"0"*5000)
```

- `apply(F1, e) == Rejected(Rejection.malformed, F1)`
- `encode(e)` raises `MalformedEvent`.
- `decode(p) == Rejection.malformed`
- `fold(rechain((payload0, p)))` raises `LedgerRejection(malformed, 1)`.

These results are identical with any interpreter integer-string conversion limit, including a disabled limit. The token is rejected before conversion. No conversion-limit exception or `step_sequence` result may escape in this case.

## Assurance limits

None of these tests has been executed. None verifies an invariant. The following references identify groundwork only.

- `docs/architecture-contract.md` §5 for hash chaining.
- `docs/execution-invariants.md` INV-05 for binding an outcome to its assignment.
- `docs/execution-invariants.md` INV-10 and INV-26 for the static import boundary only.

## Review

Z0's decision of 2026-12-28 permits exactly one read-only review of this brief by Claude.

- Codex authors the brief. Claude reviews it without editing it.
- There is no automatic repair round. If the verdict is `CHANGES`, the successor stays blocked.
- After a `GO`, Z0 decides the coding and code-review roles. This brief assigns neither.
- Do not top up Gemini or wait for it as part of this increment.
- No repository code or test execution, provider execution, publishing or PR creation is authorised.

## Done when

For this increment, `done` means **statically reviewed, with execution deferred**. It makes no claim that the tests pass. All of the following must hold.

1. The tests were committed before the code they cover.
2. The **candidate diff** touches only `drafts/assurance/ledger/` and this brief's front matter. The diff runs from this brief's approved commit to the coder's last commit. The review file added afterwards is outside that diff.
3. An eligible non-coder gives `GO` in a static code review that reads only the brief and that diff, and states that nothing was executed.
4. No agent pushed, opened, updated or merged a PR, or published a check, status or assurance result. Agent handoff is by git bundle only.
5. The tests stay unexecuted until Z0 runs them personally or until 0A.R permits agent execution under separately applicable authority. This brief grants no execution authority.