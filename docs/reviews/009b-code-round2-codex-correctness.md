# 009b code review — Correctness, round 2

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`) over a scratch input folder: brief, approval record, baseline (d13eabe), implementation diff c761677..5188be0, repair diff 600cad0..5188be0, commit-order log, candidate files in full, the round-1 report for this dimension, and `ledger.py` (fb781b7) as the referenced read-only contract (disclosed). Commands run (audited): three read-only `ls`/`cat`/`grep`/`sed`/`wc` calls. Tokens: 22,372. Run 2026-12-28T22:32:28Z–22:33:21Z (both in parallel). Evidence: `~/theseus-evidence/codex-logs/codex-009b-code-r2/`. Recorded verbatim below; the operator did not filter it.

---

## Round-1 disposition

| Finding | Disposition | Evidence |
|---|---|---|
| B1 — P12 literal `Evaluation` oracle | Resolved | `files/test_policy.py:435–442` independently checks both evaluations against the correct six-field literal. |
| S1 — P5 attempt-count preservation | Resolved | `files/test_policy.py:229,243–247` adds a reachable timeout history with both attempt fields nonzero. |
| S2 — P12 provider renaming | Resolved | `files/test_policy.py:448–453` preserves provider identity relationships and asserts `Launch(CODER, 3)` independently for both histories. |
| S3 — Pending statuses | Resolved | `approval.md:40–41` explicitly records executable verification and assurance admission as pending. |
| N1 — Redundant representation assertion | Resolved | `files/test_policy.py:137–149` retains the exact lifecycle sequence without the `repr` dependency. |

## Repair regression review

**No correctness regression identified.**

The revised `_attempts` implementation (`files/policy.py:212–218`) initializes every step to zero, increments only attempt charges and returns counts in ledger step order. It preserves the previous calculation, including empty histories, steps without charges and historical exhaustion. Ledger assignment ownership and step uniqueness justify the dictionary indexing (`files/ledger.py:199–226`).

The remaining production changes are documentation only. The test changes strengthen the specified assertions without altering their expected behaviour.

## Specification conformance

| Area | Assessment | Evidence |
|---|---|---|
| Imports, constants, enums and configuration | Conforms | `files/policy.py:13–71` |
| Frozen controls, evaluations and decisions | Conforms | `files/policy.py:74–136` |
| Exact-class validation, first-error indexing and cumulative grants | Conforms | `files/policy.py:155–180` |
| Outcome classification and all six evaluation fields | Conforms | `files/policy.py:186–247` |
| Decision rows 1–13 and precedence | Conforms | `files/policy.py:253–325` |
| Purity, permitted ledger access and provider independence | Conforms | `files/policy.py:13–325` |

The assignment lookup and last-outcome lookup are total over the specified ledger projections. An incomplete step reaching the launch calculation has a closed final assignment because the open-assignment guard has already passed.

## Acceptance tests

| Test | Assessment | Evidence |
|---|---|---|
| P1 lifecycle | Conforms | `files/test_policy.py:137–149` |
| P2 repair | Conforms | `files/test_policy.py:155–174` |
| P3 attempts | Conforms | `files/test_policy.py:180–193` |
| P4 failover | Conforms | `files/test_policy.py:199–220` |
| P5 pause | Conforms | `files/test_policy.py:225–247` |
| P6 controls | Conforms | `files/test_policy.py:253–272` |
| P7 overlap | Conforms | `files/test_policy.py:277–297` |
| P8 counts | Conforms | `files/test_policy.py:302–343` |
| P9 capacity | Conforms | `files/test_policy.py:107–113,349–354` |
| P10 config | Conforms | `files/test_policy.py:360–373` |
| P11 imports | Conforms | `files/test_policy.py:378–426` |
| P12 determinism | Conforms | `files/test_policy.py:432–455` |

The projection helper (`files/test_policy.py:61–104`) produces reachable ledger states for the supplied histories. P9 alone uses synthetic states and overrides only `next_assignment`.

The decision literals and all 13 outcome-delta cases agree with the specification. The repaired P12 evaluation correctly derives one repair from CHANGES, zero failovers, a failover limit of four from F=3 plus one grant, zero current and historical attempts, and an unpaused state.

The tests distinguish the specified positive and denial cases, including historical exhaustion, cumulative grants, invalid subclasses, overlapping decisions and the inclusive capacity boundary.

## Done-when

| Criterion | Assessment | Evidence |
|---|---|---|
| 1. Tests committed before production code | Met | `candidate-log.txt:1–14` records `edb8c4f` before `3214fca`. |
| 2. Implementation interval scope | Met | `candidate.diff:1,332` contains only the two permitted implementation files. The remaining log entries are review bookkeeping under the supplied review instructions. |
| 5. Verification and admission pending | Met | `approval.md:40–41` explicitly records both statuses. |

## Findings

**BLOCKING:** None.

**SHOULD-FIX:** None.

**NIT:** None.

All five round-1 correctness findings are resolved. This is a static correctness GO only. No code, tests, linters or builds were executed. No files were modified. Executable verification and assurance admission remain pending.

VERDICT: GO