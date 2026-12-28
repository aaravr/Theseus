# 008 verification obligations review, round 2

## Summary

Static review of the repair `c65e9c9..HEAD` and the complete disposition `f62da5b..HEAD` against ADR 0008 decision 2. No repository execution, tests, builds, network access or edits. Z0's disposition is taken as decided.

The repair restores substantial coverage, particularly the per-invocation input comparisons, expected inventories, A destinations and workstation observations. Three material problems remain. Qualification permits credit before V closure and creates a circular completion dependency. The revised DF comparison cannot represent some genuine historical defects. The replacement closure predicate still permits incomplete evidence for corrected synthetic logic.

The component order, roles, budgets, blocked brief statuses, containment, W2/W5 INCOMPLETE rule, DZ evidence limits and plan §9 W5 exception are retained. The three completion steps remain in §1, but their effective ordering conflicts with §8. Section 6 is unchanged in the complete diff. All R1, R2 and DR destinations remain intact. No new runner architecture was introduced.

D denotes `docs/increments/008-decomposition.md`, P denotes `docs/increments/008-isolation-boundary.md`, DR2 denotes `docs/reviews/008-decomposition-round2-codex.md`, VR1 denotes `docs/reviews/008-vobligations-round1-codex.md`, ADR8 denotes `docs/decisions/0008-post-restart-dispositions.md`, and F1 denotes `docs/verification/f1-openclaw-2026-12-26.md`.

## Traceability

| DR2 finding | Status | Evidence |
|---|---|---|
| BLOCKING 1 | FAITHFUL | DR2:26 → D:263,276,328. Final isolation, explicit exclusions, restore identity, transfer ordering, actual users and backend, privileged rehearsals, equivalent hypervisors and the conditional WSL alternative are retained. |
| BLOCKING 2 | FAITHFUL | DR2:28 → D:329. Independent exact comparisons cover every actual invocation, frozen external inputs, allowed corrections, Git objects and real privileged inputs for C-15 and C-17. |
| BLOCKING 3 | PARTLY FAITHFUL | DR2:30 → D:34,37,112,139,315–322,330. Freeze, sensitivity confirmation and outer observations are present. The old-subject comparison excludes genuine clean-copy defects and leaves the RC-for-tests requirement unresolved. |
| BLOCKING 4 | FAITHFUL | DR2:32 → D:331. Expected inventory reconciliation, normal completion, controls, teardown, actual target observations, global error rejection, protected capture and combined outcomes are required across methods. |
| BLOCKING 5 | PARTLY FAITHFUL | DR2:34 → D:237,292–314,332. Ordered stages, explicit credit outcomes, immutable references and DZ limits are present. Corrected SN logic lacks a mandatory fix-review and successful post-correction chain. |
| BLOCKING 6 | FAITHFUL | DR2:36 → D:158–170,225,333. A-06 through A-18 and C-17 are gated. Operational faults, interrupted cleanup, independent image comparison, mismatch, startup environment and both brief paths are covered. |
| BLOCKING 7 | FAITHFUL | DR2:38 → D:209–211,218–222,334. Separate B observations, real W4 control, W5 replica and production results, independent capture binding and destination-specific WS stages are present. |
| SHOULD-FIX 1 | FAITHFUL | DR2:42 → D:111,175,202–203,292,331. Stable subcases, mandatory records, reviewed DF expectations, the three-obligation cap, B-20's additional static check and B-21's discovery checks are retained. |
| NIT 1 | FAITHFUL | DR2:59 → D:18,237,336. The closure reference points to §7, which identifies its replacement predicate. |

## Round-1 findings

| VR1 finding | Status | Evidence |
|---|---|---|
| BLOCKING 1 | PARTLY RESOLVED | D:262–286 expands the gate to all work, separates Q from credited evidence and prohibits retrospective credit. Qualification still permits dependent credit before closure, and D:18–22,277,329–332 create a completion cycle. |
| BLOCKING 2 | RESOLVED | D:329 explicitly covers §§3–5, combined acceptance, every actual invocation, mandatory rejection of missing comparisons and real C-15/C-17 comparisons before import or privilege. |
| BLOCKING 3 | PARTLY RESOLVED | D:112,139,315–322,330 expressly replaces the universal transition and extends the gate. D:34,37,317,321 still conflict with truthful clean-copy defects and test-based RC. |
| BLOCKING 4 | RESOLVED | D:292,331 covers §§1,2,5,6, every applicable method, expected inventory reconciliation, protected records, rejection cases, independent teardown, B-20 ST plus RC and B-21. |
| BLOCKING 5 | PARTLY RESOLVED | D:292–314,332 distinguishes readiness and closure, records credit outcomes and preserves DZ limits. The SN correction path remains incomplete, and D:119 still describes component GO as confirming prior closure. |
| BLOCKING 6 | RESOLVED | D:333 includes the missing A destinations, protected build mapping, independently observed running identity, separate environment and brief cases, RG or CF evidence and C-17 SN then WS. |
| BLOCKING 7 | RESOLVED | D:334 names routing and plan dependencies and specifies DF or CF, paired SN and actual WS by destination, including C-11. Replica and production observations remain separate. |
| SHOULD-FIX 1 | RESOLVED | F1:52–89 supersedes the original closure instructions, separates additional owner actions, limits retained evidence, excludes the observation process and keeps F1 and receipt reliance blocked. A remaining reliability issue is identified below. |

