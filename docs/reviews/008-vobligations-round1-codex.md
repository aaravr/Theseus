# 008 verification obligations review, round 1

## Summary

Static review of `f62da5b..HEAD` against ADR 0008 decision 2. No execution, builds, probes, network access or edits. The disposition itself is taken as decided.

All seven BLOCKING findings have identifiable V rows. The conversion preserves much of their substance, but the credit gate, closing evidence and replacement closure rule leave material gaps. In particular, V-06 and V-07 require evidence from cycles they themselves gate, omit affected destinations and prescribe methods incompatible with some of those destinations.

The three-step 0A.R completion, W2/W5 INCOMPLETE rule, DZ limits, plan §9 W5 exception, component budgets, order, roles, blocked statuses and containment are preserved in the text (D:3,15–25,39,111–119,222,240,249–255,275; all three briefs:2–6,14–20). Section 6 is unchanged in the diff. All R1, R2 and DR destinations remain intact. I found no new runner architecture. The F1 record introduces separate closure requirements beyond ADR 0008 decision 4.

D denotes `docs/increments/008-decomposition.md`, P denotes `docs/increments/008-isolation-boundary.md`, DR2 denotes `docs/reviews/008-decomposition-round2-codex.md`, and ADR8 denotes `docs/decisions/0008-post-restart-dispositions.md`.

## Traceability

| DR2 finding | Status | Evidence |
|---|---|---|
| BLOCKING 1 | FAITHFUL | DR2:26 → D:265. Final isolation before hashing, explicit exclusions, restore identity, transfer order, actual users and backend, independent passes, equivalent hypervisors and the conditional WSL alternative are retained. |
| BLOCKING 2 | PARTLY FAITHFUL | DR2:28 → D:266. Exact independent comparisons, Git objects, frozen inputs and real privileged comparisons are required. The closing evidence names SN and WS without covering every other run or resolving C-15's SN-only method (D:223). |
| BLOCKING 3 | PARTLY FAITHFUL | DR2:30 → D:267. The baseline, outer observations, confirmation and replica conditions are present. The gate omits §5 and does not explicitly displace the universal tagged transition for DF (D:112–117,134–139). V-06 also reinstates RG for A-13. |
| BLOCKING 4 | PARTLY FAITHFUL | DR2:32 → D:268. Expected inventory, controls, completion, errors and protected capture are represented. The gate omits ordinary RC, WS and the combined run. The SN pair demonstrates only inventory handling. |
| BLOCKING 5 | PARTLY FAITHFUL | DR2:34 → D:237,269. Ordered stages and additional events are present. The replacement loses explicit successful cycle and component review predicates and does not require a complete credited evidence chain. |
| BLOCKING 6 | PARTLY FAITHFUL | DR2:36 → D:270. The requested fault, identity, environment and brief observations are substantially present. The gate misses A-06 and relevant build and effective-state observations. RG alone cannot demonstrate all named destinations. |
| BLOCKING 7 | PARTLY FAITHFUL | DR2:38 → D:271. The separate B observations, W4 and W5 requirements and independent evidence binding are present. The closing methods omit WS, including WS-only C-11 (D:219). |
| SHOULD-FIX 1 | PARTLY FAITHFUL | DR2:42 → D:111,147,202–203,268. The cap, subcase IDs, DF expectations, static helper check and discovery checks survive. The gate does not cover every multi-fault row, and B-20's existing RC method remains unresolved. |
| NIT 1 | FAITHFUL | DR2:59 → D:18,273. The closure reference now points to §7. |

## BLOCKING

1. **The credit gate and V closure rules do not establish a usable evidence order.** ADR8:17–19 prohibits credit for *any work* dependent on an open V. D:256 prohibits credit only for runs. Static work such as B-21 and review or closure decisions can consequently escape that wording. D:257–261 describes two requirements for V closure, with the second limited to SN or seal records. That leaves RG, DF and WS evidence outside the general predicate. D:270–271 nevertheless invokes executable cycles as closing evidence. A V-06 target run performed before V-06 closes is expressly uncredited. The text does not establish whether that run can establish V closure, how it is distinguished from subsequent credited evidence, or how a V spanning A and C can close by A's component GO without C's later evidence (D:15,119,261,270).

   **Required change.** Apply the gate to all dependent work, including static checks, review decisions, obligation closure and combined acceptance. Make every row's closing evidence mandatory in addition to the common requirements. Distinguish independently captured qualification evidence from credited component evidence, with an explicit order that respects A → B → C and the first dependent component GO. Uncredited attempts must never silently acquire credit. Preserve the existing Z0 capture and no-self-attestation rule (D:261).

2. **V-02 lacks a complete per-run evidence requirement at closure.** D:266(a–e) requires the comparison for every run, yet its closing evidence specifies SN in the VM followed by WS. That does not specify the actual comparison records for RG, DF, RC, ordinary scratch tests or the combined run. C-15 still has only an SN stage (D:223), while V-02(e) explicitly requires real privileged inputs for C-15 as well as C-17. D:100–105,125–141 supplies no substitute for these missing actual-input records.

   **Required change.** Name §§3–5 and the combined run alongside the universal run gate. Require the independently captured comparison for each actual invocation, covering the reviewed input set and allowed correction diff. Explicitly attach the real privileged comparison to C-15 and C-17 before import or privilege. Separate initial procedure qualification from the continuing requirement to reject each run missing its own comparison.

