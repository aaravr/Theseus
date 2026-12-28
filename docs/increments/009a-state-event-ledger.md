---
status: blocked
coder:
reviewer:
round: 2
---
# 009a · State and event ledger (uncredited)

**Authority:** Z0's decision of 2026-12-28, which left 009 blocked and split its work into three increments:
- **009a**, this state and event ledger;
- **009b**, the retry and pause policy;
- **009c**, provider routing.

009a is drafted first. It is **uncredited**:
- It executes no provider, and no agent executes repository code.
- It creates no PR and publishes nothing.
- It satisfies no Phase 0A or 0B step, and verifies no invariant.

The Hyper-V bring-up stays closed, and its criterion 4 isn't reopened.

**Basis:** `docs/increments/009-deterministic-orchestration-core.md` (blocked) and its two Codex reviews, which stay unchanged. 009a takes only the ledger part of that brief, and carries over the round 2 findings that apply to a ledger:
- the assignment identity (round 2 B1);
- unconditional no-push (B4);
- replay state, rejection precedence, and integrity kept separate from semantics (S1);
- the diff scope (S3);
- assertions scoped per function (N1).

**Status (2026-12-28): permanently blocked.** The single Codex re-review gave CHANGES (`docs/reviews/009a-brief-round2-codex.md`). Under Z0's decision, no further repair round is authorised, and the Gemini-codes/Codex-reviews assignment does not take effect.

**Review history:**
- **Round 1** (Codex, read-only): CHANGES, recorded in `docs/reviews/009a-brief-round1-codex.md`.
- **Z0's decisions of 2026-12-28:**
  - **Repair round:** exactly **one**, limited to round 1 findings B1–B3 and S1–S3. This revision is that round. N1, a nit, isn't part of the authorised repair, and that text is unchanged.
  - **Re-review:** Codex re-reviews **once**, read-only.
  - **If the re-review is CHANGES:** 009a is **permanently blocked**.
  - **If it is GO:** Gemini codes and Codex reviews the code.
  - **Not authorised:** code execution, provider execution, PR creation or publishing.

## Goal

A pure, append-only record of what happened in one increment, and a pure projection of those facts:
- The **ledger** answers three questions:
  - Is this log intact?
  - Is this event well-formed and consistent with what came before?
  - What facts does the log establish?
- It **decides nothing:**
  - no statuses such as `done` or `blocked`;
  - no counters, limits or holds (009b);
  - no provider eligibility or selection (009c);
  - no `decide` function.

## Execution and publication rules

- **No agent executes repository code or candidate tests**: not the new tests, not `pytest`, not `make check`, not any interpreter on repository files.
  - The ordinary `make check` steps in OPERATING.md ("Coding" step 3, "Reviewing" step 1) are suspended for 009a.
  - Any agent execution needs a separate, explicit Z0 exception. This brief asks for none.
- **No provider execution:** no CLI, model, subprocess or network, in the code or in the work.
- **Agents never push, never open, update or merge pull requests, and never publish checks, statuses or assurance results.** This has no exception. Agents hand work over only as git bundles (`docs/architecture-contract.md`, section 2 rules). Any push or PR is Z0's, or the authorised external publisher's.
- Z0 may run the tests personally. That is Z0's own action. It is not evidence, and it is not a completion condition.

## In scope (only this)

### 1. Events and their validity

Every event is a frozen dataclass with a `type` and an `at`. 009a defines exactly three types. 009b and 009c may add types later, under a new schema version.

| Type | Fields (all required, no others) |
|---|---|
| `Started` | `at`, `increment` (non-empty string), `config_digest` (exactly 64 characters from `0-9a-f`, opaque to 009a) |
| `Assigned` | `at`, `assignment` (integer ≥ 1), `step` (integer ≥ 1), `role` (`"coder"` \| `"reviewer"`), `provider` (non-empty string) |
| `Outcome` | `at`, `assignment` (integer ≥ 1), `provider` (non-empty string), `exit_class` (`"ok"` \| `"semantic_failure"` \| `"quota"` \| `"auth"` \| `"timeout"` \| `"crash"`), `verdict` (`"GO"` \| `"CHANGES"` \| `None`) |

