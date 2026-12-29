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

**Not started.** Its authorisation was conditional on addendum GO, and that condition failed. Implementation and review durations: none.
