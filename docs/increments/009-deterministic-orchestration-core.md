---
status: proposed
coder:
reviewer:
round: 1
---
# 009 · Deterministic orchestration core (uncredited)

**Authority:** Z0's decision of 2026-12-28. This is a new, **uncredited** increment.
- It doesn't execute candidate code, run hidden tests, publish assurance status or claim containment clearance.
- It satisfies no Phase 0A or 0B step, and no invariant becomes "verified" through it.
- The Hyper-V bring-up stays closed, and its criterion 4 isn't reopened here.

**Brief review:** one read-only Codex review. A repair round only with Z0's explicit approval.

## Goal

Write the deterministic core that today lives in `OPERATING.md` and `theseus/coordinator.py` as **pure, tested logic with no side effects**:
- the task state machine;
- who may code and who may review;
- repair and failover budgets;
- pausing;
- an immutable, hash-chained event record.

It's the logic that roadmap steps 0B.1–0B.4 will later schedule. This increment has no scheduler, no persistence and no real provider.

## In scope (only this)

1. **Pure state machine.** `state = fold(events)`. It has no I/O, no subprocess, no environment reads, no wall clock (time is an argument) and no randomness. The states are those of `OPERATING.md`: `todo`, `coding`, `review`, `changes`, `done`, `blocked`, plus `waiting` (paused). There's one function, `decide(state, now) -> Decision`. A decision is `Launch(role, provider)`, `Wait(reason)`, `Done` or `Blocked(reason)`. It's an *intent*; this increment never performs it.
2. **Provider-neutral adapter port.** A `ProviderAdapter` protocol (`run(prompt, worktree, deadline) -> Outcome`, with `Outcome.exit_class` in `ok`, `semantic_failure`, `quota`, `auth`, `timeout`, `crash`), and **one scripted fake adapter** for tests. It also includes a pure `classify(returncode, output_tail) -> exit_class` that ports the rules in `coordinator.invoke`. No real CLI adapter, and no `subprocess`.
3. **Routing eligibility.**
   - **Coder:** the first provider, in roster order, that isn't out (cooldown not passed) and isn't quarantined for the increment.
   - **Reviewer:** the first such provider that coded no round of the increment.
   - **No eligible reviewer** gives `Wait`, never a self-review.
4. **Counters** in one place, never reset by a provider switch:
   - **repair:** a CHANGES verdict or a `semantic_failure` uses one round. After the 2nd CHANGES the task is `blocked`.
   - **failover:** `quota` or `auth` marks the provider out until `now + cooldown`, charges failover and **not** repair, and moves to the next eligible provider. When the bound is reached, the task goes to `waiting`.
   - **attempt:** `timeout` or `crash` is retried up to its bound, then the task is `blocked`.

   All bounds come from configuration. Every loop draws on a counter.
5. **Pause behaviour.**
   - No eligible provider, or a Z0 `PauseRequested` event: the decision is `Wait`. Nothing is launched.
   - A `ProviderReturned` or `Resumed` event, once a provider is eligible again, lets the task continue from where it stopped. The counters are unchanged.
6. **Immutable event records.** Frozen dataclasses and an append-only log.
   - Each record holds its sequence number, the canonical JSON of the event, and the SHA-256 of the previous record plus this one.
   - `verify(log)` detects any edit, deletion, reordering or insertion.
   - Replaying the same log gives the same state and the same decision.
7. **Fake-provider tests** for every rule above, written first. See the acceptance tests.

## Out of scope

- Real provider CLIs, `subprocess`, network, files, SQLite and persistence (0B.1).
- Scheduling, timers, locks, notifications and publication (0B.5).
- Running gates or `make check` inside the core.
- Hidden tests, receipts and assurance checks.
- Any VM or VSOCK work.
- Hypothesis or any new dependency. Use the standard library and pytest only.
- Changes to `theseus/coordinator.py`, `OPERATING.md`, `tools/`, the contract or the invariants.

## Location

All code goes under `drafts/assurance/orchestration/`, with its tests in `drafts/assurance/orchestration/tests/`.
- **Why:** contract §8 lets agents draft runner (Z1) code only in `drafts/assurance/`. `execution-invariants.md` §3.3 refuses code under `src/theseus/domain` or `src/theseus/application` until the Phase 0 exit tags exist.
- **Imports:** the code imports only the standard library, never `theseus/`.
- **Size:** keep it small, about 500 lines of code excluding tests.

## Acceptance tests (fake adapter; written first; each has a denial and a positive control)

| Test | Shows | Invariant reference (simulated, uncredited) |
|---|---|---|
| T1 | The same events give the same state and decision, across 2 replays and a shuffled-then-rejected log | INV-24 (determinism part only) |
| T2 | A self-review, and a review by an earlier round's coder, are never decided. A different provider is | INV-03 (single increment, no git) |
| T3 | `quota` and `auth` leave repair unchanged, charge failover, and switch provider. When the bound is reached, the task waits | INV-23 |
| T4 | With budget already used, a provider switch doesn't reset any counter | INV-06 |
| T5 | Each loop stops at exactly its bound, with a typed `exhausted`/`blocked` reason | INV-07 |
| T6 | `timeout`, `crash` or `quota` from a reviewer never produces a verdict. Only an `ok` outcome from the assigned reviewer does | INV-05 |
| T7 | Everyone out, or only the independent reviewer out, gives `Wait`, with no `Launch`. A returning provider resumes the task with the counters unchanged | INV-25 |
| T8 | `verify` rejects each of: an edited field, a deleted record, a swap, an insert. It accepts the untouched log | contract §5 (hash chain) |
| T9 | The core imports only the standard library: a test inspects the modules imported, with no model or provider package | INV-10, INV-26 (static part) |
| T10 | `classify` gives the same class as `coordinator.invoke` on a table of exits and outputs | — |

**Not claimed:** none of this verifies an invariant. Invariant tests count only when Z1 records them under the approved assurance revision.

## Decisions Z0 must make before coding starts (status stays `proposed` until then)

- **D-1, who runs the tests.** The standing rule, until 0A.R, is that no agent runs repository code. These tests are pure and offline, but they're still code in the repository. Options:
  - **(a) Recommended:** the coder may run only `python -I -m pytest -p no:cacheprovider drafts/assurance/orchestration/tests`, with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, in its own no-network sandbox. The output is a signal, not evidence. The reviewer stays read-only.
  - **(b)** Z0 runs the tests personally.
  - **(c)** Nobody runs them before 0A.R, so review is static only.
- **D-2, roles.** Under the standing rotation, Codex codes 009 and Claude reviews the code read-only. Confirm or change. The brief's reviewer, Codex, may still code, because reviewing a brief isn't reviewing code.
- **D-3, location.** `drafts/assurance/orchestration/` as above, or Z0 prefers another non-protected path.

## Done when

- Every test passes under the arrangement chosen in D-1.
- The code review gives GO.
- The diff touches only `drafts/assurance/orchestration/**` and this brief.
- The PR is a draft and isn't merged by any agent.
