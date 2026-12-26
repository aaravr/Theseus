# Phase 1 craftsmanship contract — Codex round 1

Static review of `origin/develop..HEAD`. References below use C for `docs/craftsmanship-contract.md`, A for `docs/architecture-contract.md`, I for `docs/execution-invariants.md` and R for `docs/roadmap.md`.

## Summary

The draft makes Python craftsmanship architectural, separates deterministic checks from judgment and explicitly rejects numerical proof of elegance (C:3–10). The rubric covers all requested qualities, requires reasons and source evidence, and preserves independent rotation and repair limits (C:54–76, I:19–20,32). Lifetime, bound quality records reuse the existing store (C:78–88, A:100–103). Phase 1 entry is in the roadmap and 008 stays unchanged (R:12,42, C:90–105). Policy ownership is clear in intent. Enforcement, regression protection and minimum staging need changes before approval.

## BLOCKING

1. **Changed-code scope misses regressions.** C:17–30,34–36 applies all thresholds to changed code. A new import can close a cycle through untouched modules, a new block can copy an unchanged file, and a test-only change can break frozen behaviour. An aggregate finding count can stay flat while a new violation replaces an old one. A:91–96,122–135 requires broader checks. Specify whole-head architecture, typing impact, security and suite checks, compare duplicates against the full corpus, and identify new findings by rule and affected code across renames. Define which zero-tolerance gates require a clean entry baseline. Bind comparisons to the actual merged base, never an unmerged green PR (A:61).

2. **Coverage and mutation lack reproducible denominators.** C:31–32,38,107–108 gives no branch opportunities for a changed straight-line return. Skipping it can hide untested code, while treating it as unmeasurable blocks valid work. Define separate changed statement and branch ratios, how arcs map to changes, the total metric, precision, inclusion of unimported files and a verified empty target distinct from missing results. For mutation specify the selected population, killed/total calculation, zero mutants, invalid mutants, timeouts and incomplete runs. Require policy-controlled discovery and evidence of complete collection. A high score on a subset cannot establish the threshold.

3. **Policy and exception rules disagree.** C:14,36,44,49–50,95 permits ledger exceptions with expiry and implies tightening can bypass §8. A:147–159,163–167 and I:21 require signed policy changes and withhold success even for an unexpired temporary exception. Define the private authoritative ledger and its relationship to protected public records, apply freshness to all exceptions, and require §8 for tightening too. Explicitly protect the approved craftsmanship contract under A:72. Match suppressions by rule, location and affected code, since moving an existing directive can preserve token counts while hiding a new violation.

4. **The execution boundary is inconsistent.** C:15–16,33–35,96 puts gates generally in Z2a and promises candidate configuration has no effect. A:130–133 reserves tree decisions and inert lock auditing to Z1 and hidden execution to Z2b. A candidate collection hook is executable code (I:23). Specify each zone, policy-owned file and test selection, and how candidate hooks, plugins, ignore files and candidate-written results are excluded from authoritative decisions. Extend I:18's forged-result and incomplete-run probes to every gate on activation, including later gates. Test that dropping a failing test or an uncovered module cannot improve the result.

5. **A bare GO can satisfy the stated admission rule.** C:10,48,54–56,73–74,86 calls missing evidence incomplete but only explicitly forces CHANGES for blocking rows. I:19 checks the captured verdict. Require Z1 to withhold success for missing rows, missing evidence, unresolved concerns, unaddressed abstraction signals or a GO inconsistent with the ratings. Retain the full bound review behind its digest. Add a negative review fixture alongside C:99's trial. Preserve explicit reviewer acceptance of frozen-test changes under A:131,143 and I:23 instead of C:33's unconditional ban. Z1 should flag edits, with weakening judged independently.

## SHOULD-FIX

1. **Keep the toolchain proportional.** A:135–137 schedules mutation and duplication per release and Hypothesis at the state machine. C:30–35,106–110 adds two per-PR tools at the first domain module and lists Hypothesis before its target. Keep release checks, use per-PR review for test strength and a bounded policy comparison for new duplicate blocks, or explicitly amend §6 and justify the added cost with a measured budget. Stage coverage at product code and properties at the state machine. Require first-target fixtures before admission of the introducing PR, since the entry trial can predate all product code (I:64,78).

2. **Finish the rule definitions.** Formatting differences, zero diagnostics, numeric function limits and all-pass suites are observable (C:25–29,34–35). Pin the PL subset and complexity rules explicitly, define physical module lines and changed functions, and specify public exports and resolved nested or aliased `Any`. Define duplicate normalization and whether exactly eight lines triggers refusal. Distinguish runtime from development dependencies and compare declared runtime requirements with the lock so an unchanged lock cannot conceal a new requirement (C:30,36). Use boundary fixtures for each cutoff.

3. **Avoid expensive or misleading proxies.** C:33,46–48,65,69 demands call-graph deltas and implementation counts even though a new split can leave every function below threshold. An unreachable assertion also satisfies a presence check. Prefer a changed-definition list and reviewer justification of new boundaries, forwarding and single-use abstractions. Allow a single-use helper that clarifies a difficult operation. Require evidence that a meaningful behavioural fault fails the test, and define approved helper resolution and detection of newly skipped tests beyond comment tokens.

## NIT

1. C:54 cites A:5 by section for rotation, but A:100–103 describes evidence capture. Cite the roster in `OPERATING.md:9–13` and quarantine in A:152–156 separately from capture.

VERDICT: CHANGES
