# RF-003: complexity-reduction experiment (WP3)

**Date:** 2026-12-29. **Recorded on Z0's instruction** (`docs/hygiene/z0-authority-2026-12-29-reassessment.md` §2).

**What this experiment is.** This is **complexity reduction, not incremental repair.**
- The question is whether the bespoke machinery should exist at all. It is not how to fix it.
- Nothing is changed or applied. WP2 and WP3 stay frozen at `48ef25b`, with verdict CHANGES and unpublished.
- Every earlier review verdict stands unchanged.

**Numbering.** "RF-003" is also the number of `RF-003-wp1-specification-authoring-defects.md`, which the operator created earlier. Z0 named this experiment RF-003, so both files are kept. The collision is listed as an owner decision.

## 1. Trigger

The bounded WP2/WP3 repair (`73ca464`) added seven WP3 tools: 972 lines by the operator's count, plus 209 lines of fixtures. Its confirmations (`48ef25b`) found ten blocking findings, all caused by the repair. Two of them are false-success paths, in WP3 B2 and in B5 in combination. Z0 judged that the preparation approach needs reassessment before any further implementation.

## 2. Method

1. **The advisory.** A read-only, stateless Codex advisory assessed each tool against Z0's five questions, and proposed the smallest safe procedure using established tooling. It is recorded verbatim at `docs/reviews/rf003-wp3-complexity-advisory-codex.md` (58,786 tokens).
2. **The independent evaluation.** The operator (Claude) evaluated that advisory against the accepted requirements (§3). The operator wrote the tools under assessment. The evaluation is therefore of the *proposal*, not a review of the operator's own tools, and an independent reviewer should confirm it if Z0 relies on it.

## 3. Claude's independent evaluation of the advisory

### 3.1 Where it is consistent with the accepted requirements

| Accepted requirement | The advisory's treatment | Evaluation |
|---|---|---|
| V-04(a): an exact node-ID inventory | Kept. The expected list is reviewed independently against the source. `--collect-only` is never used as the authority | **Consistent.** It also correctly classes `--collect-only` as candidate execution, because collection imports the test modules |
| V-04(e): errors rejected | Kept, as an explicit classification. An ERRORED outcome is never credited | Consistent |
| The 008 plan §2 raw-blob export rule, and V-02 | Kept. It rejects `git archive`, and requires isolated Git from bootstrap onwards | Consistent |
| ADR 0004, the offline wheelhouse | Kept, as a fixed manifest of five wheels plus `sha256sum --check --strict` and a hash-enforced offline install | Consistent. Strictly tighter than lock parsing, because the membership is explicit |
| ADR 0007 §3, clean restore of a seal | It favours a complete baseline sealed once over a per-run OCI import (WP2 B4) | Consistent, but it **moves work into the VM seal**, which is already the critical path |
| The ADR 0009 hold on ingestion scripts | Kept. It states that fixed-file transfer depends on a separately approved transport | Consistent |
| Z0: no acceptance of escape residuals | Kept, stated explicitly (§5.2, §6). It does not rely on `memfd_create` or `noexec` | Consistent |
| Interim evidence ≠ adversarial verification ≠ admission | Distinguished in §5, including that the evidence earns no retrospective credit | Consistent with R8 and with V-05's credit rules |

**Spot-check of the advisory's inventory claim** (static; pytest 8.4.1 parametrize ID rules):
- An instance of an `int` subclass satisfies pytest's numeric `isinstance` branch, so its ID is `str(value)`.
- A generator object has a string `__name__` (`<genexpr>`), so pytest uses it.
- Both corrections are therefore plausible. The operator's tool classified both cases as nameless, which was wrong.
- This supports the advisory's main point. Maintaining a partial pytest emulator is a risk out of proportion to a single frozen candidate.

### 3.2 Where the operator differs or adds to the advisory