**Validity (rule 1, `malformed`).** An event is valid when:
- it is one of the three classes;
- each field has exactly the stated type. "Integer" means `type(v) is int`, so `True` and `False` are **not** integers.
- every value is in range;
- `at` is a `datetime` with `at.utcoffset() == timedelta(0)` and year 2000–9999.

Event constructors do no validation. Validation belongs to `apply` (rule 1) and to `encode`, which raises `MalformedEvent` for an invalid event.

**Identity (from round 2 B1):**
- A **step** is the logical unit of work: one coding round or one review.
- An **assignment** is one launch within a step. A retry or a failover of the same step is a **new assignment with the same step**.
- Assignment numbers are issued 1, 2, 3 … with no gaps and no reuse.
- An `Outcome` names its assignment, never its step. So a delayed outcome from an earlier launch, even by the same provider, is recognisable and rejected.

### 2. Facts (the projection) — round 1 B1, S1

`Facts` is a frozen dataclass. Every collection in it is a **tuple of frozen dataclasses or of strings**: no lists, dicts or sets. A `Facts` value can therefore never change after it is returned. Its fields:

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
| `outcomes` | `tuple[OutcomeFact, ...]`, ordered by `assignment` | `OutcomeFact(assignment, provider, exit_class, verdict)`, **closed assignments only** | `()` |
| `coders` | `tuple[str, ...]` | Each provider named in an `Assigned` with role `coder`, **whatever its outcome**, once, in first-seen order | `()` |
| `verdicts` | `tuple[VerdictFact, ...]`, in acceptance order | `VerdictFact(step, assignment, reviewer, verdict)` | `()` |

- **`EMPTY`** is the module constant holding the values in the last column. `fold(())` returns `EMPTY`.
- **`apply(facts, event)`** returns `Accepted(facts')` or `Rejected(reason, facts)`, where `facts` is the same object it was given.
- **Effects of accepted events:**
  - **`Started`:** sets `started = True`, `increment`, `config_digest` and `last_at`. Nothing else changes.
  - **`Assigned`:**
    - sets `open_assignment`, `next_assignment += 1` and `current_step = max(current_step, step)`;
    - appends the assignment number to the step's `StepFact`, creating it with `completed = False` if it is new;
    - adds `provider` to `coders` if the role is `coder` and the provider is not already there.
  - **`Outcome`:**
    - clears `open_assignment` and appends an `OutcomeFact`;
    - marks the step `completed` if the role is `coder` and `exit_class` is `ok`, or if the role is `reviewer` and `verdict` is not `None`;
    - in that reviewer case, also appends a `VerdictFact`.
  - Every accepted event sets `last_at = at`.

Nothing else is derived. Repair, attempt and failover counts and statuses are 009b's, computed from these facts.

### 3. Event rejection: rules and precedence — round 1 B1, B3

`apply` checks the rules **in this order** and returns the **first** that applies. A rejected event is never appended. Each reason is a member of one `Rejection` enum.

