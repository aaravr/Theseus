# 0A.1 validation of PRs #1, #3 and #4 (claude)

Scope: `origin/develop..HEAD` on `feature/007-validate-bootstrap-prs` (002 -> 003 -> 005 stacked, HEAD `2bbbecb`). Measured against the approved-draft `runs/invariants.md` (§1, §3 step 4) and `runs/contract.md`; neither copy is committed. Code read: `tools/publish.sh`, `theseus/coordinator.py`, `tools/scan.py`, `Makefile`, `tests/test_loop.py`.

`make check`: passed. 51 tests passed, ruff clean, `tools/scan.py` clean. The Makefile runs only pytest, ruff check and the secret scan. It has no ruff format check, pyright, shellcheck or pip-audit, so contract §6 gates 2, 3 and 5 are not present.

Method note: findings come from reading the code. I did not run the misclassification and timestamp probes (D8, D9), because the sandbox refused the run. Those two follow from the code and should be confirmed with a test when fixed.

## Independence caveat

Every line of tooling code (`publish.sh`, `coordinator.py`, `scan.py`, tests) is Codex-authored by trailer. Claude authored documents inside the range: review reports 002, 003 and 005, and the 005 brief (`e7c2665`, a 16-line addition to `docs/increments/005-retro-review-fixes.md`). Claude also reviewed 002, 003 and 005 earlier. §3 step 4 names Claude or Gemini for #1, #3 and #4, so this validation is permitted. It is not a "wrote none of it" validation of the 005 brief text. A Gemini re-read of that brief is advisable.

## Historical launch evidence: not provable for history

No launch records exist. Every commit in the range is authored by the git user "Raghu Ethirajan" or "Raghu". Provider identity rests on self-written trailers (`Coded-By`, `Reviewed-By`, `AI-Assisted-By`). These are not evidence under contract §2a. The following is **not provable for history**, and is not waived:
- Which provider actually wrote or reviewed each of the 22 commits.
- That the 002 review (`e966110`), the 003 round 1 and 2 reviews (`fdd68e9`, `b4f130a`) and the 005 round 1 and 2 reviews (`7f6268d`, `2bbbecb`) were run by an independent provider, and that their GO verdicts came from that reviewer's own output.
- That `make check` was run on the exact merged heads.

Trailers are also inconsistent. `7f6268d` and `cd9d8da` (Claude review reports) have no `Reviewed-By` or `Coded-By`. `8e542fd` records "Codex (GPT-6)". `07c8eb4`, `ff46cc4` and `8d0c0a4` have no provider trailer at all.

## Phase 0A invariants

Status key: SATISFIED / PARTIAL / NOT PROVIDED (expected, deferred) / VIOLATED. Deferral targets are the roadmap steps the contract names: the 0A.2 extraction into `theseus-assurance` (runner, gates, policy), and the Phase 0B launcher. I found no finer-grained step names in the repository.