1. **Complexity is relocated, not removed.**
   - The XML comparison that replaces `reconcile.py` still needs reviewed expressions: XPath, a secure parser configuration and a rejection profile. That is a small program, written in another language.
   - The advisory says so (§4.4, "manual procedure becomes an undocumented program").
   - The operator's addition is a condition: the replacement must be accepted on the *same* evidence the custom tool would have needed. That means rehearsal against inert negative samples, including every fixture class, and an unknown, namespaced or conflicting outcome element.
   - Without that, B2 returns in a less visible form.
2. **The advisory does not shorten the critical path.**
   - Every entry condition in its §2.2 is a WP2 gate that was open before WP3 existed: criterion 4, I1-F1, the integrity of the trusted metadata (R-A1), the composite seal, and guest-to-host transfer.
   - The WP3 tools were never what blocked a run. RF-003 can reduce what *will* need review once a route exists, but it cannot bring that route closer.
3. **The line count differs.**
   - The advisory reports "1,171 lines" in the seven executables.
   - The operator counts **972**: `derive_node_ids.py` 385, `reconcile.py` 269, `verify_handoff.py` 138, `verify_export.sh` 80, `check_wheels.sh` 36, `seal.sh` 33, `check_output.sh` 31. The fixtures add 209.
   - This changes no conclusion and is recorded as observed.
4. **"Independent human classification."** In this project, the classification reviewer is a Goldfish session. The human is Z0, who confirms it.
   - The advisory's decision table (§2.6) is conservative and consistent with R13.
   - Z0's confirmation should be of the classification, not a re-derivation of it.
5. **The test-first and craftsmanship rules.**
   - These apply to implementation increments (OPERATING.md).
   - If any helper is kept, or written again later, the advisory's "demonstrated necessity" test should come first. Then tests-first, then the craftsmanship triad.
   - The WP3 tools were written without either, which is a contributing cause recorded here.

### 3.3 Weakening check

The operator found **no requirement or acceptance criterion weakened** by the advisory's proposal. Every R1–R14 row is kept as a requirement (advisory §3.1), and every shortcut in advisory §6 is excluded explicitly.

One residual applies to **any** procedure with manual steps:
- Repeating them is error-prone.
- The advisory limits the procedure to one frozen candidate and one attempt.
- Automation should be reassessed if repeat verification is ever needed.

The operator agrees.

## 4. Metrics (baseline for the experiment; no earlier figure is changed)

| Measure | Bespoke approach (WP3 revision 2) | Simplified approach |
|---|---|---|
| New executable lines | 972, plus 209 fixture lines | 0 new tools. One reviewed specification and one checklist (not yet written) |
| Review tokens spent on WP3 so far | 41,544 + 41,066 (round 1), then 79,311 (confirmation) | Advisory: 58,786 |
| Blocking findings caused by the repair | 5 (WP3), 2 of them false-success paths | Not yet measurable |
| Owner interventions on WP2/WP3 | 3 directives: work packages, bounded repairs, reassessment | — |

**To be measured if Z0 adopts the simplified approach:**
- the review effort to accept the specification and checklist;
- rehearsal failures;
- new defects;
- owner interventions.

The comparison is meaningful only once a route exists (§3.2 point 2).

## 5. Operator recommendation to Z0 (not a decision)

1. **Adopt the principle as the default for interim preparation** (owner decision): established tooling and reviewed single-action steps first; a bespoke helper only on demonstrated necessity, and then test-first.
2. **Do not start WP3 rework** until WP2's gates have an authorised path. The binding constraints are the environment and the evidence path, not the tooling.
3. **Keep the frozen WP3 tools and fixtures as historical material.** The fixtures' failure classes are reusable as the negative-sample set for any replacement procedure.

## Correction (appended 2026-12-29): renumbered RF-004

On Z0's instruction after mailbox event 93, **this complexity-reduction experiment is RF-004.**
- `RF-003` remains the number of `docs/research/RF-003-wp1-specification-authoring-defects.md`.
- This file keeps its original name and text, so that existing cross-references still resolve. Every mention of "RF-003" above, and in the records that cite this file, means **RF-004** when it refers to the complexity-reduction experiment.
- No verdict or other content is changed.
