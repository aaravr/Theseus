---
status: blocked
coder:
reviewer:
round: 1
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

**Review:** none is requested by this draft. Z0 decides whether and when a review happens.

**Status (2026-12-28): blocked.** Z0 authorised one read-only Codex review with no repair round, and kept the location at `drafts/assurance/ledger/` (D-a2). The review gave CHANGES (`docs/reviews/009a-brief-round1-codex.md`), so 009a stays blocked. The conditional assignment, Gemini to code and Codex to review, does not take effect.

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

### 1. Events

Every event is a frozen dataclass with a `type` and an `at`. `at` is a timezone-aware UTC instant; in the canonical form it is an ISO-8601 string ending in `Z`, at microsecond precision. 009a defines exactly three types. 009b and 009c may add types later, under a new schema version.

| Type | Fields (all required, no others) |
|---|---|
| `Started` | `increment` (non-empty string), `config_digest` (64 lowercase hex characters, opaque to 009a) |
| `Assigned` | `assignment` (integer ≥ 1), `step` (integer ≥ 1), `role` (`coder` \| `reviewer`), `provider` (non-empty string) |
| `Outcome` | `assignment` (integer ≥ 1), `provider` (non-empty string), `exit_class` (`ok` \| `semantic_failure` \| `quota` \| `auth` \| `timeout` \| `crash`), `verdict` (`GO` \| `CHANGES` \| `null`) |

**Identity (from round 2 B1):**
- A **step** is the logical unit of work: one coding round or one review.
- An **assignment** is one launch within a step. A retry or a failover of the same step is a **new assignment with the same step**.
- Assignment numbers are issued 1, 2, 3 … with no gaps and no reuse.
- An `Outcome` names its assignment, never its step. So a delayed outcome from an earlier launch, even by the same provider, is recognisable and rejected.

### 2. Facts (the projection)

`fold(log) -> Facts` and `apply(facts, event) -> Accepted(facts') | Rejected(reason, facts)` are pure. `Facts` is a frozen value holding exactly these fields:
- `increment`, `config_digest`, and `last_at`, the `at` of the last accepted event.
- `next_assignment`: the number the next `Assigned` must carry. It starts at 1.
- `open_assignment`: the assignment with no `Outcome` yet, as `(assignment, step, role, provider)`, or none.
- `current_step`: the highest step assigned so far (0 before any).
- `steps`: for each step:
  - its `role`;
  - its assignment numbers, in order;
  - `completed`. A step completes when a coder assignment's outcome is `ok`, or when a reviewer assignment's outcome carries a verdict.
- `outcomes`: for each assignment, its `(provider, exit_class, verdict)`.
- `coders`: every provider ever named in an `Assigned` with `role: coder`, **whatever its outcome**, in first-seen order.
- `verdicts`: the ordered list of `(step, assignment, reviewer, verdict)`.

Nothing else is derived. Repair counts, attempt counts, failover counts and statuses are 009b's, computed from these facts.

### 3. Event rejection: rules and precedence

`apply` checks an event against these rules **in this order**, and returns the **first** reason that applies:
- The `Facts` are always returned unchanged.
- A rejected event is never appended.
- Each reason is a member of one `Rejection` enum.

| # | Reason | When |
|---|---|---|
| 1 | `malformed` | Any of these: an unknown `type`, a missing or extra field, a wrong value type, an out-of-range value, a naive or non-UTC `at`, a float anywhere |
| 2 | `not_started` | Any event before a `Started` |
| 3 | `already_started` | A second `Started` |
| 4 | `time_regression` | An `at` earlier than `last_at` (an equal `at` is accepted) |
| 5 | `assignment_open` | An `Assigned` while `open_assignment` is set |
| 6 | `assignment_sequence` | An `Assigned` whose `assignment` ≠ `next_assignment` (reuse or a gap) |
| 7 | `step_sequence` | An `Assigned` whose `step` is below `current_step`, or above `current_step + 1` |
| 8 | `step_role` | An `Assigned` to an existing step with a different `role` |
| 9 | `step_completed` | An `Assigned` to a step already `completed` |
| 10 | `unknown_assignment` | An `Outcome` for an assignment number never issued |
| 11 | `stale_outcome` | An `Outcome` for an issued assignment that already has its outcome |
| 12 | `provider_mismatch` | An `Outcome` whose `provider` isn't the open assignment's provider |
| 13 | `missing_verdict` | A reviewer `Outcome` with `exit_class: ok` and `verdict: null` |
| 14 | `unexpected_verdict` | A non-null `verdict` on a coder outcome, or on any outcome whose `exit_class` isn't `ok` |

