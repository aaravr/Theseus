# 009d code review — Craftsmanship, round 1 (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: brief, approval record, baseline (d13eabe), FP-001, candidate diff 6de3c05..391f8ad, commit-order log, candidate files in full and the three accepted component modules as read-only contracts. Commands run (audited): four read-only `ls`/`cat`/`grep`/`sed`/`wc` calls. Tokens: 20,608. Three dimensions in parallel, 2026-12-28T23:22:30Z–23:23:11Z. Evidence: `~/theseus-evidence/codex-logs/codex-009d-code-r1/`. Recorded verbatim; the operator did not filter it.

---

# 009d craftsmanship review — Round 1

**Reviewer:** Codex (Goldfish), independent of Claude  
**Scope:** Craftsmanship baseline §§1–5  
**Candidate:** `6de3c05` exclusive through `391f8ad` inclusive  
**Assessment:** Static, read-only review

## Findings

### BLOCKING

None.

### SHOULD-FIX

**S1 — C2's positive control partially masks author exclusion.**  
`files/test_coordinator.py:92–99`

The first former coder, `alpha`, is also cooling down. A coordinator regression that forwards only the most recent coder, `beta`, would still produce `gamma` in this test because cooldown independently excludes `alpha`.

The all-coders denial at lines 102–111 catches that regression, so the suite retains meaningful protection. Removing the cooldown from the positive control would make its oracle independently demonstrate exclusion of both former coders.

### NIT

**N1 — The public use-case docstring omits a routing boundary exception.**  
`files/coordinator.py:82–89`, `files/components/routing.py:265–268`

A caller supplying a list as `routing_history` during a launch receives `TypeError` from routing. The docstring's statement that every other outcome is a typed result overlooks this case. Document the exact-tuple requirement and its conditional enforcement when routing is reached.

## §5 — Production metrics

Measured manually using the baseline definitions. Tests are excluded from numerical limits.

| Function | Logical lines | Cyclomatic | Cognitive | Depth | Parameters |
|---|---:|---:|---:|---:|---:|
| `CoordinatorConfig.__post_init__` (`coordinator.py:41–45`) | 4 | 3 | 2 | 1 | 0 |
| `next_step` (`coordinator.py:75–96`) | 7 | 3 | 2 | 1 | **5** |
| `_route` (`coordinator.py:99–113`) | 5 | 2 | 1 | 1 | **5** |
| Target | 15–25 | 5 | 7 | 2 | 3–4 |
| Maximum | 40 | 8 | 10 | 3 | 5 |

Both five-parameter signatures are justified (`files/coordinator.py:75–81,99–105`). Each argument represents a distinct dependency or intermediate result. Further grouping would obscure the data flow.

Production module length is **113 physical lines**, below the 300-line target. No metric exception is required.

## Baseline assessment

| Section | Assessment | Evidence |
|---|---|---|
| §1 Hexagonal boundaries | Pass | `coordinator.py:13–20,90–113` uses permitted imports and public component contracts exclusively. No infrastructure or side effects. |
| §2 Explicit dependencies | Pass | `coordinator.py:23–45,75–81` makes configuration, time and histories explicit. No mutable production globals or implicit collaborators. |
| §3 Typed state | Pass by inspection | `coordinator.py:38–81,99–105` provides annotated signatures, frozen records, narrow result unions and tuple inputs. No `Any`, casts or typing suppressions. |
| §4 SOLID/DRY/KISS/YAGNI | Pass | `coordinator.py:90–113` sequences existing decisions without reproducing their rules. `_route` has a cohesive responsibility. |
| §5 Complexity | Pass | All measured values remain within their maxima. |

### Configuration and preserved obligations

`CoordinatorConfig` is a meaningful domain concept. It groups the fixed execution budgets and routing configuration of one increment, while leaving changing histories, ledger state and time separate. Its constructor checks exact component types without repeating component validation (`coordinator.py:23–45`).

The implementation preserves FP-001 protections. It delegates log enforcement to `ledger.fold` and forwards `facts.coders` directly to routing (`coordinator.py:92,108`). The `isinstance` checks at lines 94 and 109 narrow component result unions and do not weaken collection validation.

CO-3 and RT-1 through RT-3 remain open. The RT-3 constructor trust boundary and post-construction mutation residual are explicitly documented. No component repair or regression-verification claim is introduced.

### Test craftsmanship

C1–C8 are readable, appropriately grouped and predominantly use independent literal expectations. The fixture helpers reduce incidental repetition without reproducing policy or routing decisions. The AST probes have positive and negative controls.

The commit log records tests first (`41febe7`), followed by implementation (`391f8ad`). The diff is confined to the two approved application files.

## Conclusion

The candidate satisfies the required craftsmanship dimension. S1 and N1 are non-blocking improvements. No repair round is required on craftsmanship grounds.

This is static acceptance for this dimension only. Executable verification, strict-type-checker execution and assurance admission remain pending. No tests, builds or linters were run.

VERDICT: GO
