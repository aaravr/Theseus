# Theseus implementation roadmap

Status: DRAFT, for independent review and then human approval. Every step is one increment: a brief, a coder, a reviewer from a different provider, verification, and a pull request. Keep each step minimal (YAGNI). Phases 0A and 0B build the bootstrap harness, not the Theseus framework. They must not grow into a second framework.

## Phase 0A: protected assurance foundation

Goal: the controls in `execution-invariants.md` section 1 are in force and proven non-vacuous.

| Step | What | Reuses |
|---|---|---|
| 0A.1 | Validate PRs #1 to #4 against the approved invariants (exit procedure, step 4). Fix the findings. | Existing reviews and tests |
| 0A.R | **Security remediation, brought forward from 0A.2–0A.4** (incident `docs/incidents/2026-12-25-gate-escape.md`). The minimum permanent isolation boundary, in `theseus-assurance`: exact-SHA source export from a Z1-owned mirror; a disposable offline container (Z2a) with no git metadata, host home, credentials, network or privileged host interfaces; gates run from approved policy, never the candidate's `Makefile`; receipts written by the runner from the exit statuses it observed; adversarial tests with positive controls and removal runs. Until it passes, all candidate gate execution outside it is suspended. Then PRs #1 to #4 and 007 are revalidated through it. | The 007 test cases as adversarial fixtures; `tools/scan.py` as a policy gate |
| 0A.2 | The rest of the extraction, onto the 0A.R runner: bundle import and the publishing logic. Mark the copies in `Theseus` as advisory. | `theseus/coordinator.py`, `tools/publish.sh` |
| 0A.3 | Per-provider OS users (`theseus-codex`, `theseus-claude`, `theseus-gemini`, `theseus-qwen`), each holding only its own session, with per-user egress rules. The Z2b acceptance container. (0A.R already delivers `theseus-launcher`, Z2a and the runtime.) | — |
| 0A.4 | A minimal trusted runner, invoked manually, which evolves into the automatic launcher in 0B. It extends the 0A.R runner, not a second one. It is one bounded path inside Z1: launch a worker, capture its provenance and verdict, run and observe the gates, compare the trees, store bound evidence, publish the check. 0B schedules this same path; it does not build a second one. | The 003 exact-SHA re-test; the queue, cooldown and invocation code in `theseus/coordinator.py` (the import source is the per-run git bundle; authorship comes from launch records, not brief edits) |
| 0A.5 | Z0 creates the Assurance and Publisher Apps (least privilege) and a replica repository, then sets branch protection. Z1 reads the settings back and detects drift. | — |
| 0A.6 | Approval tags signed by Z0, `allowed_signers`, the protected-path refusal and exception expiry. | The 004 provenance rules |
| 0A.7 | The Z2b acceptance driver, and the first hidden suite: Theseus's own CLI, through the black-box pipe. | — |
| 0A.8 | Denial, positive-control and removal runs for each Phase 0A invariant, then the exit report and Z0's signed tag. | — |

## Live provider roster

Claude, Codex and Gemini are the initial live providers, each subject to available access. Local Qwen stays optional. A provider without access is disabled, never faked: the launcher pauses rather than substitute a simulated provider in an operational run.

## Phase 0B: operational independence

Goal: Claude Code is no longer the mandatory entry point. A deterministic launcher on the WSL2/RTX 4090 workstation runs the whole cycle. Claude, Codex, Gemini and optionally Qwen are interchangeable workers.

| Step | What | Reuses |
|---|---|---|
| 0B.1 | **Precondition: defect D11 (`docs/defects/D11-pid-reuse.md`) is fixed and verified.** The launcher: the 0A.4 path, scheduled by one systemd timer under `theseus-launcher`. Durable task state in SQLite: brief, status, coder, reviewer, counters, checkpoints, provider cooldowns. It replaces the "who runs next" logic that today lives in my messages and in `OPERATING.md`. | `coordinator.py` queue, eligibility and import code, `runs/providers.json` |
| 0B.2 | Provider adapters: one small module per CLI (`codex exec`, `claude -p`, `gemini -p`, `codex -p local`). Each takes a prompt and a worktree and returns an exit class: ok, semantic failure, quota, auth, timeout or crash. No adapter knows about another. A fake adapter is used for tests. | The commands in `OPERATING.md` |
| 0B.3 | Deterministic selection, bounded repair and failover, runtime deadlines, and whole-sandbox termination (cgroup or container). Quota or auth marks the provider out with a cooldown and moves on without spending a repair round. | The 001 counters, the roster order |
| 0B.4 | Review dispatch: the reviewer is chosen from the launch records, never from trailers. Z1 captures the verdict. | The 003 review gate |
| 0B.5 | Publication through the Publisher App, and the check through the Assurance App. Alerts go to Z0's phone for a pause, a block or a decision. | `tools/notify.sh` (Z0 to choose the channel) |
| 0B.6 | Exit demonstrations 1 to 7 (`execution-invariants.md` section 1b), run from the timer with no Claude Code session. Independent verification, the exit report and Z0's signed tag. | — |

The Phase 0B launcher is deliberately small. Phase 1 builds the real routing, recovery and admission in `src/theseus`, under these controls. A Theseus release replaces the launcher only after it has passed the same assurance, which is the self-hosting step.

## Phase 1 onwards

**Entry criteria.** Besides the Phase 0A and 0B exit tags, Phase 1 needs the craftsmanship entry criteria in `docs/craftsmanship-contract.md` §6: an approved quality policy in `theseus-assurance`, non-vacuous tests for each day-one quality gate, a recorded baseline and a trial independent craftsmanship review. Its gates arrive at the stages in §7 of that document, alongside the 0A gates already planned; 0A.R is unchanged.

These follow the earlier plan: the deterministic domain core, provider abstraction, recovery and provenance, HoH-lite integration, self-hosting, then research evaluation. From Phase 1, the launcher drives every increment. Claude is one worker among several.

## What Z0 provides

- Approval of the contract, the invariants and this roadmap.
- The two GitHub Apps and the replica repository (0A.5). Exact permissions are given at that step.
- The phone alert channel (0B.5).
- A Gemini API key, or a running local Qwen. Exit criterion 2 (a cycle with Claude disabled) needs a second provider besides Codex to review Codex's work: without Gemini or Qwen, the launcher would correctly pause (INV-25) instead.
