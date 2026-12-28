## BLOCKING

**B1 — The prescribed decision structure conflicts with the complexity limits.** `brief.md:117–132,150–159` requires `decide` to read as twelve ordered rows, one condition per guard. Eleven guards plus invalid-control handling give a minimum cyclomatic complexity of 13 and cognitive complexity of 12, before compound conditions. The maxima are 8 and 10 respectively (`craftsmanship-baseline.md:62–63,71–82`).

**Change:** Preserve the table as the behavioural specification. Permit cohesive helpers for terminal and waiting conditions and for selecting the next launch. Keep precedence explicit in `decide`. Avoid a table interpreter, registry or per-row functions.

**B2 — Control rejection lacks a fully specified typed contract.** `brief.md:78–89,139–146` defines four closed rejection reasons but specifies only three enums. Neither `InvalidControls` nor `Rejected` has typed fields, and `InvalidControls` is never explicitly declared frozen. The two records appear to carry identical information. This leaves an avoidable ambiguity against `craftsmanship-baseline.md:38–44,52–54`.

**Change:** Define a fourth enum, `RejectReason`, and use one frozen `Rejected(reason: RejectReason, index: int)` record in both return unions. Specify that the index is zero-based. Let `decide` return an evaluation rejection unchanged.

## SHOULD-FIX

**S1 — The control input annotation excludes a documented expected outcome.** `brief.md:61–66,89,177` requires rejection of arbitrary unknown objects while declaring the input as `tuple[Control, ...]`. A strictly typed caller cannot supply the documented unknown-control case. The ledger already demonstrates a suitable boundary with `apply(facts: Facts, event: object)` (`ledger.py:185`).

**Change:** Accept `tuple[object, ...]` at the validating boundary, narrow to the three control types during evaluation, and retain `Control` as the vocabulary of valid events. Keep expected control failures as typed results. The configuration constructor’s `ValueError` is reasonable for invalid construction (`brief.md:68–74`).

**S2 — Mandating one function per count risks fragmenting a shared classification rule.** `brief.md:93–108,159` defines one role-sensitive classification of outcomes, then prescribes separate functions for each count. `OutcomeFact` has no role, so independent implementations could repeat assignment-to-step association and string comparisons (`ledger.py:58–70`). The baseline favours cohesion and removal of repeated rules (`craftsmanship-baseline.md:50–55`).

**Change:** Allow counting functions to share the assignment association and outcome classification where useful. Keep ledger string comparisons local to the policy rules that consume them, and convert ledger roles to the public `Role` enum at a single boundary. Avoid duplicating the ledger’s vocabulary validation or introducing a translation layer.

## NIT

**N1 — Trim repeated process and sizing guidance.** `brief.md:11–24,150–157,191–207` repeats review, execution and publication constraints and reproduces the baseline’s metric table. The 150–200-line estimate adds little to the baseline’s existing cohesion guidance (`craftsmanship-baseline.md:66,85–91`).

**Change:** Reference baseline §5 directly, remove the production-line estimate, and consolidate repeated process statements while retaining provenance, the approved review budget and the distinction between static acceptance and executable verification.

## Overall assessment

The domain boundary is sound. The explicit import allowlist, read-only ledger dependency, absence of time and I/O, and independence from routing fit the approved architecture (`brief.md:37–46,184–189`; `craftsmanship-baseline.md:22,137–143`). No port is warranted. Trusting projected facts and consuming `StepFact.completed` avoids reconstructing ledger validity rules (`brief.md:50–59,129–132`; `ledger-brief.md:113–119,149`). Standard risk and the two review perspectives are appropriate.

VERDICT: CHANGES