# 009 brief review · Round 1 · Codex

## Summary

The proposed increment has one coherent purpose and a reasonable size target. The pure orchestration core, fake adapter and in-memory event records fit Z0's authorisation. The proposed location is correct. The exclusions and explicit denial of assurance credit are appropriate.

The brief needs changes before coding. The main issues are the execution restriction, ambiguous state transitions and budget exhaustion, an impossible log-verification guarantee, and incomplete acceptance controls.

Static review only. No repository code, tests or builds were executed. No files or statuses were changed.

## BLOCKING

### B1. D-1 recommends execution outside the standing boundary

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:86-89,95`, `docs/roadmap.md:12`, `docs/architecture-contract.md:32-38`, `OPERATING.md:23,27`.

D-1(a) would execute repository-controlled Python, including potentially repository-controlled pytest configuration and collection hooks. Isolation flags and disabled plugin autoload do not establish the 0A.R boundary. The current authorisation does not grant that exception. D-1(c) also makes the requirement that every test passes impossible to satisfy before 0A.R.

**Change:** Remove (a) as a recommended option under the existing authorisation. Require a separate explicit Z0 exception for any agent execution. Distinguish personal Z0 execution from agent execution and from assurance evidence. Define completion under (c) as static review with execution explicitly deferred, or defer completion itself. Explicitly suspend the ordinary coder and reviewer `make check` steps for this increment.

### B2. Repair and attempt exhaustion are underspecified and potentially unbounded

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:35-40,73-76`, `OPERATING.md:30`, `docs/execution-invariants.md:22,43,68-69`.

The brief charges `semantic_failure` to repair but specifies blocking only after two CHANGES verdicts. Repeated semantic failures or mixed failures and verdicts have no unambiguous stopping rule. Configuration could also override the standing two-CHANGES limit. “Retried up to its bound” permits either N attempts or N+1 attempts.

**Change:** Define the counter transitions for every outcome by role, including mixed sequences. Preserve the mandatory second-CHANGES stop. Specify whether semantic failures share that allowance, how exhaustion is enforced, and that one outcome cannot be charged twice. Define attempt bounds as total attempts including the initial attempt, their lifetime and the exact terminal reasons. Keep provider failures distinct from review verdicts.

### B3. Pause and resume can bypass exhaustion or a human pause

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:34-43,73-77`, `OPERATING.md:13`, `theseus/coordinator.py:121-139`, `docs/execution-invariants.md:43,45,69`.

The standing coordinator blocks when no reviewer is eligible. INV-25 requires waiting. The brief chooses waiting without documenting this deliberate departure. More seriously, the same resume rule covers provider unavailability, exhausted failover and an explicit Z0 pause. A returning provider could release a human pause or restart an exhausted loop with an unchanged counter.

**Change:** Specify distinct waiting reasons, their precedence and their permitted release events. Adopt INV-25 explicitly for temporary reviewer unavailability in this draft. Require explicit Z0 resume for a human pause. Define how exhausted failover remains bounded across returns and resumes. Test that ineligible release events cannot launch work.

### B4. The state machine lacks a sufficient transition and verdict contract

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:29-33,42-47,72-76`, `theseus/coordinator.py:98-118,143-155`, `docs/architecture-contract.md:100-103`, `docs/roadmap.md:34`.

`fold(events)` and `decide(state, now)` do not establish which events record assignments, coder history, successful coding, review verdicts or terminal transitions. An `ok` exit alone cannot distinguish GO, CHANGES and missing verdict. Two implementations could disagree about whether a failed coding launch excludes that provider from later review.

**Change:** Add a small transition table covering the initial state, assignment, outcomes, verdicts, repair, waiting and terminal states. Record coder identity at launch, retaining earlier coders across switches. Require an explicit simulated verdict associated with the current successful reviewer assignment. Reject missing, stale, duplicate and mismatched outcomes without advancing the task. Define configuration and time inputs needed for deterministic replay.

### B5. `verify(log)` promises more than an unanchored hash chain can establish

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:44-47,78`, `docs/architecture-contract.md:98-103`.

Deleting the final record leaves a valid shorter chain. A rewritten chain can also be internally consistent. A verifier receiving only the log cannot detect every deletion, insertion or edit. The hash input is also ambiguous if “this one” includes its own digest.

**Change:** Define the genesis value, sequence convention, canonical encoding and digest input excluding the current digest. Either narrow verification to internal consistency or supply an independently retained expected head and length as pure test inputs. Include tail truncation and a valid shorter chain in T8. Keep this a simulated integrity check without authenticity or evidence claims.

### B6. D-3 permits a location forbidden by the contract

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:60-65,91,97`, `docs/architecture-contract.md:149-157`, `docs/execution-invariants.md:78`.

