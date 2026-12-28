# Review metrics · 009-R2 targeted remediation

Per-review data collected for research (Z0, 2026-12-28). There are three items, each with a cross-provider reviewer. n = 1 per item. The definitions are as in `review-metrics-009b.md`.

| Item | Review | Verdict | Size | Latency | Blocking / should-fix / nit |
|---|---|---|---|---|---|
| R2-A (Claude coded) | R1 correctness (Codex) | GO | 12,902 tokens | ~31 s parallel | 0 / 0 / 0 |
| R2-A | R1 security (Codex) | GO | 11,022 tokens | ~31 s | 0 / 0 / 0 |
| R2-A | R1 craftsmanship (Codex) | GO | 14,197 tokens | ~31 s | 0 / 0 / 0 |
| R2-B (Codex coded, 43,107 tokens) | R1 correctness (Claude) | GO | USD 0.923 | 177 s | 0 / 0 / 2 |
| R2-B | R1 security (Claude) | GO | USD 0.563 | 94 s | 0 / 0 / 2 |
| R2-B | R1 craftsmanship (Claude) | GO | USD 0.805 | 162 s | 0 / **1** / 4 |
| R2-C (Codex coded, 30,968 tokens) | R1 correctness (Claude) | **CHANGES** | USD 0.380 | 66 s | **1** / 0 / 2 |
| R2-C | R1 craftsmanship (Claude) | **CHANGES** | USD 0.371 | 63 s | **1** / 0 / 2 |
| R2-C repair 1 (Codex, 23,604 tokens, 60 s) | R2 correctness (Claude) | GO | USD 0.532 | 79 s | 0 / 0 / 2 |
| R2-C | R2 craftsmanship (Claude) | GO | USD 0.330 | 42 s | 0 / 0 / 2 |

The two providers report cost differently: Codex gives tokens, Claude gives USD. Their sizes are not directly comparable.

## Observations

- **Operator gate before review.** For R2-C, a docstring-stripped AST comparison caught the defect before any reviewer saw it. A "docstrings-only" coding task had deleted a function parameter while its body and caller still used it. Both reviewers then found it independently, as B1.
  - **Caveat:** the commit subject stated the gate failure, so the reviews were not blind to it. This is not evidence of reviewer recall.
  - A mechanical scope gate is cheap. It is worth keeping for every "no behaviour change" item.
- **R2-B craftsmanship S1** found a maintainability risk: positional construction duplicates the field order. Correctness and security did not raise it. It is recorded as CO-4.
- **False positives:** none observed.
- **Operational failures:** none. Every Codex session ran with stdin closed, which follows the OF-001 remedy.
- **Elapsed time:** from the approval commit `f73d540` (about 23:35Z) to the acceptance commit `3b27c32` (about 23:56Z), roughly 21 minutes for all three items, including one repair.
- **Human interventions:** none after Z0's approval.
