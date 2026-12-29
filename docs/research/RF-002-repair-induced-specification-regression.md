# RF-002 · Repair-induced specification regression and owner-attention bottlenecks (009e Addendum A1)

**Recorded:** 2026-12-29, at Z0's request (remediation experiment, Phase 5).

**Scope:** n = 1 increment, 009e, its brief and its pre-implementation addendum A1. **All verdicts are static.** Nothing has been executed. This finding changes **no** global governance policy and sets **no** repair-budget precedent.

## 1 · Observed baseline (before the experiment)

These are preserved from `docs/experiments/research-metrics-009e-convergence.md`.

| Measure | Value |
|---|---|
| Findings raised after a repair or amendment that were attributable to the newly written text | **10 of 15** (brief round 2: 3 of 5; A1: 4 of 6; A1 repair 1: 3 of 4) |
| Review sessions / Codex tokens | **11 sessions, 290,053 tokens** |
| Owner interventions / escalations | **5 / 3** |
| Elapsed time, first brief commit → A1 repair-1 outcome | 9 h 01 min |
| of which, one owner-authorisation wait (00:46:40Z → 08:41:12Z) | 7 h 55 min, **≈ 88 %** (87.7 %) |
| Operator (Claude) tokens; cost | Not available; not estimated |

## 2 · The experiment

The change of process Z0 asked for was this: the operator stopped authoring the replacement text itself.
1. A read-only Codex **advisory** session proposed exact old→new replacement text for the four outstanding findings (B1, B2, S1, N1), using the owner's directions.
2. The operator **evaluated** each proposal against the brief, the addendum and the pinned components, and applied the agreed ones **mechanically**. The script required each old text to occur exactly once.
3. A **fresh** Codex session confirmed the result.

**Independence limitations:**
- This is not blind review. The advisor and the confirmer share a provider, and both saw the earlier findings. The confirmer also saw the proposals.
- The operator wrote one B1 addition, which moved the advisor's self-disclosed residual into the criteria and added a reviewer check, and the remediation-record section.

| Step | Revision / evidence | Tokens | Wall time |
|---|---|---|---|
| Authority recorded | `08b10cf` (08:51:06Z) | — | — |
| Advisory proposals | `codex-009e-a1x-propose/` | 15,785 | 47 s |
| Evaluation and application | `80de533` (08:53:24Z) | — | about 1 min (advisory end 08:52:11Z → commit 08:53:24Z) |
| Confirmation | `codex-009e-a1x-confirm/`, `009e-addendum-A1-experiment-confirmation-codex.md` | 22,615 | 42 s |

**Verdict: CHANGES.**
- B2 resolved.
- N1 resolved.
- S1: the normative text is correct, but the operator's remediation record contains a false inequality.
- B1 incomplete.

## 3 · Comparison with the previous repair approach

| | A1 repair 1 (operator-authored) | Experiment (reviewer-proposed) |
|---|---|---|
| Findings targeted | 6 | 4 |
| Fully resolved, per the confirmer | 3 (B2, S1, N1) | 2 (B2, N1), plus S1's normative text |
| Carried forward unresolved | 3 (B1 incomplete, S2 incomplete, N2 partial) | 1 (B1) |
| **New defects introduced** | **3**, all in operator-authored text | **1**, in operator-authored text (the C ≤ 2.52 × 10¹⁷ rounding in the remediation record). **0 in advisor-proposed text.** |
| Blocking after the confirmation | 2 | 1 |

**Answer to Z0's question.**
- In this one trial, the reviewer-proposed approach **reduced newly introduced defects from 3 to 1**.
- The advisor-proposed text introduced **none**.
- The single new defect, and the one ineffective addition (the B1 reviewer check), were in text the operator wrote. That is the same failure source the baseline identified.
- n = 1, so this is suggestive, not established.

## 4 · B1 is a specification-feasibility problem, not a wording problem

B1 failed three times (A1, repair 1, the experiment). The confirmer's counterexample has an implementation iterate an exact built-in `list` or `tuple` after the `dict` check fails and before it returns `ConfigError`.
- Iterating an exact built-in container invokes no Python-level hook. Instrumented subclasses can't see the counterexample, because they take a different branch, and instrumented elements can't either, because they are never unpacked.
- **No black-box acceptance test can make that traversal fail.** The owner's direction, "the test must fail if the implementation touches the container before rejecting it", is unachievable for exact built-in containers by observing those containers.
- The advisor disclosed this residual in its own self-check. The operator's reviewer check did not close it, because the counterexample performs the `dict` check first.

**Implication:** convergence on B1 needs an **owner decision about the form of evidence**, not a further repair. Some candidates, for Z0 to choose from, each with its trade-off:
- (a) **Accept the stated residual.** Subclass instrumentation becomes the observable evidence, the production rule stands, and the residual is recorded.
- (b) **Use a white-box test** that traces which `load_config` lines execute on the rejection path. This is stronger, but couples the test to the implementation's structure.
- (c) **Use a static criterion** that `load_config` contains no loop, comprehension or call over `raw`. Z0 has excluded additional gates.

## 5 · The owner-attention bottleneck

| Measure | Before the experiment | After the experiment |
|---|---|---|
| Owner interventions (009e) | 5 | **6** |
| Escalations | 3 | **4** (a 7th owner intervention is now needed) |
| Codex sessions / tokens | 11 / 290,053 | **13 / 328,453** |
| Latest owner response time | 7 h 55 min | about 4 min (mailbox event 83 at 08:47:16Z → authority recorded 08:51:06Z) |

