---
status: blocked
coder:
reviewer:
round: 2
---
# 009 · Deterministic orchestration core (uncredited)

**Authority:** Z0's decision of 2026-12-28. This is a new, **uncredited** increment.
- It doesn't execute candidate code, run hidden tests, publish assurance status or claim containment clearance.
- It satisfies no Phase 0A or 0B step, and no invariant becomes "verified" through it.
- The Hyper-V bring-up stays closed, and its criterion 4 isn't reopened here.

**Status (2026-12-28): blocked, unapproved, returned to Z0.** Round 2 review gave CHANGES (`docs/reviews/009-brief-round2-codex.md`); no further repair round is authorised.

**Brief review:** one read-only Codex review (round 1: CHANGES, `docs/reviews/009-brief-round1-codex.md`). Z0 approved **exactly one** repair round on 2026-12-28; this is that revision. **No second repair round is authorised:** if the round 2 review gives CHANGES, the brief stays unapproved and goes back to Z0.

## Goal

Write the deterministic core that today lives in `OPERATING.md` and `theseus/coordinator.py` as **pure logic with no side effects**:
- the task state machine;
- who may code and who may review;
- the repair, failover and attempt budgets;
- pausing;
- an immutable, hash-chained event record.

It's the logic that roadmap steps 0B.1–0B.4 will later schedule. This increment has no scheduler, no persistence and no real provider.

## Execution rule for this increment (B1)

- **No agent executes repository code or candidate tests** in this increment: not the new tests, not `pytest`, not `make check`, not any interpreter on repository files. Isolation flags are not a 0A.R boundary.
- The ordinary steps that run `make check` are **suspended for 009 only**: OPERATING.md "Coding" step 3 (the coder) and "Reviewing" step 1 (the reviewer runs `make check`). The reviewer reads the brief and `git diff` only.
- Z0 may run the tests personally at any time. That is Z0's own action, not agent execution, and **not assurance evidence**. It isn't a completion condition.
- Any agent execution would need a **separate, explicit Z0 exception**. This brief doesn't ask for one.

## In scope (only this)

### 1. Inputs that fix replay (B4)

All behaviour is a function of three inputs, never of the environment:
- **`Config`** (frozen):
  - `roster`: an ordered tuple of distinct provider names, non-empty. The standing value is `("codex", "gemini", "claude", "qwen-local")`. A provider absent from the tuple is simply not available; `qwen-local` is last, so it's only ever the final fallback.
  - `cooldown`: a positive duration; standing value 1 hour (as in `coordinator.py`).
  - `failover_bound` (F): an integer ≥ 1, standing value 3.
  - `attempt_bound` (A): an integer ≥ 1, standing value 2.
  - The **repair limit is not configurable**: it is the constant 2 from OPERATING.md.
- **The event log** (§6).
- **`now`**, a timezone-aware UTC instant passed in. `decide` rejects a `now` earlier than the last event's `at`.

`fold(config, events) -> State` and `decide(state, config, now) -> Decision` are total over valid inputs. There is no I/O, `subprocess`, environment read, wall clock or randomness.

### 2. Events, state and the transition table (B4, B2)

**Events.** Each event has a typed payload and an `at` instant. Within a log, the `at` values never decrease.

| Event | Fields | Who appends it |
|---|---|---|
| `Started` | `increment`, `config_digest` (SHA-256 of the canonical `Config`) | caller, once, first |
| `Assigned` | `step`, `role` (`coder`\|`reviewer`), `provider` | caller, after accepting a `Launch` |
| `Outcome` | `step`, `provider`, `exit_class`, `verdict` (`GO`\|`CHANGES`, only for a reviewer `ok`) | caller, from the adapter |
| `PauseRequested` | `by: "z0"` | Z0 |
| `Resumed` | `by: "z0"`, `releases` (`z0_pause`\|`failover_exhausted`), `grant` (int, only for `failover_exhausted`) | Z0 |
| `ProviderReturned` | `provider` | caller |
| `Quarantined` | `provider`, `by: "z0"` | Z0 |