| # | Reason | Applies when |
|---|---|---|
| 1 | `malformed` | The event is not valid (§1). Checked first, before and after `Started` |
| 2 | `not_started` | `facts.started` is `False` and the event is a valid non-`Started` event |
| 3 | `already_started` | `facts.started` is `True` and the event is a `Started` |
| 4 | `time_regression` | `facts.last_at` is not `None` and `event.at < facts.last_at`. An equal `at` passes |
| 5 | `assignment_open` | `Assigned` and `open_assignment` is not `None` |
| 6 | `assignment_sequence` | `Assigned` and `assignment != next_assignment` (reuse or a gap) |
| 7 | `step_sequence` | `Assigned` and `step` is neither `current_step` nor `current_step + 1`. So with `current_step` 0 the step must be 1, and returning to any step below `current_step` is rejected |
| 8 | `step_role` | `Assigned`, `step == current_step`, and that step's `role` differs |
| 9 | `step_completed` | `Assigned`, `step == current_step`, and that step is `completed` |
| 10 | `unknown_assignment` | `Outcome` and `assignment >= next_assignment` (never issued) |
| 11 | `stale_outcome` | `Outcome`, the assignment was issued, and it isn't `open_assignment.assignment` (so it already has its outcome) |
| 12 | `provider_mismatch` | `Outcome` and `provider != open_assignment.provider` |
| 13 | `missing_verdict` | `Outcome`, the open role is `reviewer`, `exit_class` is `ok`, and `verdict` is `None` |
| 14 | `unexpected_verdict` | `Outcome`, `verdict` is not `None`, and either the open role is `coder` or `exit_class` is not `ok` |

- A first, valid `Started` applied to `EMPTY` passes rules 1–4 and is accepted. Rule 4 doesn't apply, because `last_at` is `None`.
- Rules 10 and 11 split every `Outcome` exactly. It is either never issued (10), issued and closed (11), or the open assignment (it goes on to rules 12–14).
- The ledger enforces only **structure**. Some things are left to 009b and 009c:
  - whether a retry, or a step advanced past an incomplete one, is *permitted*;
  - whether a reviewer is *eligible*;
  - whether the task is finished.

  For example, an `Assigned(reviewer, p)` with `p` in `coders` is structurally valid here. 009c is what refuses it.

### 4. Encoding, decoding and digests — round 1 B2

- **Canonical encoding.** `encode(event) -> bytes` raises `MalformedEvent` for an invalid event. Otherwise it returns `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`, where `obj` is a dict holding:
  - `"type"`, the class name;
  - every field, with `at` rendered as `at.strftime("%Y-%m-%dT%H:%M:%S.%fZ")` (always 27 characters: microseconds, and the literal `Z`);
  - `verdict: None`, encoded as `null`.
- **Strict decoding.** `decode(data: bytes) -> Event | Rejection.malformed` applies these steps in order. Any failure gives `malformed`.
  1. `data.decode("utf-8")`, in strict mode.
  2. `json.loads(...)` with:
     - an `object_pairs_hook` that rejects duplicate keys;
     - a `parse_float` that rejects any number with a fraction or exponent;
     - a `parse_constant` that rejects `NaN`, `Infinity` and `-Infinity`.
  3. The result is a JSON object whose `"type"` is one of the three names. Its key set is exactly `type`, `at` and that type's fields.
  4. `at` is a 27-character string that `datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ")` parses. The result is made UTC-aware with `.replace(tzinfo=timezone.utc)`.
  5. The resulting event is valid (§1).
  6. **Canonical check:** `encode(event) == data`, byte for byte. This rejects:
     - extra whitespace;
     - a different key order;
     - `\u` escapes where `ensure_ascii=False` would emit the character;
     - any other non-canonical form.
- **Digest bytes.** For record i:
  - `seq` is the Python `int` i;
  - `prev` is a 64-character lowercase hex `str`: for record 0 the genesis `"0" * 64`, otherwise record i−1's `digest`;
  - the preimage is `b"theseus-009a-event-v1\n" + str(seq).encode("ascii") + b"\n" + prev.encode("ascii") + b"\n" + payload`. `str(seq)` is decimal, with no sign, padding or quotes, and `prev` is unquoted.
  - `digest = hashlib.sha256(preimage).hexdigest()`. The digest never covers itself.
- **Records and append.** A `Record(seq, prev, payload: bytes, digest)` is a frozen dataclass, and a log is a tuple of records. `append(log, event)` works in order:
  1. it computes `fold(log)`, which raises `IntegrityError` or `LedgerRejection` if the log is bad;
  2. it calls `apply`; a `Rejected` result is returned unchanged;
  3. otherwise it returns `(log + (record,), facts')`.

  The input log is never mutated.

