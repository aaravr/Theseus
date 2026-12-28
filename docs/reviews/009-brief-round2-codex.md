# 009 brief review · Round 2 · Codex

## Summary

The revision resolves the execution restriction, static completion rule, log-verification overclaim and draft-location restriction. It substantially improves routing, counter accounting and acceptance coverage.

Approval is still blocked. The retry identity contradicts the duplicate-event rule, terminal outcomes can bypass the stated manual-pause behaviour, and several acceptance cases contradict the transition rules. The publication section also introduces an exception to the contract's prohibition on agent pushes.

Static review only of `0a15fd0..HEAD` against the round 1 findings and specified context. No repository code, tests or builds were executed. No files or statuses were changed.

### Round 1 disposition

Line references below are to `docs/increments/009-deterministic-orchestration-core.md` unless otherwise stated.

| Finding | Disposition | Evidence |
|---|---|---|
| B1 | Resolved | 27–32, 200, 245, 251–257. Agent execution is forbidden, both `make check` steps are suspended and completion is static. |
| B2 | Partly resolved | 83–100, 115–117. Charges and bounds are explicit, but retry identity and reset rules conflict. |
| B3 | Partly resolved | 90–99, 140–163. Holds and release events are distinct, but terminal outcomes contradict the manual-pause rule. |
| B4 | Partly resolved | 52–125. The table and outcome checks exist, but assignment identity, retained state and rejection precedence remain underspecified. |
| B5 | Resolved | 165–180, 234. Internal consistency and independently anchored verification have appropriately different claims. |
| B6 | Resolved | 212–217, 247, 254. D-3 is restricted to `drafts/assurance/`. |
| S1 | Partly resolved | 37–45, 127–140, 228–229, 246. Routing and roster order are explicit. Quarantine acceptance coverage is missing. |
| S2 | Partly resolved | 219–239. Positive cycles and denial cases were added, but several expected results conflict with the rules. |
| S3 | Resolved | 182–194, 236, `theseus/coordinator.py:30–54`. Completed-process classification and scripted outcomes are separated. |
| S4 | Partly resolved | 206–210, 256. PR and status publication are explicitly forbidden, but conditional agent pushes are introduced. |
| N1 | Resolved | 227, 241. Replay is described as local groundwork without recovery credit. |
| N2 | Resolved | 184–187, 214–217. The fake is test-only and the size estimate is guidance. |

### Z0 repair constraints

| Constraint | Assessment |
|---|---|
| Fix B1–B6 and should-fix items within scope | Partly met, as detailed above. |
| No agent execution | Met, lines 27–32, 200, 221, 245. |
| Define completion without agent-run tests | Met, lines 249–257. |
| Exact repair, retry, semantic-failure, cooldown, quarantine and pause rules | Partly met, lines 76–99, 127–163. |
| Manual pause released only by explicit Z0 resume | Partly met. The hold removal is restricted correctly, but terminal precedence permits a different observable result. |
| Transition table and rejection of missing, stale or mismatched outcomes | Partly met, lines 76–125. |
| Narrow verification claims with independent head and length | Met, lines 165–180, 234. |
| Restrict D-3 to `drafts/assurance/` | Met, lines 214–215, 247. |
| Explicitly prohibit agent PRs and status publication | Met literally, lines 208–210, 256. The separate push exception remains defective. |

## BLOCKING

### B1. Retry identity conflicts with duplicate rejection and attempt accounting

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:57–58,67,76,81–89,96–98,115–117,231`.

Every outcome closes `open_step`. A timeout followed by a retry must therefore produce another assignment. Reusing the step number is `duplicate`, while allocating a new step conflicts with the attempt counter belonging to one step and T5's requirement that the second failure occur in the same step.

Two implementations could reasonably disagree about whether the retry inherits the first failure. Resetting on each fresh assignment would permit unlimited timeout retries. Reusing the identifier would also prevent reliable rejection of delayed outcomes from an earlier launch of the same provider.

There is a second conflict. Line 84 resets `attempt_used` on a nonterminal coder semantic failure, while line 98 permits reset only on coding `ok` or a verdict.

**Change:** Distinguish the logical coding or review step from its unique assignment identifier. Bind outcomes to the assignment identifier and preserve the logical step's attempt count across retries and failovers. Specify every reset, including a coder semantic failure that advances the round. Require a delayed outcome from the previous assignment of the same provider to be rejected.

### B2. An in-flight terminal outcome bypasses the promised manual wait

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:84–92,124,145–148,156–163,233`.

