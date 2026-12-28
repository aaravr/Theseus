# 009d code review — Security, round 2 (Codex Goldfish)

Fresh read-only Codex session (stdin closed) over a scratch input folder: brief, approval record, baseline (d13eabe), FP-001, implementation diff 6de3c05..0345af3, repair diff b309761..0345af3, commit-order log, candidate files, the accepted components as read-only contracts, and the round-1 report for this dimension. Commands run (audited): read-only `ls`/`cat`/`grep`/`sed`/`wc` only. Tokens: 19,012. Three dimensions in parallel, 2026-12-28T23:24:14Z–23:24:55Z. Evidence: `~/theseus-evidence/codex-logs/codex-009d-code-r2/`. Recorded verbatim; the operator did not filter it.

---

## Round 1 disposition

| Finding | Disposition | Evidence |
|---|---|---|
| B1 — Unstable controls bypass Z0 pause | **Resolved** | `files/coordinator.py:96–101` rejects non-exact tuples before reading elements or invoking components. `files/test_coordinator.py:231–259` covers all four unstable collection forms and a valid pause. |

## Security findings

### BLOCKING

None.

### SHOULD-FIX

None.

### NIT

**N1 — Regression evidence slightly overstates unread-input coverage.**

`FP-001.md:29` describes all four rejected inputs as shown unread. `files/test_coordinator.py:249–259` establishes iterator preservation and detects hostile iteration and length access, but the ordinary list has no read instrumentation.

**Failure scenario:** A future implementation could inspect the list before rejecting it and still pass this test. The current implementation performs no such inspection. Qualify the documentation accordingly.

## Repair and regression assessment

- **Z0 pause:** The exact-tuple guard closes B1 without invoking caller-defined collection methods. Policy retains responsibility for validating individual controls (`files/components/policy.py:155–183`).
- **Reviewer independence:** The complete ledger coder tuple reaches routing unchanged (`files/coordinator.py:115–116`). Routing excludes every former coder (`files/components/routing.py:235–246`). Removing the cooldown from C2 strengthens isolation of this guarantee.
- **Other inputs:** Ledger validation precedes log enumeration. Routing validates history containers and `now` before replay. No additional caller-controlled execution path identified within the approved contracts.
- **Configuration:** Exact-type checks remain intact (`files/coordinator.py:41–45,98–99`). No additional validation bypass identified under the documented constructor-only, immutable configuration assumption. RT-3 remains open.
- **Minimality and side effects:** The production repair adds only the controls guard and explanatory documentation. No component changes, duplicated domain rules, infrastructure coupling, environmental access or execution effects found.

PO-1 remains open in policy itself. CO-3 and RT-1 through RT-3 remain preserved.

Static review only. No code or tests executed. Executable verification and assurance admission remain pending.

VERDICT: GO
