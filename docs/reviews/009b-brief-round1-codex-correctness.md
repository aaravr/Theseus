# 009b brief review — Correctness and readiness, round 1

**Static review only.** I read the four supplied files. I executed no repository code, tests or builds, accessed no network and edited nothing. Executable verification remains pending.

## BLOCKING

**B1 — Attempt exhaustion is not fail-closed across ledger-valid histories.**

`brief.md:98–112` counts attempts only in the last step. `brief.md:124–135` nevertheless promises that a history reaching a block cannot subsequently report `Done`.

With A = 2, consider this structurally valid history:

1. Coder step 1 records two timeouts. The decision is `Blocked(attempt_exhausted)`.
2. Reviewer step 2 is assigned and records `ok` with `GO`.
3. The last step now has zero attempts. Neither blocking row applies, so row 5 returns `Done`.

The ledger explicitly permits advancing past an incomplete step (`ledger-brief.md:136–149`, `ledger.py:207–219`). The brief accepts ledger-produced facts without assuming that earlier launches obeyed the policy (`brief.md:59`).

**Required change:** Preserve the current-step attempt count for reporting, and derive whether any step reached A for the fail-closed guard. Specify the precedence of that guard and extend P3 with the history above, including a below-bound history that legitimately reaches `Done`. If historical exhaustion is intentionally recoverable, obtain an explicit decision changing the fail-closed requirement instead.

**B2 — A `Launch` can require an assignment outside the ledger's encoding domain.**

The ledger limits assignment and step numbers to 2,147,483,647, while deliberately allowing `next_assignment` to advance beyond that bound (`ledger-brief.md:65–78`, `ledger.py:144–145,170–175,224–227`).

A ledger-valid history containing the maximum number of completed coder assignments on successive steps, each with `ok`, has no charged counters. Row 9 returns `Launch(reviewer, 2147483648)`. Both the required assignment number and proposed step are invalid. Exhausting assignment numbers also prevents a same-step retry.

The permitted facts fields omit `next_assignment`, and the decision table has no capacity guard (`brief.md:52–59,121–137`).

**Required change:** Permit reading `next_assignment` and specify a typed capacity-exhaustion decision before any otherwise applicable launch. Preserve precedence for terminal and pending decisions. Document why the assignment bound also protects step advancement, and specify boundary acceptance cases using a small independently testable capacity predicate or equivalent static fixture strategy.

**B3 — Pause precedence contradicts its stated universal scope.**

For `EMPTY` with `(PauseRequested(),)`, row 1 returns `Wait(not_started)`. Row 2 says pause applies in every state, and the rationale says it hides every other outcome (`brief.md:121–122,136`). P5's “the start” leaves this distinction unresolved (`brief.md:177`). The ledger defines `EMPTY` unambiguously (`ledger.py:81–96`).

**Required change:** Place valid pause ahead of `not_started` if universal precedence is intended, or explicitly limit pause precedence to started histories. Give P5 distinct literal expectations for paused `EMPTY`, paused started-with-no-steps, and both corresponding resumed states. Keep invalid-control rejection ahead of decision rows.

**B4 — The test import allowlist excludes the module under test.**

`brief.md:40–45` permits tests to import the production allowlist plus `pytest`, `ast` and `pathlib`. That list excludes `drafts.assurance.policy.policy`. Consequently, ordinary tests directly importing `evaluate`, `decide`, configuration and decision types violate the brief. The approved ledger brief explicitly allows its own modules in tests (`ledger-brief.md:272–276`).

**Required change:** Add the policy's own public module to the test-only allowlist. Keep the production allowlist and routing prohibition unchanged.

## SHOULD-FIX

**S1 — The control rejection contract needs exact types and ordering cases.**

`brief.md:61–89,144–146` defines four rejection reasons but specifies only three enum vocabularies, omitting control rejection reasons. The index origin is inferable from P5, and the first-invalid requirement has no test containing competing invalid controls. The initial unpaused state is also implicit (`brief.md:99`). The baseline requires typed records and enums for closed vocabularies (`craftsmanship-baseline.md:38–44`).

**Change:** Specify a shared control-rejection enum, frozen `InvalidControls` and `Rejected` records with zero-based integer indices, initial `paused=False`, and exact integer validation for grants. Add a stream with a valid prefix and two distinct errors, asserting the first reason and index from both functions. Include a non-integer grant, a valid grant equal to F, and a non-default F to distinguish validation against F from a hard-coded bound or expanded limit.

**S2 — P4–P6 do not distinguish several precedence inversions.**

The table places blocks before pending, pending before failover exhaustion, and `Done` before failover exhaustion (`brief.md:123–127`). P4–P6 primarily exercise these states separately (`brief.md:176–178`). P6's denial follows immediately from its positive assertion.

