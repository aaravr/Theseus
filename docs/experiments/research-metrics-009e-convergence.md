# Research metrics · 009e: brief convergence, owner interventions, addendum

Recorded separately at Z0's request, 2026-12-29. This is n = 1. **All verdicts are static.** None of them shows runtime correctness, and nothing has been executed.

## Brief convergence across the three review rounds

All reviews are by Codex Goldfish; the author is Claude.

| Round | Brief | Correctness | Security | Craftsmanship | Blocking (sum) | Committed |
|---|---|---|---|---|---|---|
| 1 | `88ce0a0` | CHANGES (7 B) | CHANGES (3 B) | CHANGES (4 B) | 14 | 00:10Z → reviewed by 00:15Z |
| 2, after the single repair | `bfdf73e` | CHANGES (3 B) | CHANGES (1 B) | CHANGES (1 B) | 5 | 00:15Z → escalated at 00:17Z (`5785b60`) |
| 3, under the extension | `df40fd1` | GO | GO | GO | 0 | 00:37Z → accepted at 00:39Z (`7b7d63f`) |

- **Shape of convergence:** blocking findings went 14 → 5 → 0. Most round-1 blockers were RESOLVED in round 2. The round-2 blockers were *deeper* forms of the same three themes: ownership and fencing, lease lifecycle, and configuration provenance. They were not new areas.
- **First-pass acceptance:** none. The brief needed two repairs, and the second of them needed the owner's extension.
- **Repair effectiveness:**
  - Repair 1 resolved 25 of the 30 round-1 findings assessed in the round-2 tables (correctness 10/13, security 6/8, craftsmanship 9/9), counted from those tables.
  - Repair 2 resolved all five extension items, with 0 blocking findings remaining.

## Owner interventions

1. **Escalation decision after round 2,** answered by the **exceptional review-budget extension** (one round, restricted to five findings, no precedent, counters not reset).
2. **Conditional implementation authorisation,** tied to a pre-implementation addendum.
3. **The addendum A1 confirmation returned CHANGES** (`7f30b51`), which escalates again. That is the third owner touch-point for 009e before any code exists.

## Reviewer exposure to earlier findings

| Review | Exposed to earlier findings? |
|---|---|
| Brief round 1 | No. One input error: the cited Z0 items 7–8 were missing from the supplied record. Two reviewers raised it. |
| Brief rounds 2 and 3 | Yes, deliberately: the previous round's findings, verbatim, so that resolution could be judged |
| A1 confirmation | Yes, deliberately: the round-3 reviews |

Exposed reviews can't be counted as blind discovery.

## Deterministic gates versus reviewers

- **009e:** no deterministic gate applied, because no code exists yet. The gates are planned for implementation (scope, the import allowlist, forbidden calls and arithmetic, and the baseline §5 metrics).
- **For comparison, 009-R2 R2-C** (RF-001): the AST scope gate caught the regression before review, and the reviewers were not blind to it.

## Addendum A1

| Item | Value |
|---|---|
| Drafted | `8cefdeb` (00:44Z), wording fixes `18dcc23` |
| Confirmation | One Codex session covering all three dimensions; 22,859 tokens |
| Verdict | **CHANGES:** B1 (E12 outer-boundary FP-001 cases), B2 (release-failure wording), S1, S2, N1, N2 |
| Escalated | `7f30b51` (00:46Z) |

**Observation:** B2 is a residue of BN-3. The addendum's own A1.1 was correct, but A1.3 restated an older claim.

## Implementation

**Not started.** Its authorisation was conditional on addendum GO, and that condition failed twice (A1 and A1 repair 1). Implementation and review durations: none.

## Addendum A1 repair 1 (second owner-authorised extension)

| Item | Value |
|---|---|
| Authority recorded | `f258bab` (08:41Z) |
| Repair | `94aecb5` (08:42Z), with an operator consistency check table before review |
| Confirmation | One fresh Codex session covering all three dimensions; 39,566 tokens; 08:43:19Z–08:44:22Z |
| Verdict | **CHANGES:** B1, B2, S1, N1 |
| Recorded | `4f2785b` (08:45Z). Addendum **BLOCKED**. |

**Repair effectiveness:**
- Of the 6 previous findings, the reviewer assessed 3 as resolved (B2, S1, N1), 2 as incomplete (B1, S2) and 1 as partial (N2).
- The repair introduced **3 new findings** in its own new text:
  - B2: gate rule 4 versus the brief's digest formula;
  - S1: the binary64 claim;
  - N1: the consistency table.
- **1 finding was carried forward:** B1, as a residual of the previous B1.
- The operator's pre-review consistency check did not catch either new defect. One of them (N1) is in the consistency table itself.

## Findings introduced by repairs versus carried forward

Only what the review records state is classified. Brief round 1 is not classified, because it had no prior repair.