3. **V-03 does not fully gate the rules that make a baseline truthful.** D:267 names §2 methods and selected IDs, while D:112–117 permits committing the changed subject before baseline and D:139 requires every target to make the tagged failure-to-pass transition. The new DF comparison cannot always satisfy that transition. D:249's stricter-requirement rule cannot decide between incompatible observations. D:270 further requires RG red/green for A-13 even when D:267(c) requires confirmation. B-17's RC-for-tests path (D:199,37) also needs the revised distinction.

   **Required change.** Gate §5's cycle, freeze and comparison rules explicitly, including every applicable DF, RC and RG destination. State which DF and confirmation comparisons replace the incompatible RG predicates. Preserve the exact old symptom and fault discrimination for genuine defects, and the reviewed sensitivity confirmation without artificial historical failure for sound cases. Make V-06 consistent with that selection.

4. **V-04 permits incomplete records outside its method list.** D:268 gates RG, DF, SN, B-20 and B-21. RC rows A-01–03, A-23–24 and B-17 (D:153–155,175–176,199) also depend on complete execution and inventory. WS-only C-11 (D:219), the WS portions of paired rows and the combined suite (D:19–22) are outside the gate. A-23 alone contains several independently required cases. D:268(a) requires an inventory to exist without explicitly requiring actual collection and results to match it exactly. D:137 compares the two observed inventories. Both can still omit the same expected case. The closing pair at D:268 covers only valid and incomplete inventory.

   **Required change.** Gate §§1, 2, 5 and 6 wherever the applicable record, completion, control and subcase requirements are used, including RC, WS and combined evidence. Require an independently reviewed expected inventory and exact reconciliation of actual IDs, cases and results against it. Require completed positive-control and independent teardown observations even when a target fails. Demonstrate rejection of the relevant incomplete or erroneous records and require protected actual records for each credited run. Reconcile B-20's static structural check with its retained RC coverage without dropping either existing acceptance condition.

5. **V-05 replaces the old closure sentence without retaining its successful-review requirement.** D:237 explicitly supersedes the previous predicate. D:269(a,d) requires stages to happen and both applicable decisions to precede component GO. A CHANGES decision is still a decision. An attempted or invalid run is still an event. The new text does not expressly require successful evidence for every stage, both applicable review GOs and the component GO for normal closure. D:119 makes component GO confirm already-closed obligations, leaving the point of final closure ambiguous. D:269(e) adds event names without requiring a recorded disposition distinguishing rejected attempts from credited ones, and omits an explicit RC event. D:269(f) describes DZ without defining its relationship to normal closure.

   **Required change.** Supply a complete replacement predicate. Require every applicable stage and subcase in order, with valid credited results, paired SN before successful WS where required, explicit ST or RC evidence, both applicable cycle GOs and final component GO. Distinguish readiness for component review from final closure. Require each attempt, rejection, correction and decision to have an immutable reference and an explicit credit outcome, including RC. Preserve reasoned Z0 disposition as a distinct recorded path with no conversion of missing or INCOMPLETE evidence, no waiver of the combined gate and only the existing P:99 unsupported-reversal exception.

6. **V-06 misses affected A destinations and prescribes an insufficient closing method.** DR2:36 covers D:158–168,225. A-06's kill, reap and wait faults (D:158) are outside D:270's gate despite the requirement that every operational fault produce a failed verdict and record. A-10–12 supply the build inputs and mapping, A-14 exercises the real build and A-15 observes effective running state (D:162–167). The gate names only A-13, A-16 and C-17 for the image comparison. This leaves no explicit dependency linking the actual build and running-state observations to the protected mapping. C-17 requires SN then WS (D:225), which the stated RG closing evidence cannot demonstrate.

   **Required change.** Include A-06 and the affected build and effective-state destinations in the gate, with explicit linkage between the protected build mapping and independently observed full running image ID. Retain separate mismatch, exact startup environment, changed-selection and genuine-absence observations. Specify the applicable RG or confirmation evidence and C-17's actual SN and WS requirements according to the corrected credit order.

7. **V-07 cannot demonstrate its workstation conditions through DF or SN alone.** D:271's closing evidence ends with DF or SN. C-11 is WS only. C-01, C-10, C-13 and C-14 require SN then WS (D:209,218–222). A synthetic launcher control cannot establish successful real rootless operation. Synthetic source and UID checks cannot establish the independently bound source and UID of the real capture. The same distinction applies to production tool discovery and positives. D:271 also leaves the applicable §3 routing and plan §9 dependency outside its Gates column.

   **Required change.** Name the affected routing and plan sections and require the relevant DF, paired SN and actual WS observations by destination, including C-11. Keep replica evidence separate from production evidence. Preserve the exact per-tool, per-target results, independent source and UID binding, W5 INCOMPLETE rule and narrowly labelled unsupported reversal.

## SHOULD-FIX

1. **Keep the F1 record within its decision and safe to retain.** ADR8:22 requires the service disabled and absence confirmed after another reboot. `docs/verification/f1-openclaw-2026-12-26.md:30–50` additionally makes masking and disabling root lingering mandatory. The latter affects the entire root user manager, and the observations do not establish that all its other uses should be disabled. The instruction to append outputs includes the complete unit contents, which have not been inspected for sensitive values (lines 26,31–35,50). The process check at line 46 can also match its own `grep`.

   **Required change.** Separate the decided closure conditions from proposed additional owner actions. Require secret-safe retained evidence and an absence check that excludes the observation process itself. Keep F1 open and reliance on receipts blocked pending the decided evidence.

## NIT

None. DR2-NIT1 is fixed.

This review closes no verification obligation, changes no status and authorises no execution.

VERDICT: CHANGES