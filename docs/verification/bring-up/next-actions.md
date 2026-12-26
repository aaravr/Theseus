# Handoff: state and next actions (written 2026-12-26, before a WSL restart)

Everything referenced here is committed and pushed. It is in draft PRs #8 (`feature/008-boundary-runner`), #9 (`feature/008-verification-obligations`, stacked on #8) and #10 (`feature/craftsmanship-contract`). **All three stay unmerged.**

## State

| Item | State | Record |
|---|---|---|
| VM procedure (scripted) | **Blocked**, with both review rounds used. Kept unchanged as the record | `docs/verification/vm-procedure.md`, `docs/reviews/vm-procedure-round{1,2}-codex.md` |
| Bring-up | Authorised, uncredited: at most 5 iterations or 7 days from 2026-12-26 (ADR 0009). **Iteration 1 is waiting on Z0's observations** | `iteration-1.md` |
| V-01..V-07 | Disposition applied and **CONFIRMED** by Codex. Every V obligation is still **open**: no mechanism evidence exists yet | `008-decomposition.md` §8, `docs/reviews/008-vobligations-confirmation-codex.md` |
| 008a–c | **Blocked**. 008a moves to `todo` only once its prerequisites are met. 008b and 008c stay dependency-blocked | `docs/increments/008*.md` |
| F1 (root OpenClaw) | Stopped by Z0. Z0 is completing the disabled-state and post-reboot absence check | `docs/verification/f1-openclaw-2026-12-26.md`, Correction 2 |
| Craftsmanship contract | Parked until Phase 1. Don't reopen it | ADR 0008 |

## Standing constraints (ADR 0006–0009)
- No agent runs repository code until 0A.R passes. Reviews are read-only (`codex exec -s read-only`).
- `docs/verification/vm/evidence.py` and `make_input.py` are **not** executed until their security findings are independently verified.
- Nothing from the candidate, the runner, the hidden tests or any credentials goes into the bring-up VM.
- Bring-up earns no credit. The final, empirically demonstrated procedure needs independent approval before credited red/green runs.
- Never put `Reviewed-By` on a CHANGES commit. Codex logs and prompts go to `~/theseus-evidence/codex-logs/` and are added to `SHA256SUMS`, append-only.
- Priority: empirical execution and small working components, not more specification.

## Exact next actions
1. **Z0** runs `iteration-1.md` sections A–E and sends back A1–A3, B1, C1–C2, D1, and H1–H9 and G1–G14 for both `child-a` and `child-b`.
2. **Claude** records them verbatim in `iteration-1-observations.md` (observer: Z0). It then compares E-a with E-b, and lists each difference or unexpected value as a finding (likely G4/G5 a DNS stub, G7 Hyper-V utility drivers, C2 installer packages).
3. **Z0** decides each finding: mask, ban, or accept with a reason. **Claude** writes `iteration-2.md`, as small as possible.
4. Repeat until the exit criteria in `iteration-1.md` are met, or the bound is reached. Then: a bounded rehearsal with a reviewed probe, minimal automation, an independent review of the demonstrated procedure, then 008a to `todo`, then the first red/green cycle (for example A-04).
5. **F1:** when Z0 sends the outputs, append them to the F1 record. F1 closes when the unit is disabled and post-reboot absence is recorded.