**State** holds:
- `status` ∈ `todo`, `coding`, `review`, `changes`, `done`, `blocked`;
- `round` (starting at 1);
- `open_step` (the step of an `Assigned` that has no `Outcome` yet, or none);
- `coders`: every provider ever named by an `Assigned` with `role: coder` in this increment, **whatever its outcome**, kept across rounds and switches;
- `out_until` per provider, and the `quarantined` set;
- the counters `repair_used`, `failover_used`, `failover_limit` (starts at F) and `attempt_used`;
- `holds` ⊆ {`z0_pause`, `failover_exhausted`};
- `blocked_reason` ∈ `repair_exhausted`, `attempt_exhausted`.

`waiting` is not a stored status. It is what `decide` reports (§5).

**Transitions.** The table covers every accepted event. Any event not covered is **rejected** (§3). "Pre-launch status" is `todo` or `changes` for a coding step, and `review` for a review step. A step's attempt counter belongs to that step.

| From | Event | Counter charged (exactly one, or none) | To |
|---|---|---|---|
| (empty log) | `Started` | none | `todo`, round 1 |
| `todo`, `changes` | `Assigned(coder, p)` | none | `coding`; `open_step` set; `p` added to `coders` |
| `review` | `Assigned(reviewer, p)` | none | `review`; `open_step` set |
| `coding` | `Outcome(ok)` | none | `review`; `attempt_used := 0` |
| `coding` | `Outcome(semantic_failure)` | **repair** +1 | `repair_used = 2` → `blocked(repair_exhausted)`; otherwise `changes`, round +1, `attempt_used := 0` |
| `review` | `Outcome(ok, GO)` | none | `done` |
| `review` | `Outcome(ok, CHANGES)` | **repair** +1 | `repair_used = 2` → `blocked(repair_exhausted)`; otherwise `changes`, round +1, `attempt_used := 0` |
| `coding`, `review` | `Outcome(quota)` or `Outcome(auth)` | **failover** +1 | pre-launch status; `out_until[p] := at + cooldown`; if `failover_used = failover_limit`, add hold `failover_exhausted` |
| `coding`, `review` | `Outcome(timeout)` or `Outcome(crash)` | **attempt** +1 | `attempt_used = A` → `blocked(attempt_exhausted)`; otherwise pre-launch status |
| `review` | `Outcome(semantic_failure)` (no usable verdict) | **attempt** +1 | as for `timeout`; never a verdict |
| any non-terminal | `PauseRequested` | none | add hold `z0_pause` |
| any non-terminal | `Resumed(z0_pause)` | none | remove hold `z0_pause` |
| any non-terminal | `Resumed(failover_exhausted, grant k)`, 1 ≤ k ≤ F | none | `failover_limit += k`; remove hold `failover_exhausted` |
| any non-terminal | `ProviderReturned(p)` | none | `out_until[p]` cleared |
| any non-terminal | `Quarantined(p)` | none | `p` added to `quarantined` |

Each `Outcome` closes `open_step`. The rules this table fixes:
- **Repair (2 rounds, fixed).** A CHANGES verdict and a **coder** `semantic_failure` share one allowance of 2. The 2nd charge of either kind, in any mix, blocks the task. So two CHANGES block it, as OPERATING.md requires. So do one CHANGES and one semantic failure, or two semantic failures.
- **Attempt (A total failed launches per step).** `timeout`, `crash` and a **reviewer** `semantic_failure` are counted. The first launch counts. With A = 2, the 2nd such failure in one step blocks the task, so a step is launched with these failures at most A times. The counter's lifetime is one step. It is reset only when the step completes: coding `ok`, or a verdict. It's never reset by a provider switch, a pause, a resume or a return.
- **Failover (F per increment, Z0 may extend).** `quota` and `auth` charge only failover, never repair or attempt (INV-23). The counter lives for the whole increment and is never reset. When `failover_used` reaches `failover_limit`, the task waits under `failover_exhausted`. Only Z0's `Resumed(failover_exhausted, grant k)` releases it, and that raises the limit by exactly k. So every further failover is bounded by an explicit, logged Z0 decision.
- **One outcome, one counter.** No outcome charges two counters. A provider failure is never a verdict (INV-05).