| ID | Status | Evidence |
|---|---|---|
| INV-01 gates passed, as observed by Z1 | PARTIAL | `publish.sh:70-79,146-151` runs `make check` in a clean detached worktree of the exact SHA and refuses on failure. The gates come from the candidate's own `Makefile:1-4` and `tools/scan.py`, so a candidate that replaces them with no-ops passes. That fails the INV-01 no-op probe. No receipt or output digest is recorded. Gates 2, 3 and 5 are absent. The no-op denial is deferred to 0A.2. |
| INV-02 GO review captured by Z1 for the exact head | PARTIAL | `publish.sh:40-64` requires a `Reviewed-By` trailer on the tip and a committed review file whose last line is `VERDICT: GO`. All of it is agent-written and nothing is captured from the reviewer process (`coordinator.py:246-256` ignores the reviewer's output). A crash after printing GO produces no committed file, so it is refused. A forged trailer plus file is accepted. See D3. |
| INV-03 author provider cannot review | PARTIAL | `publish.sh:45-55` checks `Coded-By` over `origin/develop..$sha`, which covers side branches and mixed authors, and refuses self-review. Commits without a `Coded-By` are skipped (`:48`). That violates the "no launch record is refused" denial (D2). The same applies at promotion (`:129-138`). The coordinator derives coders from the brief diff and `runs/coders.json` (`coordinator.py:192-202`), not from commits. |
| INV-04/14/18 binding | PARTIAL | Only the candidate SHA is bound: the failed-check marker is per SHA (`publish.sh:67`), the head is re-read (`:84-88`) and the merge uses `--match-head-commit` (`:89`). Base, assurance revision, policy, suite, brief and toolchain digests are not provided (deferred to 0A.2). The review is not bound to the head (D3). The check does not run on the merge result against the current base. |
| INV-05 provider failure is no evidence | PARTIAL | `coordinator.py:31-55` maps timeout, OSError and nonzero exit to timeout, crash, quota or auth. Quota and auth only mark the provider out and consume nothing (`:257-263`). Timeout and crash stop the loop without being counted as a review or gate (`:269-270`). Classification is by regex over output (D8). Exit 0 always counts as "ok" with no check that evidence was produced. |
| INV-08 accepted behaviour protected | NOT PROVIDED | No frozen suite, no Z2b, no loosening detection. Deferred to 0A.2. `tests/test_loop.py` can be edited or deleted by a candidate unflagged. |
| INV-09 (refs) interrupted run cannot change refs | VIOLATED for `publish.sh`; SATISFIED for the coordinator | `publish.sh:110-115` pushes local `develop` to origin. That happens before any check on the develop tip (`:151`), and the script also pushes `main` (`:157-158`). A completed run changes `develop` and `main`, and a kill between `:115` and `:158` leaves `develop` advanced. The only mitigation is the procedural "keep the cron disabled" (`OPERATING.md`). The coordinator moves only the checked-out `feature/*` branch, as a fast-forward after `bundle verify` and a head match (`coordinator.py:132-168`). That part is satisfied and tested (`test_bundle_import`). See D1. |
| INV-12 protected paths | NOT PROVIDED | No protected-path list and no tree comparison. `OPERATING.md`, `tools/` and the tests are freely editable, and `import_bundle` accepts any descendant. Deferred to 0A.2 and policy. |
| INV-13 gates from the approved revision | NOT PROVIDED | Same cause as INV-01. Deferred to 0A.2. |
| INV-15a no network or credentials for verification | NOT PROVIDED, with an unsafe present behaviour | Nothing is sandboxed. See D4. |
| INV-15b per-provider egress and no GitHub credentials | NOT PROVIDED | `coordinator.py:12-16` launches all providers as the operator's own user (`gemini --approval-mode yolo`, `codex -s workspace-write`) with the operator's `gh` login available. Deferred to 0B (per-provider OS users). |
| INV-16, INV-16b | NOT PROVIDED | No hidden suite and no Z2b. Deferred to 0A.2 and 0B. |
| INV-17 only the Assurance App's check satisfies protection | NOT PROVIDED | No App identity and no check. The script posts a PR comment (`publish.sh:79`) and merges with the owner's `gh` credentials (`:89`). This is the opposite of "only Z0 merges". See D5. Deferred to 0A.2. |
| INV-19 signed policy approval | NOT PROVIDED | No `allowed_signers` and no approval tags. Deferred to 0A.2. |

Phase 0B invariants that the tooling partly touches (informational):
- INV-20, provider identity is the launch record: trailers only. NOT PROVIDED.
- INV-22, runtime bounds: `invoke` kills the process group on timeout (`coordinator.py:31-43`). PARTIAL, because a descendant that leaves the group survives and there is no cgroup or container.
- INV-23, quota failover: providers go out for 1 hour (`:257-263`) and the next provider is chosen, with no repair counter touched. PARTIAL. There is no failover bound.
- INV-24, locking: `publish.sh:5-6` holds an `flock` and a second run exits silently. SATISFIED for the publisher. The coordinator has no lock (D6). State is JSON files and git, not transactional. NOT PROVIDED for the rest.
- INV-25, safe pause: the coordinator marks "no eligible provider" (`coordinator.py:217-235`) and `watchdog.sh` records the alert. `tools/notify.sh` is a stub, so Z0 is not alerted. PARTIAL.

## Defects to fix before 0A.2

These are real defects, not merely deferred controls.

- **D1. Direct publication of `develop` and `main` (`publish.sh:110-115,117-158`).** The script pushes unreviewed local `develop` before any gate runs. It also promotes `main` using only the tip commit's `Reviewed-By`. Earlier PRs in `base..tip` are never checked against their own reviewers, and untrailered commits are skipped (`:129-138`). Remove this path, or make it unreachable and tested, before the script seeds the runner. Procedure-only protection is not a control.
- **D2. Untrailered commits pass the independence check (`publish.sh:47-55`, `:129-138`).** A commit with no `Coded-By` is `continue`d. A human or other-provider commit with no trailer cannot trigger self-review refusal. Refuse any commit in the range that has no recorded coder.
- **D3. The review is not bound to the reviewed head (`publish.sh:40-64`; `coordinator.py:246-256`).** The review file is chosen by `round`, which comes from the candidate-controlled brief at `$sha` (`:58`). Only the tip commit's trailer is checked. After the reviewer runs, the coordinator never checks that only the review report and brief changed, although the prompt says "Do not edit code". A reviewer, or a later commit that copies the trailer, can leave a stale or forged GO attached to different code. At minimum: verify that the reviewer's commit touches only `docs/reviews/*` and the brief, and that the report names the head SHA it reviewed.
- **D4. Candidate code runs unsandboxed with GitHub credentials in reach (`publish.sh:70-77,151`; `coordinator.py:236,265`).** `make check` executes the candidate's tests as the operator's user, with network access. The operator's `gh` credentials are readable, and the script itself requires `gh auth` (`:95`). The shared `.venv` is symlinked into the worktree (`:73-75`), so candidate code can also modify the interpreter used by later runs. Do not carry this runner into `theseus-assurance` without isolation. At minimum, run gates without the `gh` config, with no network and with a copy of the venv.
- **D5. The publisher merges with the owner's credentials (`publish.sh:89`).** The contract gives merging to Z0 alone, and the Publisher identity has no merge grant. The seed runner must not hold a merge capability. Keep the merge outside the extracted code.
- **D6. The coordinator has no run lock (`coordinator.py:171-270`).** Two overlapping invocations, such as a timer and a manual run, can dispatch the same increment to two agents and race on `coders.json` and `status.json`. Add an exclusive lock, mirroring `publish.sh:5-6`.
- **D7. Non-atomic, unfsynced state with no recovery (`coordinator.py:25-28`; the "coding" status).** `save` replaces a file without fsync. A coder that dies mid-run leaves `status: coding`. The coordinator never dispatches `coding` (`:58`), so the increment is stuck until a human edits the brief. That is acceptable only if the 0B launcher replaces it.
- **D8. Output-regex error classification (`coordinator.py:48-54`).** Any nonzero exit whose last 4 KB contains "authentication", "quota", "token" or "429" is treated as a provider outage and marks that provider out for an hour. A failing test named `test_authentication` would trigger it. Conversely, a quota message printed with exit 0 is "ok". Anchor the match to the provider's known error forms, or treat unknown nonzero exits as crash.
- **D9. Hand-written `out_until` can crash the coordinator (`coordinator.py:212`, `OPERATING.md` "Who does what").** `OPERATING.md` tells agents to write `out_until` as an ISO time. A value with no offset gives a naive datetime, and comparing it with `datetime.now(UTC)` raises `TypeError`. That aborts the run before any heartbeat. Normalise naive values to UTC, and handle a malformed `providers.json` explicitly. `read` also has no handling for a corrupt file (`:20-22`).
- **D10. Gate scope (`Makefile`, `tools/scan.py`).** Contract gates for format, pyright and shellcheck are missing. `scan.py` checks only the working tree: not history, not commit messages, and it skips symlinks (`scan.py:19-20`). This is a deferral rather than a bug, but 0A.2 must not claim the contract's gate set until they exist.

D1 to D5 block 0A.2. D6 to D9 should be fixed in the same increment, because the extraction would otherwise copy them. D7 and D10 may be deferred if recorded.

## Items verified as working

- Review-before-promotion reads the commit trailer (`publish.sh:122-126`); self-review is refused at both stages. The tests cover this (`test_publish_separate_trailers`, `test_feature_publish`).
- The publisher lock (`publish.sh:5-6`) and per-branch failure isolation (`:96-103`).
- Bundle import accepts only a fast-forward on the checked-out `feature/*` branch (`coordinator.py:132-168`).
- Queue eligibility skips proposed, blocked, coding and done increments (`coordinator.py:58-78`; `test_queue_eligibility`).

None of the above tests is a removal run, so none of these invariants is "verified" in the sense of §0.

VERDICT: CHANGES