### 5. Verification and its error precedence — round 1 B2, S2

- **`verify_internal(log) -> IntegrityOk(length, head) | IntegrityError(kind, seq)`.**
  - `head` is the last record's digest, or the genesis for an empty log.
  - Records are checked by index i = 0, 1, …. Each record is checked in this order, and the **first failure** is returned:
    1. `shape`: the record isn't a `Record`, `seq` isn't an `int`, `prev` or `digest` isn't a 64-character lowercase hex string, or `payload` isn't `bytes`;
    2. `seq_gap`: `seq != i`;
    3. `prev_link`: `prev` isn't the expected value;
    4. `digest`: the recomputed digest differs.
  - `IntegrityError.seq` is always the index i.
  - It checks only internal consistency. It **cannot** detect a removed tail, an extension, or a wholesale rewrite with recomputed digests, and its docstring says so.
- **`verify_anchored(log, expected_head, expected_length) -> AnchorOk | IntegrityError | AnchorError(kind, expected, actual)`.**
  - It raises `ValueError` if `expected_length` isn't an `int` ≥ 0, or if `expected_head` isn't a 64-character lowercase hex string.
  - Otherwise it uses this precedence:
    1. any `verify_internal` failure, returned as it is;
    2. `AnchorError("length", expected_length, len(log))` when the lengths differ;
    3. `AnchorError("head", expected_head, actual_head)` when the heads differ;
    4. `AnchorOk(length, head)`.
  - The anchors are kept apart from the log. In 009a they are plain test inputs.
  - **Not claimed:** the anchors' own integrity, authorship or authenticity, or any evidence value.
- **`fold(log)`: integrity always comes first.**
  - It runs `verify_internal` over the **whole** log, and raises `IntegrityError` on failure.
  - Only then does it `decode` and `apply` each record in order, raising `LedgerRejection(reason, seq)` at the first rejection.
  - So an integrity failure anywhere takes precedence over a semantic rejection earlier in the log. An integrity failure is never reported as a rejection, nor the reverse.

## Out of scope

- Statuses, `decide`, and the repair, attempt and failover counters, limits and holds: all of these are **009b**.
- Pause and resume events: **009b**.
- Eligibility, roster, cooldowns, quarantine and provider-return events: **009c**.
- Provider adapters and `classify`: 009c, or later.
- Persistence, files, SQLite, scheduling, locks, notifications and publication.
- Any VM or VSOCK work.
- Any new dependency. The core uses only the standard library; the tests use pytest.
- Changes to `theseus/`, `OPERATING.md`, `tools/`, the contract, the invariants, or the 009 brief and its reviews.

## Location

- **Production modules:** the `.py` files directly in `drafts/assurance/ledger/`.
- **Tests:** `drafts/assurance/ledger/tests/`.
- **Decision:** Z0 confirmed this location (D-a2).
- **Why:** contract §8 lets agents draft runner (Z1) code only under `drafts/assurance/`. `execution-invariants.md` §3.3 refuses code under `src/theseus/domain` or `src/theseus/application` until the Phase 0 exit tags exist.
- **Production imports** (S3) may come only from this allowlist:
  - `__future__`;
  - `collections.abc`;
  - `dataclasses`;
  - `datetime`;
  - `enum`;
  - `hashlib`;
  - `json`;
  - `typing`;
  - relative imports within the package.
- **Test imports** (S3) may be:
  - anything in the production allowlist;
  - `pytest`, `ast` and `pathlib`;
  - the ledger's own modules.

  Tests use nothing else.
- **Size:** guidance only, about 300 lines of production code.

## Acceptance tests (written first; static review only; nobody runs them as an agent)

Each test has a positive control and a denial. **Ledger tests** (L4–L9 and L11) assert the exact `Facts`, or the exact `Rejection` with the input `Facts` object returned unchanged. **Standalone functions** (L1–L3, L10) assert exact return values or findings.

