# ADR 0009: bounded VM bring-up, and the disposition of V-01..V-07 round 2

Date: 2026-12-26. Decided by Z0. Status: in force. Supplements ADR 0007 and 0008. It answers `docs/verification/escalation-2026-12-26.md`.

**Context.**
- The VM procedure (`docs/reviews/vm-procedure-round2-codex.md`) and V-01..V-07 (`docs/reviews/008-vobligations-round2-codex.md`) each reached their second CHANGES verdict.

**Decisions.**
1. **Bring-up authorised, and bounded.** It runs at most **five iterations or seven days**, whichever comes first. It is uncredited: it earns **no 0A.R acceptance credit** and closes no V obligation.
2. **Preserved.** The blocked VM procedure, its scripts and its exhausted review budget are kept unchanged as the record.
3. **Simplified critical path.**
   - First, a minimal, functioning Ubuntu VM, made by standard Hyper-V provisioning under Z0's control.
   - Its isolation and clean baseline are verified before any comprehensive lifecycle automation.
   - Evidence comes from Z0's console observations and bounded rehearsals.
4. **Workstation-side scripts held back.** The privileged workstation-side evidence ingestion scripts (`docs/verification/vm/evidence.py`, `make_input.py`) are **not executed** until their security-critical findings have been verified independently.
5. **Nothing enters the unqualified VM:** no candidate code, no runner implementation, no hidden tests and no credentials.
6. **Approval before credit.** The final, reviewed and empirically demonstrated procedure needs independent approval before credited red/green runs begin.
7. **V-01..V-07.**
   - The qualified state is removed. So are the circular dependencies.
   - Mechanism closure is separated from the evidence of individual runs.
   - Codex's VR2 required corrections are adopted, with traceability preserved.
   - A bounded confirmation checks that the integrated specification implements those corrections without weakening any acceptance condition. It is not a design review and not a repair round.
8. **Unchanged.**
   - 008a–c stay blocked until their applicable prerequisites are met.
   - All findings and execution outcomes are preserved.
   - Z0 completes the F1 persistence verification.
   - PRs #8 to #10 stay unmerged.
9. **Priority:** empirical execution and smaller working components, not further extensive automation or architecture specification.
