# 009-R2 R2-A (PO-1) code review, round 1 — Craftsmanship (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: remediation brief, approval record, 009b brief, FP-001, baseline (d13eabe), candidate diff f73d540..6f4668e, commit-order log, candidate files and the accepted policy at 5188be0 for comparison. Commands run (audited): read-only `ls`/`cat`/`grep`/`sed`/`wc` only. Tokens: 14,197. Run 2026-12-28T23:42:42Z�2026-12-28T23:43:13Z. Evidence: `~/theseus-evidence/codex-logs/codex-r2a-r1/`. Recorded verbatim; the operator did not filter it.

---

## R2-A · Craftsmanship review · Round 1

**Candidate:** `6f4668e`  
**Reviewer:** Codex (Goldfish), independent of Claude  
**Scope:** Craftsmanship baseline §§1–5, static review only.

### Findings

- **BLOCKING:** None.
- **SHOULD-FIX:** None.
- **NIT:** None.

### Baseline assessment

| Section | Assessment |
|---|---|
| §1 Hexagonal boundaries | Pass. No new dependencies or side effects. |
| §2 Explicit dependencies | Pass. No new production state or collaborators. |
| §3 Typed domain state | Pass. Exact-tuple enforcement preserves the annotated contract and existing typed element rejections. |
| §4 SOLID, DRY, KISS, YAGNI | Pass. One guard in `evaluate`, inherited through `decide` at `files/policy.py:318`. The docstring at lines 239–247 explains the exception, ordering and rationale. |
| §5 Complexity | Pass. All measurements remain within maxima. |

### Manual measurements

| Metric | Candidate | Maximum | Evidence |
|---|---:|---:|---|
| Logical body lines | 6 | 40 | `files/policy.py:248–253` |
| Cyclomatic complexity | 3 | 8 | `files/policy.py:248,251` |
| Cognitive complexity | 2 | 10 | `files/policy.py:248,251` |
| Nesting depth | 1 | 3 | `files/policy.py:248–252` |
| Parameters | 3 | 5 | `files/policy.py:236–238` |
| Production module lines | 331 | 400 | `files/policy.py:1–331` |

The module exceeds its 300-line target but remains cohesive and below the assessment threshold. No exception is required.

### Minimality and test quality

The production change is confined to the guard and its documentation. Element validation remains unchanged. P1–P12 are untouched, and `candidate-log.txt:1–14` establishes tests-first commit order.

P13 provides clear, independent oracles.

- `files/test_policy.py:479–484` checks literal pause outcomes twice against the same tuple.
- `files/test_policy.py:487–496` checks both public functions, rejects all three ordinary unstable containers and establishes generator and iterator non-consumption.
- `files/test_policy.py:461–476,497–501` instruments all three required hostile access methods and establishes that none was invoked.

These assertions would detect acceptance of unstable containers, consumption before rejection, and hostile subclass access through the instrumented methods. The plain-list assertion appropriately establishes rejection only. Facts-read precedence is established by static inspection at `files/policy.py:248–253,318`.

**Static craftsmanship acceptance only.** Executable verification and admission remain pending.

VERDICT: GO