`drafts/assurance/orchestration/` satisfies both restrictions. An arbitrary non-protected path does not satisfy §8's specific location requirement for agent-authored runner drafts. The alternative also conflicts with the completion diff restriction.

**Change:** Limit D-3 to confirming the proposed directory or another directory beneath `drafts/assurance/`. Keep the diff restriction aligned with the decision.

## SHOULD-FIX

### S1. Make roster and eligibility examples explicit

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:31-34,72,90`, `OPERATING.md:10-14`, `theseus/coordinator.py:10-15,109-118,155-161`, `docs/roadmap.md:21-23`.

D-2's Codex/Claude pairing does not follow automatically from the standing roster. Gemini precedes Claude when eligible. T2 could pass with an implementation that chooses any independent provider.

**Change:** State the exact ordered roster as input, optional-provider availability, quarantine exclusions and cooldown expiry at `out_until <= now`. Test first-eligible selection, multiple earlier coders, quarantine, expiry equality and Qwen as final fallback. Frame Claude's assignment as conditional on eligibility and availability or an explicit Z0 choice. Brief review alone does not constitute coding.

### S2. Complete the acceptance controls

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:67-82`, `docs/execution-invariants.md:22,43-47,68-71`.

Several tests lack an explicit denial or positive control.

| Test | Required clarification |
|---|---|
| T1 | Fix configuration and `now` across replays. Use a predetermined non-identity permutation. |
| T3–T5 | Exercise the last permitted action and the first forbidden action, mixed failures, pre-consumed counters and repeated switches. Assert exact counts and reasons. |
| T6 | Include `auth`, semantic failure, wrong reviewer, missing verdict and explicit valid GO and CHANGES controls. |
| T7 | Cover Z0 pause, inappropriate resume events and exhausted failover separately from provider availability. |
| T9 | Apply the same static import probe to a permitted fixture and a deliberately forbidden import fixture. Define the production-module boundary separately from pytest tests. |
| T10 | Specify fixed expected classifications for representative positive and negative fixtures. |

Add an ordinary successful fake-provider cycle and a CHANGES-to-repair cycle. Require actual expected states and decisions so an implementation that always waits cannot pass.

### S3. Separate exit classification from adapter-only outcomes

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:30,80`, `theseus/coordinator.py:30-54`, `docs/roadmap.md:32`.

`invoke` obtains timeout and launch failure from exceptions. Its completed-process classifier returns only `ok`, `quota`, `auth` or `crash`. It has no `semantic_failure` classification.

**Change:** Specify that T10 uses literal expected fixtures derived statically from `invoke`, without importing or invoking it. Cover zero-exit precedence, the last 4096 bytes, case folding, rate-limit variants, overlapping quota/auth matches and unmatched nonzero exits. Supply timeout and semantic failure separately through scripted adapter outcomes.

### S4. Keep publication responsibility outside the increment

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:52-58,93-98`, `docs/architecture-contract.md:40,157`.

Requiring a draft PR without identifying its owner could be interpreted as directing an agent to open one.

**Change:** Assign any PR creation to Z0 or the authorised external publisher. State explicitly that agents neither open PRs nor publish checks, statuses or assurance results. Keep the increment's output limited to the draft and review handoff.

## NIT

### N1. Narrow the INV-24 reference

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:71,82`, `docs/execution-invariants.md:44`, `docs/architecture-contract.md:114-118`.

Deterministic replay is useful groundwork, but INV-24 concerns transactional recovery, reconciliation and non-overlap. The proposed pure core exercises none of those mechanisms.

**Change:** Label T1 a local replay property or groundwork for future recovery tests. Retain the explicit uncredited disclaimer.

### N2. Clarify the size target

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:18-25,65`.

Approximately 500 production lines is plausible for one pure core with a scripted fake. The estimate depends on keeping persistence, dispatch, gate execution and operational recovery outside the draft.

**Change:** Retain the estimate as guidance and explicitly keep the fake test-only. No additional infrastructure is needed.

VERDICT: CHANGES