Expected values are literals written from this brief. Where a digest is needed, the test rebuilds the preimage from the literal pieces in §4 and hashes it. No expected value is produced by running the code under test.

**Fixtures.** `T(i)` is `datetime(2026, 12, 28, 0, 0, i, tzinfo=timezone.utc)`. `chain(events)` builds a log from events through `encode` and the §4 digest rule; it is a test helper and doesn't use `append`. `rechain(payloads)` does the same from raw payload bytes.

**G** (the standard log):

| seq | event |
|---|---|
| 0 | `Started(T(0), "009a-demo", "a"*64)` |
| 1 | `Assigned(T(1), 1, 1, "coder", "codex")` |
| 2 | `Outcome(T(2), 1, "codex", "ok", None)` |
| 3 | `Assigned(T(3), 2, 2, "reviewer", "gemini")` |
| 4 | `Outcome(T(4), 2, "gemini", "ok", "GO")` |

**FG** = `fold(G)`. It is exactly:
- `started=True`, `increment="009a-demo"`, `config_digest="a"*64`, `last_at=T(4)`;
- `next_assignment=3`, `open_assignment=None`, `current_step=2`;
- `steps=(StepFact(1,"coder",(1,),True), StepFact(2,"reviewer",(2,),True))`;
- `outcomes=(OutcomeFact(1,"codex","ok",None), OutcomeFact(2,"gemini","ok","GO"))`;
- `coders=("codex",)`, `verdicts=(VerdictFact(2,2,"gemini","GO"),)`.

**P6** (retries in step 1):

| seq | event |
|---|---|
| 0 | `Started(T(0), "009a-demo", "a"*64)` |
| 1 | `Assigned(T(1), 1, 1, "coder", "codex")` |
| 2 | `Outcome(T(2), 1, "codex", "timeout", None)` |
| 3 | `Assigned(T(3), 2, 1, "coder", "codex")` |
| 4 | `Outcome(T(4), 2, "codex", "auth", None)` |

`P6[:4]` ends with assignment 2 open.

**P7** (step 1 incomplete, nothing open) = `Started(T(0), …)`, then `Assigned(T(1), 1, 1, "coder", "codex")`, then `Outcome(T(2), 1, "codex", "crash", None)`.