### 3. Rejection (B4)

`apply(state, config, event)` returns either the new state or a typed `Rejected(reason)` and **the unchanged state**. A rejected event is never appended. `fold` over a log that contains a rejected event fails with the same typed reason. The reasons:
- `missing`:
  - a reviewer `Outcome(ok)` without a verdict;
  - an `Outcome` with no `open_step`;
  - an `Assigned` while a step is open;
  - any event before `Started`.
- `stale`:
  - an `Outcome` whose `step` isn't the `open_step`;
  - an `at` earlier than the previous event;
  - a `Resumed` that releases a hold which isn't set;
  - a `ProviderReturned` for a provider that isn't out.
- `duplicate`:
  - a second `Started`;
  - a `step` number reused;
  - a `PauseRequested` while `z0_pause` is already held.
- `mismatched`:
  - an `Outcome.provider` that isn't the assigned provider;
  - a verdict on a coder outcome, or on a non-`ok` outcome;
  - an `Assigned` whose role doesn't match the status, or whose provider isn't the one `decide` would choose at that `at`;
  - a `config_digest` different from the `Config` supplied;
  - any event after `done` or `blocked`;
  - a pause, resume or quarantine whose `by` isn't `"z0"`.

### 4. Routing eligibility (S1)

At instant `now`, provider `p` is **eligible** when all of these hold:
- `p` is in `roster`;
- `p` isn't in `quarantined`;
- `p` has no `out_until`, or `out_until[p] <= now`. Expiry is inclusive: at equality, `p` is eligible.

A `Quarantined` provider stays excluded, from both roles, for the rest of the increment. `ProviderReturned` doesn't lift a quarantine.

- **Coder:** the first eligible provider in roster order.
- **Reviewer:** the first eligible provider in roster order that is **not in `coders`**. `coders` holds every provider ever assigned to code in any round.
- **No eligible provider:** `decide` returns `Wait(no_eligible_provider)`, never a self-review or a launch.

**A deliberate departure.** OPERATING.md blocks an increment that has no eligible reviewer. This draft **adopts INV-25 instead**: a temporary lack of an eligible provider is a wait, not a block. The departure is confined to this draft, and OPERATING.md is unchanged.

### 5. Decisions and pause behaviour (B3)

`decide(state, config, now)` returns `Launch(role, provider)`, `Wait(reason)`, `Done` or `Blocked(reason)`. Each is an intent that this increment never performs. It checks, in this order of precedence:
1. `done` gives `Done`, and `blocked` gives `Blocked(blocked_reason)`. A terminal state dominates everything below.
2. The hold `z0_pause` gives `Wait(z0_pause)`.
3. The hold `failover_exhausted` gives `Wait(failover_exhausted)`.
4. An `open_step` gives `Wait(outcome_pending)`.
5. No eligible provider for the needed role gives `Wait(no_eligible_provider)`.
6. Otherwise, `Launch(coder, …)` for `todo` or `changes`, and `Launch(reviewer, …)` for `review`.

**What releases each wait:**

| Wait reason | Released only by | Never released by |
|---|---|---|
| `z0_pause` | `Resumed(by z0, releases z0_pause)` | `ProviderReturned`, time passing, `Resumed(failover_exhausted)` |
| `failover_exhausted` | `Resumed(by z0, releases failover_exhausted, grant k)` | `ProviderReturned`, time passing, `Resumed(z0_pause)` |
| `outcome_pending` | the matching `Outcome` | anything else |
| `no_eligible_provider` | a provider becoming eligible: `out_until <= now`, or `ProviderReturned` | (a quarantine is never lifted) |

