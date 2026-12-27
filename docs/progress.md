# Progress index

References only. The records they point to are authoritative.

| Item | State | Records |
|---|---|---|
| Incident 2026-12-25 (gate escape) | Open until 0A.R passes and PRs #1 to #4 and 007 are revalidated | `docs/incidents/2026-12-25-gate-escape.md` |
| 008 · 0A.R isolation boundary | **Blocked** at the repair limit; continued as 008a, 008b and 008c (ADR 0006) | `docs/increments/008-isolation-boundary.md`, `docs/reviews/008-*`, `drafts/assurance/` |
| 008a · runner core | Scope approved by Z0. Brief review round 2: CHANGES; **blocked** at the repair limit. Z0 disposition: findings became V-01 to V-07 (ADR 0008). V review round 2: CHANGES at the repair limit. Z0's disposition applied (ADR 0009); bounded Codex confirmation: CONFIRMED. V obligations themselves remain open until their mechanism evidence exists. Moves to todo only once its prerequisites are reviewed GO | `docs/increments/008a-runner-core.md`, `008-decomposition.md` |
| 008b · test integrity | Scope approved by Z0. Brief review as 008a | `docs/increments/008b-test-integrity.md` |
| 008c · WSL2 acceptance | Scope approved by Z0. Brief review as 008a | `docs/increments/008c-wsl-acceptance.md` |
| Sealed verification environments | Approved (ADR 0007). Hyper-V confirmed Enabled and vmms Running by Z0 (ADR 0008). VM procedure review round 2: CHANGES (12 blocking), **blocked** at the repair limit. Escalated; Z0 authorised a bounded, uncredited bring-up (ADR 0009). Iteration 1 (manual minimal VM): `docs/verification/bring-up/iteration-1.md`; reported done 2026-12-27, relayed record only, verbatim report pending. Iteration 2 planned (observation only). VSOCK proposal **blocked** at the review limit (2× CHANGES), escalated to Z0 | `008-decomposition.md`, `docs/verification/vm-procedure.md`, `docs/reviews/vm-procedure-round{1,2}-codex.md`, `docs/verification/escalation-2026-12-26.md` |
| F1: root OpenClaw gateway | **Closed** 2026-12-27: unit disabled in root's user manager (Z0, as root) and absent 11 min after a further reboot. Root lingering kept (Z0). Root Podman units noted under W4 | `docs/reviews/008-prerequisites-claude.md`, `docs/verification/f1-openclaw-2026-12-26.md` (Closure) |
| PRs #1 to #4 and 007 | Unmerged, pending revalidation | `docs/execution-invariants.md` §3 |
| Phase 1 craftsmanship contract | Parked until Phase 1 (ADR 0008); draft and findings preserved, on its own branch | `feature/craftsmanship-contract`: `docs/craftsmanship-contract.md` |

Decisions: `docs/decisions/`. Research notes: `docs/research/observations.md`.