| Test | Positive control | Denial |
|---|---|---|
| L1 canonical form | `encode(G[1] event)` equals `b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z","provider":"codex","role":"coder","step":1,"type":"Assigned"}'`. There is one such literal for each type, including `"verdict":null`. G's record 0 digest equals `sha256(b"theseus-009a-event-v1\n0\n" + b"0"*64 + b"\n" + payload0).hexdigest()` | `encode` raises `MalformedEvent` for: `step=1.0`; `step=True`; a naive `at`; `at` at UTC+1; `config_digest="A"*64`; `provider=""` |
| L2 internal integrity | `verify_internal(G) == IntegrityOk(5, G[4].digest)`. `verify_internal(()) == IntegrityOk(0, "0"*64)` | Each result is exact: one byte of record 2's payload changed gives `(digest, 2)`; record 2 deleted gives `(seq_gap, 2)`; records 2 and 3 swapped give `(seq_gap, 2)`; a copy of record 2 inserted between records 2 and 3 gives `(seq_gap, 3)`; record 0 with `prev="1"*64` gives `(prev_link, 0)`; record 1 with `seq="1"` gives `(shape, 1)` |
| L3 anchored integrity | `verify_anchored(G, G[4].digest, 5) == AnchorOk(5, G[4].digest)`. `verify_anchored((), "0"*64, 0) == AnchorOk(0, "0"*64)` | With anchors `(G[4].digest, 5)`: `G[:4]` gives `AnchorError("length", 5, 4)`. G plus a validly chained sixth record gives `AnchorError("length", 5, 6)`. G rechained with `"gemini"` replaced by `"claude"` gives `AnchorError("head", G[4].digest, <its head>)`. **All three pass `verify_internal`**, the documented limit. Integrity comes first: an edited record with wrong anchors gives the `IntegrityError`. `expected_length=-1` raises `ValueError` |
| L4 immutability | `append(G[:3], G[3] event)` returns a new log of length 4, and `G[:3]` is unchanged. `F3 = fold(G[:3])`, then `apply(F3, G[3] event)`. `F3` still equals the value it had before | Setting any field of an event, a `Record`, `Facts`, `StepFact`, `OutcomeFact`, `VerdictFact` or `OpenAssignment` raises `dataclasses.FrozenInstanceError`. Every collection field of `FG` is a `tuple` |
| L5 replay | `fold(G) == FG`, field by field as listed above, twice | `rechain` of G's payloads with seq 1 and 2 swapped passes `verify_internal`. `fold` raises `LedgerRejection(unknown_assignment, 1)`, not an integrity error |
| L6 assignment identity | `fold(P6)` has `steps=(StepFact(1,"coder",(1,2),False),)`, `next_assignment=3` and `open_assignment=None`. Then `Assigned(T(5), 3, 1, "coder", "gemini")` is accepted, giving `coders=("codex","gemini")`, `steps=(StepFact(1,"coder",(1,2,3),False),)`, `next_assignment=4` and `open_assignment=OpenAssignment(3,1,"coder","gemini")` | On `fold(P6)`: `Assigned(T(5), 2, 1, "coder", "gemini")` gives `assignment_sequence` (reuse), and `Assigned(T(5), 4, 1, …)` gives `assignment_sequence` (gap). On `fold(P6[:4])`: `Assigned(T(4), 3, 1, "coder", "gemini")` gives `assignment_open`. The delayed `Outcome(T(4), 1, "codex", "timeout", None)` gives `stale_outcome` |
| L7 step structure | On `fold(P7)`: a retry on the current incomplete step, `Assigned(T(3), 2, 1, "coder", "codex")`, is accepted. Separately, advancing past the incomplete step, `Assigned(T(3), 2, 2, "reviewer", "gemini")`, is accepted, giving `current_step=2` | On `fold(P7)`: `Assigned(T(3), 2, 1, "reviewer", "gemini")` gives `step_role`, and `Assigned(T(3), 2, 3, …)` gives `step_sequence`. After the advance and `Outcome(T(4), 2, "gemini", "timeout", None)`, returning with `Assigned(T(5), 3, 1, "coder", "codex")` gives `step_sequence`, and so does step 4. On `fold(G[:3])`: `Assigned(T(3), 2, 1, "coder", "codex")` gives `step_completed` |
| L8 outcome binding | On `fold(G[:4])`: `Outcome(T(4), 2, "gemini", "ok", "GO")` and `Outcome(T(4), 2, "gemini", "ok", "CHANGES")` are each accepted, with the matching `VerdictFact`. `Outcome(T(4), 2, "gemini", "timeout", None)` is accepted, giving `StepFact(2,"reviewer",(2,),False)` and no verdict | On `fold(G[:4])`: `provider="claude"` gives `provider_mismatch`; `("ok", None)` gives `missing_verdict`; `("timeout", "GO")` gives `unexpected_verdict`; assignment 9 gives `unknown_assignment`. On `fold(G[:2])`: `Outcome(T(2), 1, "codex", "ok", "GO")` gives `unexpected_verdict` |
| L9 startup, time and precedence | From `EMPTY`: `Started(T(0), "009a-demo", "a"*64)` is accepted, giving `started=True`, `increment`, `config_digest`, `last_at=T(0)` and every other field as in `EMPTY`. On `FG`: `Assigned(T(4), 3, 3, "coder", "codex")` is accepted (equal `at`) | From `EMPTY`: an `Assigned` with a naive `at` gives `malformed`; `Assigned(T(0), 1, 1, "coder", "codex")` gives `not_started`. On `FG`: `Started(T(3), …)` gives `already_started` (rule 3 before 4); `Assigned(T(3), 3, 3, "coder", "codex")` gives `time_regression`. On `fold(P6[:4])`: `Assigned(T(4), 2, 1, "reviewer", "x")` breaks rules 5, 6 and 8, and gives `assignment_open`. In every rejection, `apply` returns the input object and `append` doesn't extend the log |
| L10 import boundary | The probe finds the production set: the sorted `*.py` files directly in `drafts/assurance/ledger/`. It asserts the set is **non-empty**, parses each with `ast`, and finds only allowlisted imports. The same probe accepts the fixture source `import json` | The same probe flags these fixture sources: `import subprocess`; `import os`; `import anthropic`; `from theseus import coordinator`; a call to `__import__("os")`. Files under `tests/` are outside the production set |
| L11 strict decoding | `decode(encode(e)) == e` for every event of G. `fold(G)` succeeds | Each fixture below is a log whose record 1 payload is replaced and then rechained, so it passes `verify_internal`. Each makes `fold` raise `LedgerRejection(malformed, 1)`. The replacement payloads: `b"\xff"`; `b"{"`; a duplicate `"type"` key; `"step":1.0`; `"step":true`; `"step":NaN`; `at` without microseconds (`"2026-12-28T00:00:01Z"`); G's record 1 payload with a space after the first comma; an extra key `"x":1`; `"type":"Paused"`. Integrity before semantics: G with record 1 rechained as `Assigned(T(1), 1, 2, …)` (a `step_sequence` violation) and record 4's payload then edited raises `IntegrityError(digest, 4)`, not `LedgerRejection(step_sequence, 1)` |

