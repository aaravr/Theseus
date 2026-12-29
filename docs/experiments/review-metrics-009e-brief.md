# Review metrics · 009e brief

The 009e brief was authored by Claude and reviewed by Codex in fresh read-only Goldfish sessions. This is n = 1. Round 3 ran under an **owner-authorised review-budget extension** and is recorded separately below, as Z0 required.

## Within the standard bounded policy (rounds 1–2; one repair)

| Round | Brief | Dimension | Verdict | Tokens | Blocking / should-fix / nit |
|---|---|---|---|---|---|
| 1 | `88ce0a0` | correctness | CHANGES | 23,671 | 7 / 4 / 2 |
| 1 | `88ce0a0` | security | CHANGES | 19,555 | 3 / 4 / 1 |
| 1 | `88ce0a0` | craftsmanship | CHANGES | 19,424 | 4 / 3 / 2 |
| 2 | `bfdf73e` | correctness | CHANGES | 27,578 | 3 / 2 / 0 |
| 2 | `bfdf73e` | security | CHANGES | 24,921 | 1 / 4 / 0 |
| 2 | `bfdf73e` | craftsmanship | CHANGES | 22,484 | 1 / 2 / 0 |

**Outcome:** the policy was exhausted, and the brief was escalated to Z0 (`5785b60`).

## Extension round (round 3; Z0-authorised, not a precedent)

| Round | Brief | Dimension | Verdict | Tokens | Blocking / should-fix / nit |
|---|---|---|---|---|---|
| 3 | `df40fd1` | correctness | GO | 36,211 | 0 / 1 / 1 |
| 3 | `df40fd1` | security | GO | 28,178 | 0 / 1 (deferred B3) / 2 |
| 3 | `df40fd1` | craftsmanship | GO | 25,606 | 0 / 0 / 2 |

## Observations

- **Exposure.**
  - The round-1 reviewers saw no prior findings.
  - The round-2 and round-3 reviewers were deliberately given the previous round's findings, so that they could judge resolution.
  - The round-1 input contained an operator error: the cited items 7–8 were missing from the supplied record. Two reviewers raised it.
- **Recurrent themes across rounds:**
  - ownership and fencing, which the reviewers took from "lease identity" in round 1 to "unfenced read" in round 2;
  - lease lifecycle;
  - configuration provenance.

  Each repair fixed the named defect and exposed a deeper assumption. Concurrency and trust-boundary arguments in briefs are where the bounded policy was not enough here.
- **False positives:** none were identified by the operator. The findings were not filtered.
- **Operational failures:** none. Every session ran with stdin closed.
- **Human interventions:** Z0's decision at escalation and Z0's extension.