- A manual pause is released **only by Z0's explicit resume**.
- An `Outcome` for a step that was already in flight when the pause arrived is still accepted. The task then waits.
- No release changes any counter.

### 6. Immutable event records and `verify` (B5)

- Records are frozen dataclasses in an append-only tuple. "Append" returns a new log; nothing is mutated in place.
- **Record i** (i = 0, 1, 2 …) holds `seq = i`, `prev`, `payload` and `digest`.
  - **`prev`:** for i = 0, the genesis value of 64 ASCII zeros; otherwise the `digest` of record i−1.
  - **Canonical payload:** `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`. Instants are ISO-8601 UTC strings ending in `Z`.
  - **`digest`:** the lowercase hex SHA-256 of `b"theseus-009-event-v1\n" + ascii(seq) + b"\n" + ascii(prev) + b"\n" + canonical_payload`. The digest of a record never includes itself.
- **`verify_internal(log)`** checks:
  - `seq` is contiguous from 0;
  - every `prev` link holds;
  - every digest recomputes.

  It **cannot** detect a removed tail, a wholesale consistent rewrite, or an extension, and it doesn't claim to.
- **`verify_anchored(log, expected_head, expected_length)`** does everything `verify_internal` does, and also requires `len(log) == expected_length` and that the last digest equals `expected_head`. Both anchors are retained **independently of the log**, and in this increment they are plain test inputs. Given true anchors, it detects tail truncation, extension, and a consistent rewrite, barring a SHA-256 collision.
- **Not claimed:** the anchors' own integrity, authorship, authenticity, or any evidence value. This is a simulated integrity check only.
- Replaying the same `Config` and log gives the same state, and the same decision at the same `now`.

### 7. Provider-neutral adapter port and classification (S3)

- **The port:** a `ProviderAdapter` protocol, `run(prompt, worktree, deadline) -> Outcome`.
- **The fake:** **one scripted fake adapter**, living in `tests/` only. It returns pre-scripted outcomes of any `exit_class`.
  - `timeout`, launch-failure `crash` and `semantic_failure` come **only** from the fake's script.
  - They never come from `classify`.
- **`classify(returncode, output) -> ok | quota | auth | crash`:** a pure port of the completed-process rules in `coordinator.invoke`:
  - `returncode == 0` gives `ok`, whatever the output says;
  - otherwise only the last 4096 bytes are examined, after lowercasing;
  - `quota|rate[ _-]?limit|\b429\b|resource_exhausted` gives `quota`, and it is checked first;
  - then `unauthorized|authentication|invalid api key|\b401\b|login required` gives `auth`;
  - anything else gives `crash`.
- No real CLI adapter, and no `subprocess`.

## Out of scope

- Real provider CLIs, `subprocess`, network, files, SQLite and persistence (0B.1).
- Scheduling, timers, locks, notifications and publication (0B.5).
- Running gates or `make check`, inside the core or by any agent (see the execution rule).
- Hidden tests, receipts and assurance checks.
- Any VM or VSOCK work.
- Hypothesis or any new dependency: the standard library only for the core, and pytest for the tests.
- Changes to `theseus/coordinator.py`, `OPERATING.md`, `tools/`, the contract or the invariants.

## Publication (S4)

- **Agents never open, update or merge pull requests**, never push without Z0's authorisation, and **never publish checks, statuses or assurance results**.
- The increment's output is commits on `feature/009-deterministic-orchestration-core` plus the review file.
- Any PR is created by Z0 or the authorised external publisher.

## Location (B6)