**Not claimed:** none of this verifies an invariant, and none of it has been executed. The references are groundwork only:
- contract §5 (hash chain);
- INV-05, since an outcome is bound to its assignment;
- INV-10 and INV-26 (the static import part).

## Decisions (Z0, 2026-12-28)

- **D-a1, review:** one read-only Codex review (round 1: CHANGES), one repair round (this revision) and one read-only Codex re-review. A CHANGES result means 009a is permanently blocked.
- **D-a2, location:** `drafts/assurance/ledger/`.
- **D-a3, roles, only after a GO:** Gemini codes and Codex reviews the code. Codex's brief reviews are not coding.

## Done when

For 009a, `done` means **statically reviewed, with execution deferred**. It doesn't mean the tests pass. All of these hold:
1. The tests were committed before the code they cover.
2. The **candidate diff** touches only the D-a2 directory and this brief's front matter. The diff runs from this brief's approved commit to the coder's last commit. The review file added afterwards isn't part of it.
3. An eligible non-coder gives GO in a static code review that reads only the brief and that diff, and states that nothing was executed.
4. No agent pushed, opened a PR or published a status. Handoff is by git bundle, or as Z0 directs.
5. The tests stay unexecuted until Z0 runs them personally, or until 0A.R permits agent execution.

## Round 2 repair map

| Finding | Where |
|---|---|
| B1 initial projection, first `Started` | §2 (`EMPTY`, effects), §3 rules 2–4 and the notes; L9 |
| B2 decoding, digest bytes, verification errors | §4 (encode, decode, digest bytes), §5 (precedence, return shapes); L1, L2, L3, L11 |
| B3 L6 and L7 rules | §3 rules 5–11 and the notes; fixtures P6 and P7; L6, L7 |
| S1 projection and immutability | §2 (tuple-only `Facts`, closed outcomes only, unique coders); FG; L4, L5 |
| S2 integrity and precedence controls | §5 (`fold` integrity first); L2 (fixed insert); L9 (equal time, time regression); L11 (integrity over semantics) |
| S3 test imports | Location (production and test allowlists); L10 (non-empty set) |
| N1 (nit) | Not in the authorised repair; unchanged |
