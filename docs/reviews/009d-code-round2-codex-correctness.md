# 009d code review — Correctness, round 2 (Codex Goldfish)

Fresh read-only Codex session (stdin closed) over a scratch input folder: brief, approval record, baseline (d13eabe), FP-001, implementation diff 6de3c05..0345af3, repair diff b309761..0345af3, commit-order log, candidate files, the accepted components as read-only contracts, and the round-1 report for this dimension. Commands run (audited): read-only `ls`/`cat`/`grep`/`sed`/`wc` only. Tokens: 24,996. Three dimensions in parallel, 2026-12-28T23:24:14Z–23:24:55Z. Evidence: `~/theseus-evidence/codex-logs/codex-009d-code-r2/`. Recorded verbatim; the operator did not filter it.

---

## Round 1 disposition

| Finding | Disposition | Evidence |
|---|---|---|
| S1 — C8 changes two inputs | Resolved | `files/test_coordinator.py:350–364` uses identical cooldown history in both cases. Only the outcome changes from `ok` to `timeout`. |
| N1 — C2 masks author exclusion | Resolved | `files/test_coordinator.py:92–110` removes the cooldown. Forwarding only the latest coder would incorrectly select `alpha` instead of `gamma`. |

## Round 2 findings

**BLOCKING — None.**

**SHOULD-FIX — None.**

**NIT — N2. FP-001 overstates the regression test’s evidence.**  
`FP-001.md:29`; `files/test_coordinator.py:231–259`

The record says each invalid collection is shown unread. The ordinary list is checked only for `TypeError`. An implementation that reads the list before rejecting it would still satisfy that assertion. The hostile subclass also instruments iteration and length, but not indexing.

The production guard at `files/coordinator.py:96–97` correctly rejects all these containers before reading them. Narrow the bookkeeping claim to the observations the test establishes.

## Repair and regression assessment

The repair remains minimal and conforms to the amended brief.

- The exact-tuple controls guard precedes ledger folding and policy evaluation (`files/coordinator.py:96–101`). It prevents exhausted controls from silently removing a pause.
- The accepted policy lacks this container check (`files/components/policy.py:168–183`). The guard duplicates no existing domain rule.
- Policy holds still short-circuit routing, and routing holds retain their original values (`files/coordinator.py:102–104,115–118`).
- The single by-value role conversion, complete coder tuple and proposed event fields remain correct (`files/coordinator.py:115–121`).
- `repair.diff` contains no component changes, infrastructure additions or expansion beyond the approved use case. PO-1 remains open.

## Acceptance tests

| Test | Static assessment |
|---|---|
| C1 | Exact lifecycle detects constant holds, constant proposals and incorrect assignment progression. Lines 74–86. |
| C2 | Both positive and exhaustion cases expose incomplete author exclusion. Lines 92–110. |
| C3 | Literal policy holds and indexed routing rejection detect incorrect precedence or replacement. Lines 132–156. |
| C4 | Reviewer proposal and AST count detect incorrect routing roles and duplicate direct conversions. Lines 162–182. |
| C5 | Exact types, frozen configuration, unstable logs and integrity failures are covered. Lines 188–228, 262–266. |
| C5 controls regression | Exact pause succeeds. Generator, iterator, list and hostile tuple subclass are rejected. Consumption checks expose premature iteration. Lines 231–259. See N2. |
| C6 | Cooldown expiry and persistent quarantine detect incorrect time forwarding or eligibility handling. Lines 272–286. |
| C7 | Nonempty production scan and forbidden-import controls cover the specified import boundary. Lines 291–344. |
| C8 | Repeated literal expectations, independent snapshots and an isolated outcome contrast detect nondeterminism, mutation and incorrect retry selection. Lines 350–364. |

## Readiness

| Done-when condition | Assessment |
|---|---|
| D1 | Integration `7009d77` and component revisions recorded in `brief.md:26–34` and `approval.md:23`. Historical hashes were not independently verified. |
| Tests before code | Original C1–C8 commit `41febe7` precedes implementation `391f8ad`. The regression and its guard share the single repair commit `0345af3` (`candidate-log.txt:1–14,26–37`). |
| Implementation confinement | Satisfied. Both implementation files remain under `drafts/assurance/application/`. Other changes are review bookkeeping. |
| Required review GOs | Pending completion and verbatim recording of final reviews. |
| Standing rules | No contrary evidence in the supplied materials. This review used permitted read commands only. |
| Executable verification and assurance admission | Explicitly pending (`approval.md:31–34`). |

CO-3, RT-1 through RT-3 and PO-1 remain open. No executable verification, admission or obligation closure is claimed.

The repair resolves both round-one correctness findings and addresses the controls bypass without introducing a correctness regression. N2 is nonblocking.

VERDICT: GO
