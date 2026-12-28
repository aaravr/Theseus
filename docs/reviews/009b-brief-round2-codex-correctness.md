# 009b brief review — Correctness and readiness, round 2

**Static review only.** I read the supplied files using read-only commands. I executed no repository code, tests or builds, accessed no network and edited nothing. Executable verification remains pending.

## Round 1 disposition

| Finding | Status | Evidence |
|---|---|---|
| B1 — Historical attempt exhaustion | Resolved | `max_step_attempts` covers the whole history, precedes `Done`, and P3 includes both the historical exhaustion case and its below-bound control (`brief.md:88–91,113–114,126,158`). |
| B2 — Ledger capacity | Resolved | `next_assignment` is permitted, row 8 guards the inclusive bound, and the step-bound argument is correct. P9 covers both sides of the boundary (`brief.md:48,65,117,128,164`, `ledger.py:144–145,205–227`). |
| B3 — Pause precedence | Resolved | Pause precedes `not_started`, including for `EMPTY`. P5 distinguishes both initial states and requires restoration after resume (`brief.md:110–111,125,160`). |
| B4 — Test import allowlist | Resolved | The test allowlist explicitly includes the policy module (`brief.md:39–41`). |
| S1 — Control rejection contract | Partly resolved | The shared frozen rejection, enum, zero-based index, initial state and competing-error case are specified. Boolean rejection is demonstrated, but exact runtime type semantics remain ambiguous (`brief.md:55–61,71–78,136,161`). See S1 below. |
| S2 — Overlapping precedence cases | Resolved | P7 covers pending versus failover, repair versus pending, `Done` versus failover, and pause/resume over those combinations. A closed launch counterpart is required (`brief.md:162`). Its wording could be clearer, as noted below. |
| S3 — Verdict matrix and counter lifetimes | Resolved | P3 starts the reset case with a nonzero count. P8 separates both reviewer verdicts and requires all three deltas and persistence checks (`brief.md:158,163`). |
| S4 — Import and determinism controls | Resolved | Renumbered P11 and P12 include the permitted fixture, dynamic-import denial, independent snapshots, literal expectations, provider independence and contrasting outcome (`brief.md:166–167`). |
| S5 — Decision structure and complexity | Resolved | The brief permits cohesive helpers and preserves observable precedence without requiring every guard in one function (`brief.md:140–145`, `craftsmanship-baseline.md:57–77,91`). |
| S6 — Candidate interval and readiness evidence | Partly resolved | The candidate interval and ordered file-change evidence are defined. Code-review GOs are recorded verbatim, but the required contents of the brief approval record remain unspecified (`brief.md:178–190`). See S2 below. |
| N1 — Ledger string locations | Resolved | The permitted nested fields are named, and assignment construction uses `role.value` (`brief.md:46–54,129`, `ledger.py:57–78,172–175`). |
| N2 — Cumulative failover release | Resolved | Release requires the resulting limit to exceed usage. P4 includes cumulative grants over four charges (`brief.md:87,127,159`). |

## BLOCKING

**B1 — The acceptance fixture instructions cannot construct nonempty ledger-produced facts within the test import allowlist.**

The brief restricts inputs to facts produced by `ledger.fold` or `ledger.apply` and requires tests to build `ledger.Facts` literals directly (`brief.md:46,150–152`).

Every accepted `Started` sets `last_at` to an actual `datetime`. The ledger requires that exact type and a UTC offset of zero (`ledger.py:161–167,194–198`). The test allowlist excludes `datetime`, and the ledger imports its datetime types under private names (`brief.md:39–40`, `ledger.py:5–7`).

Consequently, a test following the literal-fixture instructions cannot construct even the started state in P1 with all the invariants of a ledger-produced projection. Using `started=True` with the default `last_at=None` silently steps outside the declared input domain (`ledger.py:81–96`).

P9 also needs an explicit synthetic-fixture allowance. Its boundary values otherwise require billions of preceding assignments to satisfy the ledger projection invariants (`brief.md:164`, `ledger.py:205–227`).

**Required change:** Explicitly permit compact synthetic projections for acceptance tests, specifying that omitted, unread fields may retain defaults and that P9 may override `next_assignment` without materialising the preceding history. Require ordinary fixtures to preserve the relationships among the fields the policy actually reads. Alternatively, allow `datetime` in tests and use complete ordinary projections, with a separately authorised synthetic capacity fixture.

This is a test-contract defect. The production capacity guard itself is correct.

## SHOULD-FIX

**S1 — Specify exact runtime types at the control and configuration boundaries.**

