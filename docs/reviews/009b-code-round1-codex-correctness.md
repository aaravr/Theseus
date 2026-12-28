# 009b code review — Correctness, round 1

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`) over a scratch input folder: brief, approval record, baseline (d13eabe), candidate diff c761677..3214fca, the commit-order log, the candidate files in full and `ledger.py` (fb781b7) as the referenced read-only contract. Inclusion of `ledger.py` goes beyond the brief's list of review materials and is disclosed here. Commands run (audited): four read-only `ls`/`cat`/`grep`/`sed` calls. Tokens: 21,371. Started 2026-12-28T22:30:26Z; an earlier launch at about 21:46Z stalled waiting on stdin, produced no review, and was stopped (logs kept in evidence under `aborted-stdin/`). Evidence: `~/theseus-evidence/codex-logs/codex-009b-code-r1/`. Recorded verbatim below; the operator did not filter it.

---

## Specification conformance

**Production policy conforms to the approved brief.**

- `files/policy.py:13–71` — Imports, constants, enum members and exact-type configuration validation are correct.
- `files/policy.py:74–172` — Frozen control and decision types, exact-class control validation, first-error indexing and cumulative grants conform.
- `files/policy.py:178–232` — All six evaluation fields and the charge matrix are correct, including historical attempt exhaustion and reviewer semantic failures.
- `files/policy.py:238–310` — Decision rows 1–13 preserve the specified precedence and inclusive capacity boundary.

The policy is pure and total over valid ledger projections. The assignment lookup and last-outcome lookup are justified by the ledger invariants (`files/ledger.py:199–253`). No ledger functions are called, and no provider selection or prohibited dependency appears.

## Tests

| Test | Assessment | Evidence |
|---|---|---|
| P1 | Conforms | `files/test_policy.py:137–150` |
| P2 | Conforms | `files/test_policy.py:156–175` |
| P3 | Conforms | `files/test_policy.py:181–194` |
| P4 | Conforms | `files/test_policy.py:200–221` |
| P5 | Coverage weakness | `files/test_policy.py:226–247` |
| P6 | Conforms | `files/test_policy.py:253–272` |
| P7 | Conforms | `files/test_policy.py:277–297` |
| P8 | Conforms | `files/test_policy.py:302–343` |
| P9 | Conforms | `files/test_policy.py:107–113,349–354` |
| P10 | Conforms | `files/test_policy.py:360–373` |
| P11 | Conforms | `files/test_policy.py:378–426` |
| P12 | **Incomplete literal oracle** | `files/test_policy.py:432–449` |

The projection helper (`files/test_policy.py:61–104`) constructs reachable ledger states for the supplied histories, including consistent metadata, providers, coders, outcomes and verdicts. P9 alone uses synthetic states and overrides only `next_assignment`.

The expected decision literals and charge deltas examined are correct. The exceptions concerning test strength are detailed below.

## Done-when

| Criterion | Assessment |
|---|---|
| 1. Tests committed first | **Met.** `candidate-log.txt:1–14` records tests in `edb8c4f`, followed by production code in `3214fca`. |
| 2. Interval scope | **Met.** `candidate-log.txt:7,14` and `candidate.diff:1,317` show only the two permitted policy files. |
| 5. Verification and admission pending | **Not explicitly established.** Both commits say “not executed” (`candidate-log.txt:3,10`). `approval.md:38–40` disclaims verification and admission, but neither record explicitly marks both pending. |

## BLOCKING

**B1 — P12 lacks the required literal `Evaluation` oracle.**

`files/test_policy.py:437–438` compares the second evaluation with the first implementation-generated result. The approved P12 explicitly requires the same **literal** result twice (`brief.md:168`).

A deterministic implementation returning an incorrect evaluation for this history can satisfy both assertions. For example, incorrectly ignoring the grant after a CHANGES verdict would escape this check.

The required expected value for both calls is:

```python
Evaluation(
    paused=False,
    repair_used=1,
    failover_used=0,
    failover_limit=4,
    attempts_in_step=0,
    max_step_attempts=0,
)
```

Assert each evaluation independently against that literal. The existing decision assertions and input snapshots can remain.

## SHOULD-FIX

**S1 — P5 cannot detect pause-induced loss of attempt counts.**

`files/test_policy.py:226–247` compares every evaluation field, but every parametrized history has zero current and historical attempts. An implementation that clears both attempt fields while paused would pass.

Add a reachable history containing a nonzero attempt count, such as a coder timeout, with unpaused decision `Launch(CODER, 1)`.

**S2 — P12 provider renaming changes the provider identity relationships.**

`files/test_policy.py:445–447` compares a single-provider history against a two-provider history. This introduces provider switches alongside renaming. Use matching provider patterns such as `("p1", "p2")` and `("q9", "r8")` to isolate renaming, and assert the literal `Launch(CODER, 3)` for both.

**S3 — Explicitly record both pending statuses before declaring done.**

`candidate-log.txt:3,10`, `approval.md:38–40`, `brief.md:193`. Record executable verification and assurance admission separately as pending in the eventual acceptance record. This is a completion-record issue and requires no production change.

## NIT

**N1 — Redundant representation assertion.**

`files/test_policy.py:150` checks distinct `repr` strings after the exact lifecycle sequence has already been asserted. It adds a representation dependency without strengthening the specified behavioural check.

Static review only. No code, tests, linters or builds were executed. No files were modified. Executable verification and assurance admission remain pending.

VERDICT: CHANGES