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

## Update 2026-12-27 (append-only; the sections above stay as written)

- **Reconciled.** The repository matches this handoff: the branch is at `5ebc0e5`, the same as origin; the tree is clean; PRs #8, #9 and #10 are draft and unmerged; 008a–c are blocked; all 23 evidence hashes are OK.
- **F1 is CLOSED.** The unit is disabled, and it was absent 11 minutes after a further reboot. See the Closure section in `docs/verification/f1-openclaw-2026-12-26.md`. Action 5 is done. Root lingering stays (Z0).
- **W4 note.** Root's user manager enables `podman.service` and `podman.socket`. They are recorded as an addendum in `docs/reviews/008-prerequisites-claude.md`. No isolation failure is shown, and no remediation increment is opened. The socket's `ListenStream` inventory is INCOMPLETE until it is read as root (C-10).
- **Next.** Action 1: Z0 runs `iteration-1.md` step by step, guided by Claude. No new coding or review cycle is authorised. Every containment rule and repair limit is unchanged.

## Update 2026-12-27 afternoon (append-only)

- **Iteration 1** was reported done by Z0. The relayed summary (mailbox event 16) is recorded in `iteration-1-observations.md`, together with D1, its provenance, and the console-assistance deviation Z0 accepted. **Z0's verbatim report is still needed** (§4 of that file).
- **Iteration 2** (`iteration-2.md`): one disposable child of the unchanged parent, observation only, with each finding's decision rule agreed in advance. Waiting on Z0 to run it.
- **VSOCK proposal:** Codex round 1 CHANGES (5 blocking); revised; round 2 CHANGES (3 blocking, all about procedure mechanics: B6 the stop rule, B7 registry ownership, B8 ownership of what clean-up removes). **Blocked at the review limit; escalated to Z0.** Nothing has been executed. Key conclusion from both rounds: the probe can demonstrate exposure, but it can never establish isolation.
- Containment rules and repair budgets are unchanged. No reseal, purge, removal or driver ban has been made.
- **Z0 decision, 2026-12-27:** option (a). I1-F1 is kept as an explicitly open VSOCK risk; no round 3; the probe is not executed. Iteration 2 proceeds as written: one disposable child, one session, and installation, provisioning and iteration 1 are not repeated. After it, only the remediation that is needed is recommended, and any justified changes are made in a **single** reseal. Coordination with Codot goes through the mailbox, without duplicate analyses.
- **2026-12-28:** the seven commits were pushed (5ebc0e5..2342c66) and PR #9's description was updated (still a draft). **Iteration 2 is done** (Z0): it is recorded verbatim in `iteration-2-observations.md`, with no evidence missing. Section E gives: accept I1-F4; purge 3 packages (I1-F2); remove the empty `.ssh` directories (I1-F3); I1-F1 stays open. **`reseal-proposal.md` is waiting for Z0's approval**; nothing has been executed.

## Update 2026-12-28 evening (append-only)

- **Iteration 3 is done** (mailbox events 60–69): purge, seal (D2 `4414748E…58E05E63`), two restores and cleanup. D1 is unchanged. It's recorded in `iteration-3-observations.md`, which includes the exit assessment in §10.
- Criteria 1–2 are met for D2. Criterion 3 waits on Z0's decision on I3-F1, I3-F2 and I3-F3. I1-F1 stays OPEN.
- Next: Z0 decides; then, if Z0 approves, a brief for the bounded rehearsal and its probe, with a read-only Codex review. The commits are local; pushing them needs Z0.
- **Z0, 2026-12-28 (verbatim in `iteration-3-observations.md` §12):** I3-F1, I3-F2 and I3-F3 are accepted, so criterion 3 is satisfied, and I1-F1 stays OPEN. One criterion-4 brief is authorised, with a read-only Codex review. Nothing is executed until the brief gets a GO and Z0 separately approves execution. The push of the outstanding commits is authorised; nothing is merged.
- **Criterion 4 brief: BLOCKED at the review limit (2026-12-28).** Codex round 1 CHANGES (B1–B3); revision 2; round 2 CHANGES. Round 2 resolved B3, S1–S4, N1 and N2, and partly resolved B1 and B2. Three findings, all new, remain blocking, and all concern the host PowerShell mechanics: B4, no single execution boundary for a pasted block; B5, `P-CHILD` doesn't establish ownership of a child disk, and C detaches before checking the parent; B6, the cleanup initialisation omits `Need`. Codex judged the probe's counts and exit statuses correct, and the scope right. Escalated to Z0. Nothing has been executed.

## Z0's decision on the blocked criterion-4 brief (2026-12-28; verbatim)

```text
Do not run a third repair round and do not execute the blocked criterion‑4 brief. Push the five local commits through 349c025 to the existing feature branch, without merging. Preserve the blocked brief and both Codex reviews. Record criterion 4 as unresolved and prepare, only after this is recorded, a proposal for a minimal replacement rehearsal focused on the smallest fail-closed procedure. No new VM work, VSOCK probe, clearance or V-closure.
```

- **Criterion 4 is UNRESOLVED.** `criterion-4-brief.md` stays `status: blocked` and is kept unchanged as the record, together with `docs/reviews/criterion-4-brief-round{1,2}-codex.md`. It is never executed. There is no round 3.
- **Pushed:** a127e84..349c025. That is four commits, because a127e84 was already pushed earlier. Nothing is merged.
- **Next:** a proposal for a minimal replacement rehearsal (`rehearsal-min-proposal.md`), written only after this record. It needs Z0's decision before any review or execution.
- No new VM work, no VSOCK probe (I1-F1 OPEN), no clearance and no V closure.

## Z0's decision on the minimal rehearsal proposal (2026-12-28; verbatim)

```text
Adopt the minimal rehearsal proposal. Request one narrowly scoped, read-only Codex review limited to the listed safety and acceptance conditions. No repair round is authorised. Keep criterion 4 unresolved until the review and a separate execution approval both pass. Push commits a95c327 and 10860a8 to the existing feature branch, without merging. Do not perform VM work, VSOCK probing, clearance or V-closure.
```

- `rehearsal-min-proposal.md` is **adopted** as the replacement for criterion 4.
- **One** read-only Codex review, with no repair round. A CHANGES verdict leaves the proposal unrepaired and goes to Z0.
- Criterion 4 stays **UNRESOLVED** until both the review and a separate execution approval pass.
- Pushed: 349c025..10860a8, not merged.
- **Minimal rehearsal: the single Codex review is CHANGES (2026-12-28).** It's in `docs/reviews/rehearsal-min-round1-codex.md`. MET: S-d (parents never written) and A-b (valid negative control). NOT MET: S-a, S-b, S-c, S-e, S-f, A-a and A-c. Blocking:
  - B1: compound host commands, and no read-only check after H11 and H12;
  - B2: FC could act on a VM or attachment that existed before the rehearsal;
  - B3: FC can recurse or retry, with no terminal states;
  - B4: if G1 or G2 unexpectedly succeeded, they would print protected contents.
  
  The proposal is left **unrepaired**, as no repair round is authorised. Criterion 4 stays **UNRESOLVED**. Escalated to Z0.

## Final (2026-12-28)

**The bring-up is closed by Z0's option (b).** See `final-status.md`. Criteria 1–3 are met; criterion 4 is UNRESOLVED and was not executed. Codex's CHANGES findings on `rehearsal-min-proposal.md` are the final status. I1-F1 is OPEN. There is no clearance and no V closure. Pushed: 10860a8..ba335e1, not merged.
