# Phase 1 craftsmanship contract — Codex round 2

## Summary

Static review of `5ee8c93..HEAD`. C denotes `docs/craftsmanship-contract.md`, A `docs/architecture-contract.md`, I `docs/execution-invariants.md`, and R `docs/roadmap.md`. No gates were run. This verdict concerns readiness for Z0 review only.

The draft separates measurable checks from independent judgment, preserves rotation and retains bound evidence for the project's lifetime (C:5–10,135–185). The staged tools fit the architecture and leave 008 unchanged (C:204–221, A:135–137, R:12,42). Approval still needs reproducible pass conditions and a credible boundary for candidate-produced observations.

## Round 1 status

| ID | Status | Evidence |
|---|---|---|
| B1 | PARTLY RESOLVED | C:23,46–66 uses the merged base, whole-head gates and full-corpus comparison. Repeated identities and deletion-created duplicates still escape. |
| B2 | PARTLY RESOLVED | C:74–83,94–98 separates statements and arcs and defines precision and population. Multiline edits and an all-invalid population remain ambiguous. |
| B3 | PARTLY RESOLVED | C:14–23,108–111 and A:72,147–163 protect the contract and pin exceptions to signed policy. Permanent approval and repeated suppression sites remain unclear. |
| B4 | PARTLY RESOLVED | C:29–44,72–74 assigns zones and activation probes. Collection and raw coverage still lack an independent integrity check. |
| B5 | RESOLVED | C:92,160–170,194–200 requires explicit acceptance of frozen edits, complete evidence, consistent GO, retained review and negative fixtures. |
| SF1 | RESOLVED | C:37–44,204–221 stages checks before first use, defers properties and coverage to their targets and keeps mutation and full duplication checks per release. |
| SF2 | PARTLY RESOLVED | C:60–68,102–104 pins complexity, length and dependency checks. Boundary rules conflict and C:50,60 drops the previous typing modes and public signature guarantee. |
| SF3 | RESOLVED | C:72,85–90,126–133,160 replaces call graphs with definition and forwarding signals, permits useful helpers and requires a cited behavioural fault. |
| N1 | RESOLVED | C:138–140 separates roster, capture and quarantine references (A:102,150–156). |

## BLOCKING

1. **Required fixtures contradict the gates.** C:68,193,204 requires success at every cutoff and refusal one higher. Eight duplicate lines already fail (C:64), while 96% statement coverage must pass with other conditions met (C:78–80). Specify 7 pass and 8 fail for duplication, limit and limit plus one for maxima, and immediately below and at the floor for minima, including mutation (C:98). Hold the baseline fixed and test the ratchet separately.

2. **Collection and coverage can give false assurance.** C:31–42,72–83 compares function names with collection and trusts raw Z2a observations. One collected parameter case can stand for several, collection does not prove execution, and recomputing percentages cannot detect altered hit data. A forged file supplied before launch differs from a result altered during the run. Require an independently bound frozen case inventory and terminal outcomes for every expected case. Specify the trusted source of coverage observations and probe in-run tampering and omitted cases. Where in-process evidence cannot be authenticated, narrow the guarantee explicitly and retain independent Z2b checks for mandatory behaviour (A:133, I:18,23).

3. **The ratchet loses occurrences.** C:64–66,111,117–119 collapses two identical offending statements in one function into one set member. Adding a second identical suppressed statement therefore need not change the set. Deleting a separator can also create an eight-line copy with no changed head line. Match each base occurrence at most once using diff-mapped locations and directive scope. Compare windows spanning deletion boundaries too. Add denial fixtures for both cases.

4. **Coverage can miss the actual edit.** C:74–83 does not say whether editing only a continuation line of a multiline condition changes the statement and its outgoing arcs when the reported source line stays unchanged. A diff alone also cannot establish executable opportunities. Map changed spans to policy-derived executable statements and branch sources, distinguish an unexecuted file from absent measurement, and specify the first product PR's floor when the base has no package. Test a continuation-only edit with an uncovered exit.

## SHOULD-FIX

1. **Preserve typing scope.** A:125 covers Python sources. C:50 specifies only package errors and C:60 lists ANN401 without defining the intended typing strength. Retain whole-source checking, pin modes by layer and state whether nested or aliased public `Any` is allowed. If the narrower lint rule is intentional, document its limits and assign the remaining API check to review.

2. **Make release scoring meaningful.** C:94–98 credits timeouts as kills and divides by zero if all generated mutants are invalid. Require a positive eligible denominator for a scored run, record timeouts separately without kill credit, and fail an exhausted run budget. Pin generation scope and reconcile generated, invalid and completed counts.

3. **Clarify permanent exceptions and baseline movement.** C:15–21,104 and A:163,167 require expiry yet rely on approval without expiry. Define an explicit permanent value under signed approval in both contracts. C:23,124,185 should distinguish automatic advancement after merge from a discretionary reset under architecture §8.

4. **Keep review effort proportional.** C:126–133,156,167 requires a justification and disposition for every changed definition, including routine edits. Keep the list as context and require individual dispositions for new boundaries, forwarding and other actual abstraction signals. This keeps the solo review focused without another tool.

## NIT

1. R:42 still points to §§6–7 for entry and staging. Update to C:187–204 (§§7–8). Qualify policy references as architecture §8 since C:202 is now the toolchain. Correct C:119 so only incomplete collection fails, and point C:72 to §1 for exceptions.

VERDICT: CHANGES