| Review | Blocking or listed findings | Introduced by the preceding repair | Carried forward (same theme, unresolved or deepened) |
|---|---|---|---|
| Brief round 2 (5 blocking) | correctness B2, B6, B8; security B2; craftsmanship B (E10) | 3: correctness B2 (the repaired ownership text contradicts the contract), correctness B8 (new conversion path), craftsmanship E10 fixture (the reviewers' "new findings introduced by the repair") | 2: correctness B6 (start or lease paths), security B2 (RT-3 provenance) |
| A1 confirmation (6) | B1, B2, S1, S2, N1, N2 | 4 in new addendum text: B2 (A1.3 versus A1.1), S2 (the proposed gate), N1 (inventory versus A1.4), N2 (the JSON claim) | 2: B1 (BN-2 coverage incomplete), S1 (the brief's idempotency wording, BN-3) |
| A1 repair-1 confirmation (4) | B1, B2, S1, N1 | 3: B2, S1, N1 | 1: B1 |

**Observation:** of 15 findings raised after a repair or amendment, 10 were introduced by that new text itself. Amendments, rather than the original design, are the main source of new defects.

## Attribution by cause (operator classification of the findings above; not a reviewer judgement)

| Cause | Findings |
|---|---|
| Contradiction introduced by an amendment | R2 correctness B2; R2 craftsmanship E10; A1 B2, N1; A1r1 B2, N1 |
| Missing acceptance coverage | A1 B1, S2; A1r1 B1 |
| Specification ambiguity or overclaim | R2 correctness B6, B8; A1 S1, N2; A1r1 S1 (a factual error) |
| Architectural defect | R2 security B2 (configuration provenance, which led to the snapshot and rebuild design) |

## Time, sessions, invocations and cost

| Measure | Value | Source |
|---|---|---|
| Elapsed, first brief commit (`c54e13e`, 2026-12-28T23:44:46Z) → latest outcome (`4f2785b`, 2026-12-29T08:45:35Z) | 9 h 01 min | Commit timestamps. Brief preparation before the first commit is not measured. |
| of which, the gap between the A1 escalation (00:46:40Z) and the Z0 repair authority being recorded (08:41:12Z) | 7 h 55 min | Owner latency plus idle. They cannot be separated. |
| Operator-active windows | 23:44:46Z–00:46:40Z (1 h 02 min, interleaved with 009-R2 and 009d work) and 08:41:12Z–08:45:35Z (4 min) | Commit spans. These are upper bounds, not measured active time. |
| Reviewer wall time | 333 s in total: R1 84 s, R2 68 s, R3 76 s (three parallel sessions per round), A1 42 s, A1r1 63 s | Evidence `start.txt` |
| Implementation readiness | **Not reached** | — |
| Review sessions | 11 Codex: 9 brief (3 rounds × 3 dimensions) and 2 addendum confirmations. Claude Goldfish: 0. | Evidence store |
| Coding model invocations | 0 (the briefs and addendum are authored by the operator, Claude) | — |
| Reviewer tokens | 290,053 (Codex "tokens used", 11 sessions) | Evidence logs |
| Operator (Claude) tokens | **Not available.** Not reliably measured for this session. | — |
| Estimated cost | **Not estimated.** No reliable per-token price for the Codex sessions, and no operator token count. | — |
| Owner interventions for 009e | 5: (1) 12-28 items 7–8, preparing the brief; (2) 12-29 decisions, brief to review; (3) the round-3 extension; (4) the addendum with conditional implementation; (5) the A1 repair with publication. A 6th is now required. | `009e-approval-z0.md` |
| Escalations | 3: brief round 2, A1, A1 repair 1 | — |

## Research observations: sustainability

- **Specification convergence:**
  - The brief converged after two repairs (14 → 5 → 0 blocking), one of which needed an owner extension.
  - The pre-implementation addendum has not converged in two confirmations (2 → 2 blocking).
  - Each repair closed most of its targets but introduced new defects of similar count in its own new text.
- **Owner-intervention frequency:**
  - 5 interventions and 3 escalations before any production code, over about 9 h elapsed.
  - The owner's response latency (about 8 h at the last escalation) dominates elapsed time. Model wall time is under 6 min of review in total.
- **Economics:**
  - Review compute is small in tokens (about 290 k) and time.
  - The binding cost is owner attention per escalation, under a policy that escalates on any CHANGES with no repair budget.
  - With amendment-introduced defects as the main failure source, a strict CHANGES-stops rule plus single-shot amendments makes convergence depend on getting new text exactly right on the first attempt. Observed: 0 of 2 addendum attempts.
- **Interpretation limits:**
  - n = 1 increment, with one author (the operator) and one reviewer provider.
  - Reviewers were exposed to earlier findings.
  - The classification by cause is the operator's.
  - **No static verdict demonstrates runtime correctness.**

## Remediation experiment (reviewer-proposed text)

See RF-002 (`docs/research/RF-002-repair-induced-specification-regression.md`).
- **Verdict:** CHANGES. B2 and N1 resolved; S1's normative text correct; B1 incomplete.
- **New defects:** 1, in operator-authored text, against 3 in repair 1. Advisor-proposed text introduced 0.
- **Running totals:** 13 Codex sessions and 328,453 tokens; 6 owner interventions; 4 escalations.

## Owner-directed B1/S1 resolution

`aea8413` was confirmed with **CHANGES, 0 blocking**: one SHOULD-FIX (an overclaim carried from repair 1) and one NIT.
- 19,967 tokens.
- Running totals: 14 Codex sessions, 348,420 tokens, 7 owner interventions, 5 escalations.
- Blocking per addendum confirmation: 2 → 2 → 1 → 0.
- See RF-002 § 7.

## Implementation (2026-12-29)

| Measure | Value | Source |
|---|---|---|
| Assignment → last review complete | 09:08:31Z → 09:26:45Z, **18 min 14 s** | commits, evidence |
| Codex tests session | 09:08:52Z–09:14:45Z (5 min 53 s), 59,205 tokens, 61 tests | `codex-009e-impl-tests/` |
| Codex code session | 09:15:21Z–09:17:53Z (2 min 32 s), 57,696 tokens, 4 files (798 lines) | `codex-009e-impl-code/` |
| Operator gates | 0 findings | `gate-009e-code-r1/` |
| Claude Goldfish reviews (parallel) | correctness 6 min 24 s, security 4 min 58 s, craftsmanship 4 min 21 s | `goldfish-009e-code-r1/` |
| Review cost | USD 4.83 in total (1.80 + 1.46 + 1.57), as reported by the CLI's `total_cost_usd` | JSON output |
| Verdicts | **GO ×3 on the first pass**: 0 blocking, 6 should-fix, 14 nits | review records |
| Repair rounds used | 0 of 1 | — |
| Deterministic gate findings vs reviewer findings | Gate 0. Reviewers: 0 blocking. All 20 non-blocking findings are outside what the gate checks: type-checker narrowing, unchecked adapter replies, tuple naming, test coverage, docstrings. | — |

- **Observation:** after the expensive specification phase (four addendum confirmations and 7 owner interventions), implementation converged at first pass in about 18 minutes.
- This is consistent with RF-002's reading that the specification effort front-loaded the defects. It is one increment, and the static GO is **not** runtime correctness: no test has been executed.
- **Codex totals for 009e:** 15 review and advisory sessions (356,682 tokens) plus 2 implementation sessions (116,901 tokens), **473,583 tokens** in all.

## Security remediation R1 (2026-12-29)

**The first-pass record is preserved.** The original implementation's static acceptance stands as recorded at `85904b9`:
- GO ×3 on the first pass: correctness, security and craftsmanship;
- 0 blocking findings;
- **0 of 1 repair rounds used.**

R1 changes none of these verdicts. It is a separate, owner-prioritised increment.

| Measure | Value | Source |
|---|---|---|
| Authority recorded → last R1 review complete | 10:30:59Z → 10:42:42Z, **11 min 43 s** | commits, evidence |
| Codex tests session (E13, E14) | 10:33:57Z–10:36:07Z (2 min 10 s), 45,382 tokens, 10 test functions (parametrised) | `codex-009e-r1/` |
| Codex code session | 10:36:37Z–10:38:24Z (1 min 47 s), 55,263 tokens, `cycle.py` +14/−0 | `codex-009e-r1/` |
| Operator gates | 0 findings | `009e-r1-gates.md` |
| Claude Goldfish reviews (parallel) | correctness 2 min 31 s, security 2 min 50 s, craftsmanship 2 min 52 s | `goldfish-009e-r1/` |
| Review cost | USD 2.35 in total (0.79 + 0.80 + 0.76), as reported by the CLI | JSON output |
| Verdicts | **GO ×3**: 0 blocking, 0 should-fix, 11 nits (2 + 3 + 6) | review records |
| Repair rounds | none authorised, none needed | — |

**Codex totals for 009e:** 473,583 + 100,645 = **574,228 tokens**.

### Classification of 009e implementation work (Z0 item 5)

| Category | 009e items | Count |
|---|---|---|
| First-pass implementation acceptance | `b90b049` and `18370d7`: GO ×3 at `85904b9` | 1 acceptance, 0 repairs |
| Owner-prioritised security hardening | R1: security S1 (and correctness NIT-2, the same defect) and security S2. Non-blocking should-fix findings, prioritised by Z0 | 2 findings, one increment |
| Mandatory defect repairs | **None.** No blocking finding was raised against the implementation in round 1 or in R1 | 0 |
| Deferred craftsmanship obligations | DO-01–DO-04 (should-fix) and DO-05–DO-17 (round-1 nits), plus the R1 review nits DO-18–DO-28 (`009e-deferred-obligations.md`) | 4 + 13 + 11 |

### Static assurance versus demonstrated runtime correctness

Everything above is **static**: reading by independent reviewers, plus AST-only operator gates.
- **No test has been executed.** That covers all 61 E1–E12 tests and every parametrised E13/E14 case, so none has demonstrably passed or failed.
- **Hand traces are not runs.** The reviewers' traces of tests against code are evidence of design consistency, not of runtime behaviour.
- **RT-3 is not executably verified or independently admitted.**
- Runtime correctness can be demonstrated only by the executable verification at 0A.R, which is not authorised.