**Change:** Add ledger-valid overlapping cases with literal results. An open assignment after failover exhaustion must return `Wait(outcome_pending)`. An open assignment after repair exhaustion must return `Blocked(repair_exhausted)`. A final reviewer `GO` after failover exhaustion must return `Done`. Include a pause/resume pair over an overlapping state and a closed counterpart to P6 that produces an actual `Launch`.

**S3 — P7 needs an explicit reviewer verdict matrix and meaningful lifetime checks.**

Reviewer `ok` requires a verdict, and only that combination permits one (`ledger.py:236–250`). Consequently, the role × exit-class matrix in P7 is underspecified for reviewer `ok`. `GO` leaves all counters unchanged, whereas `CHANGES` creates a verdict that increments repair (`brief.md:95–108,179`). P3's reset case can also pass trivially if the preceding step had zero attempts.

**Change:** Split reviewer `ok` into `GO` and `CHANGES` cases. Assert complete literal counter deltas from comparable before-and-after facts, with no step transition during the measured outcome. Require a nonzero attempt count before the P3 reset, and demonstrate that repair and failover counts survive a step change, provider change and pause/resume.

**S4 — P9 and P10 need stronger controls.**

P9 lacks a known permitted fixture and a dynamic-import denial. The ledger's equivalent probe includes both (`ledger-brief.md:504–514`). P10 explicitly has no denial, and repeated equality alone admits constant implementations (`brief.md:181–182`).

**Change:** Require P9's same probe to accept a permitted import fixture and reject a direct `__import__("os")` call. For P10, use independently constructed expected input snapshots and literal decisions. Include a contrasting input that must change the decision and a provider-renamed history that must preserve it. Exercise both `evaluate` and `decide`.

**S5 — The prescribed decision structure conflicts with the complexity maximum.**

The twelve ordered rows plus invalid-control handling cannot all be implemented as individual guards in one `decide` function within the stated cyclomatic maximum of eight (`brief.md:117–132,150–159`, `craftsmanship-baseline.md:71–77`).

**Change:** Explicitly allow cohesive helpers for decision precedence and launch selection while preserving observable first-match ordering. Retain the baseline's independent exception process where necessary.

**S6 — Define the candidate diff and make readiness evidence available.**

`brief.md:196–205` limits code-review inputs and requires tests committed before production code, but does not define the diff endpoints or require commit-order evidence. An aggregate diff alone cannot establish commit order. The ledger's Done-when clause defines its candidate interval (`ledger-brief.md:658–660`).

**Change:** Define the candidate interval from approved brief commit through final implementation commit. Include ordered commit identifiers and per-commit file changes in the permitted review material. Specify how the approval record establishes both brief-review GOs and how both code-review GOs are recorded.

## NIT

**N1 — Clarify where the ledger strings live.**

`brief.md:50` describes `role`, `exit_class` and `verdict` as fields of `Facts`. They belong to nested records (`ledger.py:49–93`).

**Change:** Name `StepFact.role`, `OutcomeFact.exit_class`, `OutcomeFact.verdict` and `VerdictFact.verdict` explicitly. Specify that a launch's role is converted to its exact ledger string value when constructing `Assigned`, since the ledger requires `type(role) is str` (`ledger.py:172–175`).

**N2 — Qualify failover release wording.**

`brief.md:127` says only a grant releases exhaustion. In an accepted history with usage already above the limit, a small valid grant can leave exhaustion in force.

**Change:** State that cumulative grants release the hold when the resulting limit strictly exceeds usage, assuming no higher-priority decision applies. Include a cumulative-grant example in P4.

## Checks that otherwise hold

- The six exit-class spellings, role mapping through assignment membership, verdict strings and counter partition agree with the ledger (`brief.md:93–108`, `ledger.py:12,57–78,172–181,236–253`).
- Subject to the numeric boundary in B2, rows 8–12 select structurally legal step and role combinations under ledger rules 7–9. Completed reviewer steps necessarily carry `GO` or `CHANGES`, and an incomplete step without an open assignment necessarily has an outcome (`brief.md:128–132`, `ledger.py:202–219,236–253`).
- P1, P2 and P8 have derivable positive and denial expectations. The repair-exhaustion guard is cumulative and correctly precedes `Done`. The configuration bounds and explicit Boolean exclusion are coherent (`brief.md:68–74,95,123–125,173–174,180`).
- The domain boundary, exclusion of time and provider selection, and independence from 009c agree with the baseline (`brief.md:35–46,184–189`, `craftsmanship-baseline.md:22,138–143`).
- The standard review pairing, two-round budget with one repair per review phase, escalation and separation of static acceptance from executable verification are coherent (`brief.md:191–207`, `craftsmanship-baseline.md:95–114`). No executable verification or assurance credit is claimed.

VERDICT: CHANGES