The ledger enforces only **structure**. Some things are left to 009b and 009c:
- whether a retry or a new step is *permitted*;
- whether a reviewer is *eligible*;
- whether the task is finished.

For example, an `Assigned(reviewer, p)` with `p` in `coders` is structurally valid here. 009c is what refuses it.

### 4. Records and integrity, kept separate from semantics

- **A record** is a frozen dataclass: `seq`, `prev`, `event` (the canonical payload bytes) and `digest`. A log is a tuple of records. `append(log, event)` validates the event against `fold(log)` and returns a new tuple, or the `Rejected`. The input is never mutated.
- **Canonical payload:** `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`. `obj` is the event as a dict that includes `type`. Only these value types are allowed:
  - strings;
  - integers;
  - `null`;
  - for `type`, its fixed string.

  No floats or booleans, so the encoding is unambiguous.
- **Chain:**
  - `seq` is i, counting from 0;
  - `prev` of record 0 is 64 ASCII zeros; otherwise it is the `digest` of record i−1;
  - `digest` is the lowercase hex SHA-256 of `b"theseus-009a-event-v1\n" + ascii(seq) + b"\n" + ascii(prev) + b"\n" + payload`. It never includes itself.
- **`verify_internal(log) -> IntegrityOk | IntegrityError(kind, seq)`**, where `kind` is `seq_gap`, `prev_link` or `digest`. Records are checked in order, and each record in the order `seq`, then `prev`, then `digest`. The first failure is reported. It checks contiguity, the links and the recomputed digests only. It **cannot** detect a removed tail, an extension, or a wholesale rewrite with recomputed digests, and it says so in its docstring.
- **`verify_anchored(log, expected_head, expected_length)`** runs `verify_internal`. It then reports `length` or `head` when `len(log)` or the last digest differs from the anchors. For an empty log, the head is the genesis value. The anchors are kept apart from the log; in 009a they are plain test inputs. **Not claimed:**
  - the anchors' own integrity;
  - authorship or authenticity;
  - any evidence value.
- **Integrity and semantics are separate errors.** `fold(log)` runs `verify_internal` first and raises `IntegrityError` on failure. Only then does it decode and `apply` each record, raising `LedgerRejection(reason, seq)` at the first rejected event. An integrity failure is never reported as an event rejection, nor the reverse.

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
- **Why:** contract §8 lets agents draft runner (Z1) code only under `drafts/assurance/`. `execution-invariants.md` §3.3 refuses code under `src/theseus/domain` or `src/theseus/application` until the Phase 0 exit tags exist. Z0 may choose another directory **beneath `drafts/assurance/`**, and nowhere else.
- **Imports:** production modules may import only:
  - `__future__`;
  - `collections.abc`;
  - `dataclasses`;
  - `datetime`;
  - `enum`;
  - `hashlib`;
  - `json`;
  - `typing`.

  Tests may also import `pytest`.
- **Size:** guidance only, about 250 lines of production code.

## Acceptance tests (written first; static review only; nobody runs them as an agent)

Each test has a positive control and a denial:
- **Ledger tests (L4–L9)** assert the exact `Facts`, or the exact `Rejection` with the input `Facts` unchanged.
- **Standalone functions (L1–L3, L10)** assert exact return values or findings.

The fixed log **G** used below:

| seq | event |
|---|---|
| 0 | `Started(increment "009a-demo", config_digest "a"×64)` |
| 1 | `Assigned(assignment 1, step 1, coder, "codex")` |
| 2 | `Outcome(1, "codex", ok, null)` |
| 3 | `Assigned(2, step 2, reviewer, "gemini")` |
| 4 | `Outcome(2, "gemini", ok, "GO")` |

It uses the instants 2026-12-28T00:00:0iZ, with i the seq.