The wording for `invalid_grant` is ambiguous because a Boolean is an `int` subclass. P6 establishes the intended result for `True`, but neither the grant nor configuration contract settles whether other integer subclasses are accepted. Likewise, “one of the three control types” does not distinguish exact types from subclasses (`brief.md:55–61,71–78,161,165`).

This matters to a pure, total evaluator accepting arbitrary objects. Subclasses can supply behaviour during attribute access, comparisons or arithmetic. The ledger already uses exact runtime type checks at its boundary (`ledger.py:144–145,158–175`).

**Change:** Specify `type(value) is int` for A, F and grant counts, with the stated inclusive ranges. Specify exact control classes, rejecting other objects as `unknown_control`. Add subclass denial cases to P6 and P10 if exact types are intended.

**S2 — The approval record still lacks an explicit readiness requirement.**

The review materials include an approval record, and the Done-when clause requires both code-review GOs. Neither requires the approval record to establish that both independent brief reviews approved the candidate's starting revision (`brief.md:178–190`).

The baseline requires every applicable review to return GO and requires reports to be recorded verbatim (`craftsmanship-baseline.md:110–114`). This matters especially because the current revision is the single permitted repair (`brief.md:12`).

**Change:** Require the approval record to identify the approved brief commit and both verbatim brief-review GOs, or the explicit Z0 escalation disposition where applicable. Distinguish those records from the two subsequent code-review GOs.

**S3 — P7's closed counterpart can be read as contradicting `Done` precedence.**

P7 immediately follows “a final reviewer `GO` after failover exhaustion” with “the same failover-exhausted history with a grant and no open assignment → an exact `Launch`” (`brief.md:162`).

That literal history already has no open assignment. Adding a grant cannot change `Done` to `Launch`, because row 5 precedes row 7 (`brief.md:114–116`).

A valid interpretation exists if the intended counterpart refers to the first pending example with its open assignment removed, but the acceptance contract should identify that history unambiguously.

**Change:** Specify a coder step containing three `quota` outcomes. With an additional open assignment, expect `Wait(outcome_pending)`. Without that assignment and with `FailoverGrant(1)`, expect `Launch(coder,1)`. Separately require the final reviewer `GO` example to remain `Done` with or without the grant.

## NIT

**N1 — Make the acceptance-test count explicit.**

The revision contains P1–P12, with imports and determinism moved to P11 and P12 (`brief.md:154–167`). The expanded coverage is useful, but references to the former P1–P10 suite can omit those two obligations.

**Change:** Identify the revised acceptance suite as P1–P12 in the acceptance heading and subsequent review instructions.

## Checks that otherwise hold

- **Ledger compatibility.** All six exit-class strings, both roles and both verdict strings agree with the ledger. Assignment membership supplies the outcome role without reading provider identity (`brief.md:46–54,80–100`, `ledger.py:12,57–78,172–181,236–253`).
- **Decision coverage.** For valid controls, first-match precedence gives one decision for every reachable ledger projection. A completed reviewer necessarily has a verdict. An incomplete last step without an open assignment necessarily has a recorded outcome. Rows 9–13 therefore cover the remaining launch states (`brief.md:106–122`, `ledger.py:202–219,230–253`).
- **Launch legality.** New steps advance by one. Same-step launches preserve the role and require an incomplete step. No launch occurs with an open assignment or exhausted assignment capacity. These conditions agree with ledger rules 5–9 (`ledger-brief.md:134–138`, `ledger.py:202–227`).
- **Counter accounting.** The charge categories are disjoint and exhaustive, including reviewer `CHANGES` counted once through the verdict. Historical attempt exhaustion and cumulative repair exhaustion correctly precede `Done`. Pending precedes failover exhaustion, while valid pause precedes every decision row (`brief.md:82–127`).
- **Acceptance coverage.** Subject to B1 and S3, P1–P12 have derivable positive and denial expectations. P8's complete delta matrix and P12's contrasting outcome prevent materially vacuous implementations (`brief.md:154–167`).
- **Domain independence.** The permitted inputs and imports exclude provider choice, time-dependent decisions, I/O and routing. No 009c implementation is required (`brief.md:34–54,169–174`).
- **Review budget and verification.** Standard risk, fresh independent correctness and craftsmanship reviews, a single repair per phase and escalation after a second CHANGES are coherent. Static acceptance is explicitly separated from executable verification and assurance admission (`brief.md:11–22,38,185–192`, `craftsmanship-baseline.md:93–114`).

The revised production decision policy is substantively sound. The remaining blocking issue concerns whether its required acceptance evidence can be constructed under the brief's own constraints. This is round 2, so the stated escalation to Z0 applies.

VERDICT: CHANGES