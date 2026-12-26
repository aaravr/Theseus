---
status: proposed
coder: claude
reviewer: codex
round: 0
parent: 008 (blocked)
---
# 008b · Verification test integrity (0A.R, component B)

Authority: ADR 0006. Specification: `008-isolation-boundary.md` §1–§9, unchanged. Findings, cycles and execution environment: `008-decomposition.md`.

**Goal.** Make every adversarial and integration test non-vacuous: its denial, positive control and reversal observe the same mechanism, and a probe counts only after a clean, complete run.

**Scope.** Exactly the rows marked B in the findings map, plus regressions found while doing them. Nothing else: no new architecture, no deferred gates, no scheduling.

**Method.** Small test-driven cycles of at most three rows each. Failing tests first. Z0 records red, then green, from the same sealed baseline (ADR 0007). Component C's production denials run on the workstation, and its reversals only in replicas. Codex reviews each cycle read-only.

**Done when.** Every B row is RESOLVED by Codex's review and green by Z0's run, or explicitly disposed of by Z0. Then 0A.R still needs the combined acceptance run across A, B and C.

**Repair limit** (ADR 0007): two CHANGES rounds for this component across all its cycles, then `blocked` and escalation to Z0. Mini-cycles get no extra budget. This is separate from the parent's exhausted budget.