- Model compute stays small: 422 s (about 7 min) of reviewer wall time in total.
- Elapsed time is governed by owner response latency. A rule that any CHANGES stops the work turns each residual into one owner round-trip, whatever its size.
- The S1 defect in this round took one rounding in a descriptive record, not in normative text.

## 6 · Interpretation limits

- n = 1, one author, one reviewer provider, and exposed reviewers.
- The operator classified the findings by cause.
- The operator's own token use is unmeasured.
- None of this demonstrates runtime correctness.

## 7 · Extension: owner-directed B1/S1 resolution (Z0, 2026-12-29)

**Decision:** Z0 resolved B1 by a structural requirement, independent source review and an accepted assurance limitation (option (a)). This is recorded as an assurance-strategy clarification, not a waiver. Z0 also directed S1 to use exact integers. The operator applied both at `aea8413`, mostly in Z0's own wording.

**Fresh confirmation: CHANGES, with 0 blocking findings.**
- B1's structural resolution and S1 were confirmed.
- One SHOULD-FIX: the E12 sentence claiming that "for the instrumented inputs, a rejection … after consumption fails the test" overclaims, because `list.__iter__(raw)` bypasses subclass hooks.
- One NIT: a duplicated status condition.
- 19,967 tokens; 42 s.

**Provenance of the SHOULD-FIX:**
- The original sentence ("a rejection that happens only after consumption fails the test") was operator-authored in repair 1 (`94aecb5`).
- It went **unflagged by two confirmations** (repair 1 and the experiment). The operator narrowed it at `aea8413`, but didn't remove it.
- It is the second time in 009e that an assurance *claim*, rather than a requirement, failed review. The first was the binary64 statement.

### Findings distinguished by kind, as Z0 requested

The operator classified the A1 findings across all four confirmations (A1, repair 1, experiment, B1/S1).

| Kind | Findings | Notes |
|---|---|---|
| **Actual specification defects** (the requirement or design text was wrong or self-contradictory) | A1 B2 (release "has ended"), A1 N1 (inventory), A1 S1 (idempotency stated as submission); repair-1 B2 (gate rule 4 rejects the specified formula), repair-1 N1 (ledger classification) | These are real errors in normative text, fixable by wording |
| **Inadequate test coverage** (the property is observable, but no test required observing it) | A1 B1 (no outer generator, iterator or list cases); A1 S2 (the gate missed aliasing) | Closed by adding fixtures (E12) and gate rules |
| **Properties not fully observable by black-box testing** | repair-1 B1, and experiment B1 (iteration over exact built-in `list`/`tuple`); the B1/S1 SHOULD-FIX (base-class calls bypass subclass hooks) | No finite fixture set closes these. Z0 resolved them by a structural requirement plus source review. |
| **Assurance claims exceeding the evidence** | A1 N2 and repair-1 S1 (JSON and binary64 precision); experiment S1 (rounded inequality); B1/S1 SHOULD-FIX (the "fails the test" claim) | Descriptive text about guarantees, not requirements. This is the most persistent residual category. |
| **Assurance mechanisms that introduce disproportionate complexity** | repair-1 gate rule 4 (an operand grammar for `digest`); the trajectory of the B1 fixtures (pairs, then outer subclasses, then a considered line-tracing option) | Each mechanism added a new failure surface. Z0 halted the trajectory: no tracing, no extra AST gates. |

### The reviewer-proposed remediation experiment: one trial

- This is **one trial (n = 1), not sufficient evidence of general effectiveness**.
- In it, advisor-proposed text introduced 0 new defects. The operator's own edits introduced 1, and kept an existing overclaim.
- A plausible but unverified explanation is that the advisor was the same provider as the confirmer, so its text was pre-aligned with the confirmer's standards. That is a known limitation of the design, not a measured effect.

### Running totals (009e, before implementation)

| Measure | Value |
|---|---|
| Codex review and advisory sessions | 14 (9 brief, 4 addendum confirmations, 1 advisory) |
| Codex tokens | 348,420 |
| Owner interventions / escalations | 7 / 5 |
| Addendum confirmations | 4, all CHANGES. Blocking per confirmation: 2 → 2 → 1 → 0. |

## 8 · Closure by explicit owner adjudication (Z0, 2026-12-29)

After the fourth confirmation (0 blocking), Z0 **adjudicated the two non-blocking findings**. This is recorded as an owner adjudication after specification convergence, **not** as another repair-budget extension.
1. The operator made editorial corrections: deleted the overclaim, qualified the counters, and removed the duplicate (`7c55c8a`).
2. A bounded diff confirmation (8,262 tokens, 15 s) returned CONFIRMED.
3. The owner accepted the addendum. The reviewer verdict stays CHANGES with 0 blocking, and this is not a reviewer GO.

**Observation:**
- The editorial correction **deleted** a claim instead of rewording it. It got through first time, under a check narrower than a comprehensive review.
- Earlier rewordings of assurance claims each produced a new finding.

**Totals at implementation readiness (009e):**
- 15 Codex sessions and 356,682 tokens;
- 8 owner interventions and 5 escalations;
- elapsed time from the first brief commit (2026-12-28T23:44:46Z) to the acceptance commit (`6dcde58`, 2026-12-29T09:07:12Z): 9 h 22 min.
