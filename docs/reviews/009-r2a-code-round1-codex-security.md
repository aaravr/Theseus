# 009-R2 R2-A (PO-1) code review, round 1 — Security (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: remediation brief, approval record, 009b brief, FP-001, baseline (d13eabe), candidate diff f73d540..6f4668e, commit-order log, candidate files and the accepted policy at 5188be0 for comparison. Commands run (audited): read-only `ls`/`cat`/`grep`/`sed`/`wc` only. Tokens: 11,022. Run 2026-12-28T23:42:42Z�2026-12-28T23:43:13Z. Evidence: `~/theseus-evidence/codex-logs/codex-r2a-r1/`. Recorded verbatim; the operator did not filter it.

---

## R2-A · Security review · Round 1

**Reviewer:** Codex (Goldfish)  
**Coder:** Claude  
**Candidate:** `6f4668e`  
**Scope:** PO-1, Z0 pause invariant at the policy public boundary.

### Findings

| Severity | Count |
|---|---:|
| BLOCKING | 0 |
| SHOULD-FIX | 0 |
| NIT | 0 |

### Security assessment

- **Boundary enforcement — `files/policy.py:248–253,318`.** `evaluate` performs the exact-tuple identity check as its first executable statement. `decide` delegates immediately to `evaluate`. Both reject invalid containers before accessing elements, facts or configuration.
- **Hostile collections — `files/policy.py:248–249`.** The identity check invokes no caller-controlled collection methods, equality hooks or representation methods. Generators, exhausted iterators, mutable lists and tuple subclasses cannot bypass it. The exception message is constant.
- **Pause preservation — `files/policy.py:155–180,226–227,319–331`.** The accepted tuple is processed directly. Exact-class element validation and typed rejection remain unchanged. A valid active pause takes precedence over every launch and terminal outcome.
- **Regression coverage — `files/test_policy.py:461–501`.** P13 covers repeated exact-tuple evaluation, both public entry points, all four denial cases, iterator and generator non-consumption, and hostile subclass iteration, length and indexing instrumentation. The plain list is demonstrated rejected. The commit log confirms tests preceded implementation.
- **Regression surface — `candidate.diff`.** The production change is confined to the boundary guard and its documentation. No existing integrity control is weakened. P1–P12 remain unchanged.

No residual FP-001 bypass was identified within the R2-A contract. The policy enforces PO-1 independently of the coordinator.

**Static security acceptance only.** Executable verification and admission remain pending. No code or tests were executed.

VERDICT: GO
