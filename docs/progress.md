# Progress index

References only. The records they point to are authoritative.

| Item | State | Records |
|---|---|---|
| Incident 2026-12-25 (gate escape) | Open until 0A.R passes and PRs #1 to #4 and 007 are revalidated | `docs/incidents/2026-12-25-gate-escape.md` |
| 008 · 0A.R isolation boundary | **Blocked** at the repair limit; continued as 008a, 008b and 008c (ADR 0006) | `docs/increments/008-isolation-boundary.md`, `docs/reviews/008-*`, `drafts/assurance/` |
| 008a · runner core | Scope approved by Z0. Brief review round 2: CHANGES; **blocked** at the repair limit, awaiting Z0 | `docs/increments/008a-runner-core.md`, `008-decomposition.md` |
| 008b · test integrity | Scope approved by Z0. Brief review as 008a | `docs/increments/008b-test-integrity.md` |
| 008c · WSL2 acceptance | Scope approved by Z0. Brief review as 008a | `docs/increments/008c-wsl-acceptance.md` |
| Sealed verification environments | Approved (ADR 0007). Hyper-V VM procedure drafted, unreviewed; waits for Z0 to confirm Hyper-V after restart | `008-decomposition.md`, `docs/verification/vm-procedure.md` |
| F1: root OpenClaw gateway | Open. Blocks reliance on receipts | `docs/reviews/008-prerequisites-claude.md` |
| PRs #1 to #4 and 007 | Unmerged, pending revalidation | `docs/execution-invariants.md` §3 |
| Phase 1 craftsmanship contract | Draft, on its own branch | `feature/craftsmanship-contract`: `docs/craftsmanship-contract.md` |

Decisions: `docs/decisions/`. Research notes: `docs/research/observations.md`.
