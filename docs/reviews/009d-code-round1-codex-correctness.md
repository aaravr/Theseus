# 009d code review — Correctness, round 1 (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: brief, approval record, baseline (d13eabe), FP-001, candidate diff 6de3c05..391f8ad, commit-order log, candidate files in full and the three accepted component modules as read-only contracts. Commands run (audited): four read-only `ls`/`cat`/`grep`/`sed`/`wc` calls. Tokens: 21,070. Three dimensions in parallel, 2026-12-28T23:22:30Z–23:23:11Z. Evidence: `~/theseus-evidence/codex-logs/codex-009d-code-r1/`. Recorded verbatim; the operator did not filter it.

---

## Correctness and readiness — 009d, round 1

**BLOCKING — None.**

**SHOULD-FIX — S1. C8 changes two inputs in the contrasting case.**  
`files/test_coordinator.py:320–333`

The successful outcome uses a cooldown for `gamma`, whereas the timeout case defaults to empty routing history. A faulty implementation that selects the retry branch based on empty history could satisfy these two assertions. Pass the same history to both cases so that only the outcome changes. Both literal expectations remain correct.

**NIT — N1. C2’s positive case partially masks author exclusion.**  
`files/test_coordinator.py:92–110`

The cooldown independently excludes `alpha`. An implementation forwarding only the latest coder would therefore still propose `gamma` in the positive case. The all-coders denial catches that defect, so coverage is adequate overall. Removing the positive case’s cooldown would isolate the intended exclusion rule.

## Implementation assessment

| Requirement | Static assessment |
|---|---|
| Exact configuration types and frozen records | Satisfied, `coordinator.py:23–72,90–91` |
| Fold, decide, then conditionally route | Satisfied, `coordinator.py:92–96,107–108` |
| Unchanged policy and routing holds | Satisfied, `coordinator.py:94–95,109–110` |
| Single by-value role conversion and complete coder tuple | Satisfied, `coordinator.py:107–108` |
| Proposed assignment fields | Satisfied, `coordinator.py:111–113` |
| Ledger exception propagation | Satisfied, `coordinator.py:92` |
| Public contracts and validation boundary | Satisfied, `coordinator.py:18–45` |

The proposed event satisfies ledger assignment sequencing, step progression, role, provider and capacity requirements under the stated time-ordering precondition. The coordinator introduces no duplicate component rules.

## Acceptance tests

| Test | Static assessment |
|---|---|
| C1 | Correct literal lifecycle. Detects constant holds or proposals. |
| C2 | Correct reviewer and exhaustion results. Detects incomplete coder forwarding across the two cases. See N1. |
| C3 | Correct policy holds and indexed routing rejection. Detects incorrect hold replacement or routing rejection precedence. |
| C4 | Correct reviewer proposal and single-conversion AST check. Detects missing or duplicate direct conversions. |
| C5 | Correct exact-type, frozen configuration and integrity-error expectations. Detects permissive subclass checks and unstable-log coercion. |
| C6 | Correct cooldown expiry boundary and permanent quarantine. Detects incorrect time forwarding and expiry comparisons. |
| C7 | Correct production allowlist and forbidden-import controls. Detects the specified prohibited imports. |
| C8 | Correct repeated literal result, snapshots and retry proposal. See S1. |

## Readiness

- D1 `7009d77` and the three component revisions are recorded in `brief.md:26–34` and `approval.md:23`. The historical base and hashes were not independently verified.
- Tests commit `41febe7` precedes implementation commit `391f8ad` (`candidate-log.txt:1–14`).
- Both the supplied diff and commit log restrict changes to `drafts/assurance/application/`.
- Executable verification and assurance admission remain explicitly pending (`approval.md:31–34`).
- CO-3 and RT-1 through RT-3 remain open. The other required review decisions and their verbatim recording remain outstanding.

Static correctness review only. No code or tests were executed. Neither finding blocks this dimension’s acceptance.

VERDICT: GO