Consider an assigned reviewer, `PauseRequested`, then a matching `Outcome(ok, GO)`. The table accepts the outcome and sets `done`. Terminal precedence returns `Done`. An explicit resume is subsequently rejected because the task is terminal.

Line 162 instead says the task waits after accepting an in-flight outcome. The same contradiction occurs on an attempt or repair exhaustion that produces `blocked`.

The two-hold design otherwise correctly prevents provider returns and unrelated resumes from releasing exhausted failover or a manual pause.

**Change:** Specify how a terminal result received during a manual pause is retained and when it becomes observable. Preserve `Wait(z0_pause)` until explicit Z0 resume, allow that resume to be applied, and then expose the recorded terminal result without launching work or charging the outcome again. Include GO and exhaustion cases in T7.

### B3. The acceptance table requires incompatible decisions

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:39–45,87–99,136–150,223,228–233,237–238`.

Three cases directly conflict with the normative rules.

- **T2** forbids any decision naming a provider in `coders`. A coder retry or repair assignment can legitimately name that provider. The exclusion applies to reviewer selection.
- **T5** says no third coding launch ever occurs. A timeout, successful coding retry, CHANGES and repair assignment legitimately produce a third coding launch. The repair limit bounds rounds, while attempts and failovers can produce additional launches.
- **T7** uses the standing four-provider roster and F = 3 by default. Making all four providers out by quota or auth reaches `failover_exhausted` before the fourth failure. Making all three independent reviewers out also reaches that hold. The specified decision is then `Wait(failover_exhausted)`, and a provider return alone cannot produce the expected launch.

**Change:** Restrict T2's denial to reviewer decisions. Express T5's denial as no further coding round after repair exhaustion. Give T7 an explicit smaller roster or larger failover bound, or a precise history of authorised grants, so the availability wait is reachable independently of exhaustion. Require exact event histories including accepted assignments for T11 and T12.

### B4. Publication introduces an unauthorised agent-push exception

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:206–210`, `docs/architecture-contract.md:40`, `OPERATING.md:5–6,35`.

The new wording “never push without Z0's authorisation” permits an agent push with authorisation. The contract requires bundle-only agent handoff and prohibits agent pushes. The repair authorisation does not amend that boundary.

**Change:** Make the agent-push prohibition unconditional and identify the bundle handoff. Keep PR creation and publication with the authorised external actor. Distinguish any local working branch from authority to publish it.

## SHOULD-FIX

### S1. Specify sufficient replay state and deterministic rejection reasons

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:46–53,64–76,104–125,227,239`.

The listed state does not explicitly retain the assigned provider, last accepted timestamp or previously used assignment identifiers. Those are needed by the specified `apply` and `decide` checks. Rejection categories also overlap. An old outcome after completion can be `missing`, `stale` or `mismatched`. An out-of-range failover grant has no specified typed reason.

T1 requires a swapped log to fail `fold` specifically as `stale`, without fixing an event history that establishes that result.

**Change:** Define the retained assignment and replay metadata, rejection precedence, invalid-grant handling and a concrete T1 log. Separate record-integrity failure from semantic event rejection.

### S2. Exercise quarantine and simultaneous holds explicitly

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:92–94,129–140,145–163,228–233`.

The quarantine rule is clear for future selection, but no acceptance case requires skipping a quarantined first-choice coder and reviewer, or proves that a return cannot restore either eligibility. The table also accepts quarantine during an open assignment without explicitly addressing that assignment's result.

The tests cover each hold separately without requiring both to coexist.

**Change:** Add quarantine selection and return controls, specify the treatment of an already assigned provider, and test both release orders with both holds present. Require no launch until every applicable hold is cleared.

### S3. Align counter terminology and completion scope

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:70,92,99,163,209,253–255`, `OPERATING.md:28–30`.

`failover_limit` is listed among the counters and is increased on an authorised grant, while line 163 says no release changes any counter. The completion diff also excludes the required review file if the diff is measured after review.

**Change:** Distinguish consumption counters from the extendable limit. Define the restricted diff as the candidate implementation diff before the separate review record is added.

## NIT

### N1. Scope exact-state assertions to state-machine tests

**Evidence:** `docs/increments/009-deterministic-orchestration-core.md:223,234–236`.

The blanket requirement that every test assert state, counters and decision does not naturally apply to standalone hash verification, import inspection or exit classification.

**Change:** Require exact state and decision assertions for transition tests and exact return values or diagnostic findings for standalone functions and probes.

---

The revision contains no new assurance-credit claim and no permitted agent test-execution path. The main remaining defects concern the determinism and testability of the proposed rules. No further repair round is authorised. The brief returns to Z0 unapproved.

VERDICT: CHANGES