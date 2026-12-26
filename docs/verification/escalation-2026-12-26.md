# Escalation to Z0: VM procedure and V-01..V-07 at their repair limits (2026-12-26)

Written by claude, the coder. This is a request for decisions, not a decision. Z0 asked for this escalation if the VM procedure exhausted its repair budget: "the specific outstanding blockers and the smallest safe experimental path forward".

## 1. Where things stand

| Item | State | Records |
|---|---|---|
| VM procedure | Round 2 CHANGES, **blocked**. 12 blocking findings. All nine round-1 blockers are PARTLY RESOLVED | `docs/reviews/vm-procedure-round{1,2}-codex.md` |
| V-01..V-07 | Round 2 CHANGES, **blocked**. 3 blocking findings and 1 should-fix. DR2 B1, B2, B4, B6 and B7 are FAITHFUL | `docs/reviews/008-vobligations-round{1,2}-codex.md` |
| 008a–c | `blocked`, waiting on both | `docs/increments/008*.md` |
| F1 | Service stopped by Z0. No process and no listener (23:16Z). Disabled state and post-reboot absence still to record | `docs/verification/f1-openclaw-2026-12-26.md` |

Nothing has been executed. No VM exists. No credit has been claimed.

## 2. VM procedure: the 12 outstanding blockers, by kind

**A. The procedure cannot run as written.** Only execution, or a parser, reliably catches these.

| # | Defect | Effect |
|---|---|---|
| 1 | `"PREPARED $Run: ..."` is a PowerShell parse error | No action of `vmhost.ps1` runs at all |
| 2 | The DVD drive and the output disk both claim SCSI 0:1. Hand-made children use the checkpoint extension `.avhdx` | `Prepare` fails at the first seal boot |
| 3 | Directories are used before they are created. `loginctl enable-linger` is given two users. Pipelines with `|| true` hide errors. Extraction failures are unchecked | Bootstrap fails, or succeeds on bad inputs |
| 6 | The bundle advertises only `refs/theseus-run/<id>`, which a plain clone doesn't fetch | Every run fails at `materialise` |

**B. False-success paths.** These are security-relevant and must be fixed regardless of the path chosen.

| # | Defect | Most serious consequence |
|---|---|---|
| 10 | `NAME_RE` accepts `.` and `..`, so ingestion can **write outside the run directory as WSL root on the workstation** | A guest-controlled archive could write to the workstation. This must be fixed before anything is ingested |
| 7 | `accept-seal` accepts the same boot label twice. `Check` omits the ISO-contents and read-only checks | A seal accepted after one boot |
| 5 | Some inspection errors still count as absence: `/proc/*/environ`, the token walk, held packages, privilege only by group name, a golden inventory with images for one user only | A false seal pass |
| 9 | Cleanup misses mapped and non-dumpable processes. The evidence directory can be swapped. Write counts are unchecked | Substituted or incomplete evidence |
| 11 | No tests-tree ID. A launch failure can't be told apart from the subject's exit. JUnit is optional, and nodes aren't pytest IDs | A "complete" record that proves nothing |
| 12 | Failures before a run directory exists go unrecorded. A failed seal can't be retried without overwriting | Lost attempts, and a dead end after one failure |

**C. Reproducibility can't be judged statically.** That is #4: settling order, user sockets, home contents, mount options, container state, kernel built-ins. Two boots may or may not match. Only two real boots show it.

**What this shows.** Both rounds found new defects that exist only when the code runs: a parse error, slot allocation, argument counts, Git ref advertisement. Static review is good at the false-success class (B) and poor at the executability class (A, C). Another static-only round would probably find more of class A.

## 3. Recommended path: a bounded, uncredited procedure bring-up

1. **The problem.** The procedure must be both secure and executable. Two static review rounds improved security but couldn't show executability, and the budget is spent.
2. **The concept.** A procedure has two separate properties:
   - **soundness:** no false OK. A careful reading can establish this.
   - **executability:** it actually runs. Only an execution oracle can establish this.

   Containment forbids *agents* running repository code. It doesn't forbid Z0 running reviewed *procedure* scripts in a disposable, network-less VM that holds no candidate code and no credentials.