- All code goes under `drafts/assurance/orchestration/`. The **production modules** are the `.py` files directly in that directory. The tests and the fake adapter are in `drafts/assurance/orchestration/tests/`.
- **Why:** contract §8 lets agents draft runner (Z1) code only in `drafts/assurance/`. `execution-invariants.md` §3.3 refuses code under `src/theseus/domain` or `src/theseus/application` until the Phase 0 exit tags exist.
- **Imports:** production modules import only from this allowlist: `__future__`, `collections.abc`, `dataclasses`, `datetime`, `enum`, `hashlib`, `json`, `re`, `typing`. They never import `theseus/`, `os`, `subprocess`, `socket` or any third-party package. Tests may add `pytest`.
- **Size:** about 500 lines of production code, excluding tests. This is guidance, not a gate (N2).

## Acceptance tests (fake adapter; written first; each has a denial and a positive control)

The tests are written and statically reviewed. **No agent runs them** (see the execution rule).

Every test asserts the **exact** state, counters and decision. So an implementation that always waits, or always blocks, fails the positive controls. Unless a test says otherwise, it uses the standing `Config` (A = 2, F = 3, cooldown 1 hour) and fixed literal instants.

| Test | Positive control | Denial | Reference (simulated, uncredited) |
|---|---|---|---|
| T1 replay | Two folds of the same log, with the same `Config` and `now`, give identical states and decisions | The predetermined swap of records 2 and 3 fails `verify_internal` and `fold` (`stale`) | Local replay property; groundwork for later INV-24 recovery tests, which this doesn't exercise (N1) |
| T2 independence | The reviewer is the first eligible non-coder. Coders `codex` → `gemini` (switch) give reviewer `claude`. With `claude` out, the reviewer is `qwen-local`. With Gemini eligible and Codex coding, the reviewer is `gemini` | No decision ever names a provider in `coders`, including one whose coding launch failed. `Assigned(reviewer, codex)` after Codex coded is `mismatched` | INV-03 (single increment, no git) |
| T3 failover | `quota` from Codex: failover 1, repair unchanged, Codex out until `at+1h`, next `Launch` is `gemini`. At `now == out_until` Codex is eligible again | The 3rd `quota`/`auth` (F = 3) gives `Wait(failover_exhausted)`. `ProviderReturned` doesn't release it, and `Resumed(z0_pause)` is `stale`. `Resumed(failover_exhausted, grant 1)` allows exactly one more failover, then waits again | INV-23 |
| T4 no reset | Start with repair 1 and attempt 1 used. Across Codex → Gemini → Claude switches, the counts are exactly the prior counts plus the new charges | A switch, a pause/resume or a `ProviderReturned` never lowers a counter | INV-06 |
| T5 bounds | With A = 2: the 1st `timeout` in a step re-launches. A 2nd `crash` in the same step gives `Blocked(attempt_exhausted)`. A new step starts at 0 | Mixed: CHANGES then coder `semantic_failure` gives `Blocked(repair_exhausted)`. Two semantic failures do the same. No 3rd coding launch ever occurs | INV-07 |
| T6 verdicts | Only `Outcome(ok, GO)` or `Outcome(ok, CHANGES)` from the assigned reviewer of the open step changes the verdict path | Reviewer `timeout`, `crash`, `quota`, `auth` and `semantic_failure` never produce a verdict. A wrong reviewer is `mismatched`. `ok` with no verdict is `missing`. A verdict on a coder step is `mismatched`. An old step number is `stale` | INV-05 |
| T7 pause | Everyone out gives `Wait(no_eligible_provider)`. Only the independent reviewer out (the coder still eligible) gives the same, with no `Launch`. `ProviderReturned` then gives `Launch(reviewer, …)` with counters unchanged | Under `z0_pause`, `ProviderReturned` and time passing launch nothing. Only `Resumed(z0_pause)` releases it. A `PauseRequested` from anyone but Z0 is `mismatched` | INV-25 |
| T8 records | The untouched log passes `verify_internal`, and `verify_anchored` with its true head and length | Each fails `verify_internal`: an edited field, a deleted middle record, a swap, an insert. A truncated tail and a fully recomputed rewrite **pass** `verify_internal` (documented limit) and **fail** `verify_anchored` | Contract §5 (hash chain), simulated |
| T9 imports | An AST probe over the production modules finds only allowlisted imports. The same probe accepts a fixture string `import json` | The same probe flags fixture strings `import anthropic`, `import subprocess` and `from theseus import coordinator`. Test files are outside the production boundary | INV-10, INV-26 (static part) |
| T10 classify | The literal table: `(0, b"quota")` → `ok`; `(1, b"RATE-LIMIT")`, `(1, b"rate_limit")`, `(1, b"ratelimit")`, `(1, b"HTTP 429")` and `(1, b"RESOURCE_EXHAUSTED")` → `quota`; `(1, b"Invalid API key")` and `(1, b"401")` → `auth`; `(1, b"quota then 401")` → `quota` | `(1, b"14290")` → `crash`; `(1, b"quota" + b"x"*4096)` → `crash` (outside the last 4096 bytes); `(1, b"boom")` → `crash`. `classify` never returns `timeout` or `semantic_failure`. The fixtures are literals read statically from `invoke`; the test never imports it | — |
| T11 success cycle | `Started` → `Launch(coder, codex)` → `Outcome(ok)` → `Launch(reviewer, gemini)` → `Outcome(ok, GO)` → `Done` | An `always Wait` or `always Blocked` stub fails this exact sequence | INV-26 (full fake cycle, static) |
| T12 repair cycle | CHANGES in round 1 → `changes`, round 2, repair 1 → `Launch(coder, …)` → `ok` → review → GO → `Done` | A 2nd CHANGES instead gives `Blocked(repair_exhausted)`, with no 3rd coding launch | OPERATING.md 2-CHANGES rule |
| T13 rejection | Each valid event is accepted | Each reason in §3 (`missing`, `stale`, `duplicate`, `mismatched`) has one fixture. Each returns `Rejected(reason)` with a state equal to the input, and is not appended | B4 contract |