## BLOCKING

1. **The qualification gate changes ADR 0008's credit condition and makes completion circular.** ADR8:16–20 requires that no work dependent on an open V earn credit. D:266–268 instead permits credit once a V is *qualified for a component*. D:275–277 defines qualification separately from closure and requires credited destination evidence for closure. Consequently A can receive credit and component GO while V-06 still awaits C-17. Calling the intermediate state qualified does not demonstrate that the full gating obligation has been satisfied.

   There is also a direct ordering contradiction. D:18 requires every V closed before step 2. D:277 requires every gated destination's credited evidence for closure. V-02 and V-04 explicitly gate and require the combined run's actual records (D:329,331). V-05 also gates combined acceptance (D:332). The step-2 run therefore supplies evidence required before step 2 can begin.

   The row gates otherwise cover the affected destinations through explicit IDs or inclusive section references (D:269,328–334). However, V-07's Q requires ST at each relevant cycle's test review while D:283 requires qualification before those cycles. V-06's C qualification has no separately specified C rehearsal or review item beyond the common ST requirement (D:276,282,333).

   **Required change.** Restore the ADR8 credit predicate. Define independently demonstrable V closure before dependent credit, with protected Z0 qualification records and Codex ST GO. Keep subsequent actual invocation and destination records mandatory for their own credit and acceptance, without using the combined run to establish a prerequisite for that run. Specify an achievable review order for V-06 and V-07 across components. Preserve the rule that uncredited work cannot acquire credit retrospectively. Do not introduce an intermediate state that grants credit while required V evidence remains outstanding.

2. **The replacement DF comparison excludes the historical defects it must demonstrate.** D:34 expressly accommodates an old subject erroring on correct code. DR2:30 requires the exact old symptom and an outer observation for B-16 and B-18. D:317 instead requires the old clean copy to pass and places the old symptom on each faulted copy. B-16's missing fixture parent and B-18's stale expected refusal message can manifest on the correct implementation itself (D:198,200; `docs/reviews/008-round2-codex.md:46`). Requiring an old clean subject pass excludes those cases. A healthy outer observer can successfully establish an old subject's specific failure on correct code.

   D:315 replaces only §5's tagged transition. D:37 still requires a DF run for a test-based RC item, while D:321 allows B-17 to become CF, DF or RG and D:331 continues to list B-17 under RC. D:299 does not require the supplementary discrimination or sensitivity evidence. D:321 also allows DF for A-13 and A-14 while V-06's credited methods are RG or CF (D:333).

   **Required change.** Define separate outer-check health and subject outcomes for each clean and faulted copy. Permit a reviewed, exact historical clean-copy symptom where that is the genuine defect. Continue rejecting unrelated setup, collection and generic errors. Explicitly reconcile §2 DF and test-based RC with §8, retaining the existing green regression run and appropriate discrimination or sensitivity evidence. Restrict method selection by defect type and make the destination and closing-method lists agree.

3. **V-05 still permits closure after an incomplete synthetic correction cycle.** D:300–301 requires only test-review GO and paired SN results, followed by WS where applicable. D:332(c) requires a frozen failing case before correction, but neither the stage table nor the credited-chain predicate requires a fix-review GO for that correction or a successful rerun of that same frozen case against the reviewed correction. A correction event can therefore be logged and the obligation closed using a paired result without demonstrating both applicable review decisions and the complete before/after chain. D:306 excludes CHANGES decisions but does not require the missing decision to exist.

   D:292 also makes readiness depend on the stages of the primary method. C-15 remains SN in D:223 but has an additional real WS comparison in D:329. B-20 remains RC in D:202 but has an additional ST requirement in D:331. Those additional requirements must be part of readiness itself, especially given the delayed V closure in D:277. D:119 still requires an already-closed obligation at component review, whereas D:305 makes component GO the event that closes it.

   **Required change.** Require a credited, successful chain for every applicable primary and supplementary stage and subcase. For defective synthetic evidence logic, require the reviewed frozen failing case, its observed failure before correction, reviewed correction with fix-review GO, and successful rerun of the frozen case and required pair before any dependent WS stage. Require explicit successful procedure review where applicable. Reconcile §5 component review with the readiness predicate so component GO confirms readiness and establishes closure. Preserve the independent DZ path and all existing combined-evidence restrictions.

## SHOULD-FIX

1. **The corrected F1 absence check can still record an observation failure as absence.** F1:74–79 suppresses process-name read failures and emits `scan-done` unconditionally. The listener pipeline can produce a zero count when `ss` fails. F1:56–58 requires actual post-reboot absence, and F1:89 correctly leaves that evidence outstanding. The same line says “disabled or masked” while the decided predicate specifies disabled (ADR8:22).

   **Described change.** Require evidence that both observations completed successfully, distinguishing disappearing processes from inaccessible or otherwise failed observations. Require successful listener enumeration before accepting a zero count. Keep the pending evidence description consistent with the decided disabled-state requirement. Retain the secret-safe evidence and separate owner actions.

## NIT

None.

This review closes no verification obligation, changes no status and authorises no execution. The last permitted repair round leaves unresolved blocking findings for Z0's disposition.

VERDICT: CHANGES