3. **Why the current approach is insufficient.** Each static round traded known defects for new ones of class A. Codex said so itself: "Static inspection does not establish that they will [match]" (round 2, B4).
4. **A failure scenario.** A third static round passes. Z0 then finds on day one that a cmdlet behaves differently, and the procedure is blocked again with no budget left. Worse, a script that passed static review falsely accepts a seal, because nobody saw it run.
5. **Options.**
   - **(a)** DZ: accept the procedure with known defects. Rejected: class B includes a WSL-root write escape.
   - **(b)** A third static repair round. Slow, and unlikely to converge for classes A and C.
   - **(c) A bounded, uncredited bring-up**, described below. Recommended.
   - **(d)** Drop the scripts for a manual checklist. Simpler, but every check goes back to fallible manual reading, which round 1 criticised.
   - **(e)** A separate physical machine. It doesn't remove the need for a working procedure, and costs hardware.
6. **Recommendation: (c), within these bounds.**
   1. **Fix first, then run.** Claude fixes all 12 blockers in one *bring-up draft* commit. This is labelled experimental and is not a review round. Class B is fixed in full before any execution, and #10 before anything is ingested. Z0 reads the diff of `evidence.py` and `make_input.py` before installing them, because they run as root on the workstation.
   2. **What runs.** Z0 runs only the procedure: Preflight, Create, install, provisioning, sealing, the two seal boots, and rehearsals R1–R6 with the rehearsal probe. **No runner, candidate or 008 test code enters the VM.** The VM has a network only during provisioning, and holds no credentials.
   3. **Recording.** Every console and PowerShell transcript is kept append-only, under `docs/verification/bring-up/` with hashes in the evidence store.
   4. **Fixing.** Each defect found is logged. Claude fixes it in a new commit (`Coded-By: claude`), and bring-up resumes from a fresh run ID. Nothing is overwritten.
   5. **Bound.** At most 5 fix iterations, or 7 days, whichever comes first. Then stop and report, whatever the state.
   6. **No credit.** Bring-up earns no credit and qualifies no V obligation.
   7. **Exit.** `base` is accepted from two distinct boots, and R1–R6 match the expectations written before each run.
7. **How it is verified independently.**
   - The procedure at the exit commit, together with the bring-up transcripts, goes to Codex for one fresh review. Z0 sets the budget, for example two rounds.
   - Only a GO there makes the procedure usable for credit (V-01 qualification).
   - Codex now reviews soundness against evidence that it executes, instead of guessing at executability.
8. **References.** `docs/reviews/vm-procedure-round2-codex.md` (B1–B12, Disposition), ADR 0006 (containment), ADR 0007 §1–3, ADR 0008 §1.

## 4. V-01..V-07: the 3 outstanding blockers and a proposed disposition

1. **Credit opens too early, and the order is circular.** "Qualified for a component" grants credit while the V obligation is still open. V-02, V-04 and V-05 need the combined run's records to close, but §1 needs them closed before that run.
2. **The DF comparison rules out genuine clean-copy defects.** B-16 and B-18 fail on correct code. The method lists for B-17, A-13 and A-14 disagree.
3. **A synthetic-logic correction can close without a fix review** or a rerun of the frozen failing case. Supplementary stages (C-15 WS, B-20 ST) don't count toward readiness. §5 and §8 disagree about what component GO does.

**Proposed disposition (Z0's call; no third repair round):**
- **(i) For blocker 1:** remove the "qualified" state. Credit for a destination waits until every gating V obligation is **closed**. V obligations close on mechanism evidence: the procedure GO, Z0's seal and rehearsal records, and the SN rejection pairs. Each run's own records remain mandatory for that run's credit, never for V closure. That removes the cycle.
- **(ii) For blockers 2 and 3:** adopt Codex's "Required change" text for each, verbatim, as binding.
- **(iii) One bounded check:** Codex confirms only that (i) and (ii) were transcribed faithfully. It is not a design review.

V-01 can't close before the VM procedure gets its GO in any case, so this doesn't slow the critical path.

## 5. The path to the first controlled red/green cycle

1. Z0's decisions (§6).
2. The bring-up draft, with class B fixed. Z0 reads the root-side scripts.
3. Bring-up runs to its exit (§3).
4. Codex's fresh review of the executed procedure. GO.
5. The V disposition is applied and confirmed (§4).
6. 008a moves to `todo`.
7. The first 008a cycle, for example A-04's deadline (RG): test review, red in the VM, fix, fix review, green.

That is the first credited red/green.

## 6. Decisions needed from Z0

1. The VM procedure path: (c) bring-up with its bounds, or another option from §3.5.
2. The V-01..V-07 disposition: (i)–(iii), or another.
3. F1: the root-only outputs, then `wsl --shutdown` and the post-reboot absence check.
EOF