**Not claimed:** none of this verifies an invariant, and none of it has been executed. Invariant tests count only when Z1 records them under the approved assurance revision.

## Decisions Z0 must make before coding starts (status stays `proposed` until then)

- **D-1, execution.** Under the current authorisation, the answer is fixed: **no agent runs the tests**, and review is static only (the execution rule above). The one choice left to Z0 is whether to run them personally afterwards. That's optional, it isn't evidence, and it isn't a completion condition.
- **D-2, roles.** Under the roster, the coder is Codex if it's eligible. The reviewer is then the first eligible non-coder: **Gemini, if it's available**, otherwise Claude. Claude reviews only if Gemini is unavailable or out, or if Z0 explicitly assigns Claude, as the standing 008/009 rotation suggests. Codex's review of this brief is not coding, so it doesn't bar Codex from coding.
- **D-3, location.** Confirm `drafts/assurance/orchestration/`, or choose another directory **beneath `drafts/assurance/`**. No other location is permitted (contract §8). The diff restriction below follows the choice.

## Done when

`done` for 009 means **statically reviewed, execution deferred**. It doesn't mean the tests pass.

1. The tests were committed before the code they cover.
2. The diff touches only the D-3 directory and this brief.
3. The static code review, by an eligible non-coder reading only the brief and `git diff`, gives GO. It also states that nothing was executed.
4. No agent opened a PR or published a status.
5. The tests stay unexecuted until Z0 runs them personally, or until 0A.R permits agent execution.

## Round 2 repair map

| Finding | Where it is addressed |
|---|---|
| B1 | Execution rule; D-1; Done when |
| B2 | §2, the transition table and its rules; T5 |
| B3 | §5; T3, T7 |
| B4 | §1–§3; T6, T13 |
| B5 | §6; T8 |
| B6 | Location; D-3 |
| S1 | §4; T2; D-2 |
| S2 | The acceptance table; T11, T12 |
| S3 | §7; T10 |
| S4 | Publication |
| N1 | T1 reference |
| N2 | Location (size); the fake lives in `tests/` |
