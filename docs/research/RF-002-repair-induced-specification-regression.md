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
