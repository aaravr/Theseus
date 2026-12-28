# 009-R2 R2-A (PO-1) code review, round 1 — Correctness (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: remediation brief, approval record, 009b brief, FP-001, baseline (d13eabe), candidate diff f73d540..6f4668e, commit-order log, candidate files and the accepted policy at 5188be0 for comparison. Commands run (audited): read-only `ls`/`cat`/`grep`/`sed`/`wc` only. Tokens: 12,902. Run 2026-12-28T23:42:42Z�2026-12-28T23:43:13Z. Evidence: `~/theseus-evidence/codex-logs/codex-r2a-r1/`. Recorded verbatim; the operator did not filter it.

---

## R2-A · Round 1 · Correctness

**Reviewer:** Codex (Goldfish)  
**Candidate:** `6f4668e`

### Findings

- **BLOCKING:** None.
- **SHOULD-FIX:** None.
- **NIT:** None.

### Verification

- **Boundary and precedence** — `files/policy.py:248–253,318–323` rejects every non-exact tuple with `TypeError` before reading elements or facts. `decide` delegates immediately to `evaluate`.
- **Contract preservation** — Compared with `files/policy-before.py:155–183,236–247,308–325`, element validation, typed rejection precedence, budget derivation and decision ordering remain unchanged.
- **P13** — `files/test_policy.py:461–501` covers repeated positive results and all four required denials through both functions. The tests detect iterator consumption, subclass acceptance and premature calls to all three instrumented methods.
- **Regression and scope** — `candidate.diff:1–76` confirms P1–P12 remain unchanged and modifications are confined to the two authorized files.
- **Tests first** — `candidate-log.txt:1–14` confirms test commit `e5f81eb` precedes implementation commit `6f4668e`.

Static correctness acceptance only. Executable verification and admission remain pending.

VERDICT: GO