| Test | Positive control | Denial |
|---|---|---|
| L1 canonical form | For each event type, the payload bytes equal a literal written in the test, for example `{"assignment":1,"at":"2026-12-28T00:00:01.000000Z","provider":"codex","role":"coder","step":1,"type":"Assigned"}`. Each digest equals `hashlib.sha256` of the preimage, rebuilt in the test from the spec's literal pieces | A float field, a boolean field or a naive `at` is `malformed` and has no payload |
| L2 internal integrity | G passes `verify_internal` | Each is reported with the exact `kind` and `seq`: an edited byte in record 2 (`digest`, 2); record 2 deleted (`seq_gap`, 2); records 2 and 3 swapped (`seq_gap`, 2); an inserted record (`seq_gap`); a wrong genesis (`prev_link`, 0) |
| L3 anchored integrity | G with its true head and length 5 passes `verify_anchored`. So does the empty log, with the genesis head and length 0 | G cut to 4 records, G extended by a valid sixth record, and G rewritten with a different provider and recomputed digests all **pass** `verify_internal` (the documented limit) and **fail** `verify_anchored` (`length`, `length` and `head` respectively) |
| L4 immutability | `append` returns a new tuple. The input log keeps its length and digests | Assigning to a field of an event, record or `Facts` raises `dataclasses.FrozenInstanceError` |
| L5 replay | `fold(G)` twice gives equal `Facts`. The asserted values: `next_assignment` 3, no `open_assignment`, `current_step` 2, steps 1 and 2 completed, `coders` `("codex",)`, `verdicts` `((2, 2, "gemini", "GO"),)` | G's events with seq 1 and 2 swapped, then re-chained with recomputed digests, pass `verify_internal`. `fold` then raises `LedgerRejection(unknown_assignment, 1)`, not an integrity error |
| L6 assignment identity | After `Outcome(1, codex, timeout)`, `Assigned(2, step 1, coder, codex)` is accepted as a retry of step 1. After an `auth` outcome, `Assigned(3, step 1, coder, gemini)` is accepted. `coders` is then `("codex", "gemini")` | Reusing `assignment 2` gives `assignment_sequence`, and so does skipping to `4`. An `Assigned` while 2 is open gives `assignment_open`. The delayed `Outcome(1, codex, …)` after assignment 2 was issued gives `stale_outcome` |
| L7 step structure | A new step at `current_step + 1` is accepted. So is a further assignment to an incomplete step | With `current_step` 2, step 1 gives `step_sequence`, and so does step 4. With `current_step` 1: a reviewer assigned to coder step 1 gives `step_role`; after step 1's coder `ok`, a coder assigned to step 1 gives `step_completed` |
| L8 outcome binding | The reviewer outcomes `ok`+`GO` and `ok`+`CHANGES` are accepted and recorded in `verdicts`. A reviewer `timeout` with null verdict is accepted and leaves the step incomplete | Each is rejected with that reason: a wrong provider (`provider_mismatch`); a reviewer `ok` with null verdict (`missing_verdict`); a verdict on a coder outcome, or on a reviewer `timeout` (`unexpected_verdict`); an outcome for assignment 9 (`unknown_assignment`) |
| L9 precedence and no change | Each valid event of G is accepted | An event breaking several rules gets the earliest reason in §3: a second `Started` with an earlier `at` gives `already_started`; an `Assigned` with a reused number to a completed step, while another assignment is open, gives `assignment_open`. Any event before `Started` gives `not_started`. In every rejection the returned `Facts` equals the input, and `append` doesn't extend the log |
| L10 import boundary | An AST probe over the production modules finds only allowlisted imports. The same probe accepts the fixture string `import json` | The same probe flags the fixture strings `import subprocess`, `import os`, `import anthropic` and `from theseus import coordinator`. Test files are outside the production boundary |

**Not claimed:** none of this verifies an invariant, and none of it has been executed. The references are groundwork only:
- contract §5 (hash chain);
- INV-05, since an outcome is bound to its assignment;
- INV-10 and INV-26 (the static import part).

## Decisions for Z0

- **D-a1, review.** Whether to have this brief reviewed now, by whom, and how many rounds.
  - Codex reviewed both 009 rounds, which is not coding. So Codex remains eligible to code or to review 009a.
  - Under the roster, the first eligible non-coder reviews, and Gemini comes before Claude.
- **D-a2, location.** Confirm `drafts/assurance/ledger/`, or another directory beneath `drafts/assurance/`.
- **D-a3, roles for coding.** These follow D-a1 and the roster, unless Z0 assigns them.

## Done when

For 009a, `done` means **statically reviewed, with execution deferred**. It doesn't mean the tests pass. All of these hold:
1. The tests were committed before the code they cover.
2. The **candidate diff** touches only the D-a2 directory and this brief's front matter. The diff runs from this brief's approved commit to the coder's last commit. The review file added afterwards isn't part of it.
3. An eligible non-coder gives GO in a static code review that reads only the brief and that diff, and states that nothing was executed.
4. No agent pushed, opened a PR or published a status. Handoff is by git bundle, or as Z0 directs.
5. The tests stay unexecuted until Z0 runs them personally, or until 0A.R permits agent execution.
