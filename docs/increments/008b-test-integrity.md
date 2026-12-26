---
status: blocked
coder: claude
reviewer: codex
round: 0
parent: 008 (blocked)
---
# 008b · Verification test integrity (0A.R, component B)

Authority: ADR 0006. Specification: `008-isolation-boundary.md` §1–§9, unchanged. Findings, cycles and execution environment: `008-decomposition.md`.

**Goal.** Make every adversarial and integration test non-vacuous: its denial, positive control and reversal observe the same mechanism, and a probe counts only after a clean, complete run.

**Scope.** Exactly obligations B-xx in `008-decomposition.md` §6, plus new IDs found while doing them, under the verification obligations V-01 to V-07 in §8 that gate them (ADR 0008). Nothing else: no new architecture, no deferred gates, no scheduling.

**Method.** Cycles of at most three obligations, as `008-decomposition.md` §5 describes: tests reviewed before red, the smallest fix, a fix review, green. Each obligation's method (RG, DF, SN, WS, RC, ST) and environment are in §2–§3. Component C's WS steps run on the workstation. Every weakened control runs only in replicas inside the sealed VM.

**Done when.** Every B-xx obligation is closed under §7, and Codex's component GO confirms it. Then 0A.R still needs the combined acceptance run across A, B and C.

**Repair limit** (ADR 0007): two CHANGES rounds for this component across all its cycles, then `blocked` and escalation to Z0. Mini-cycles get no extra budget. This is separate from the parent's exhausted budget.
