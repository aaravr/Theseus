# 009a-successor · Acceptance status and regression obligations

**Recorded by Z0's decision of 2026-12-28.**

## Status

| Kind | State |
|---|---|
| Static review acceptance | **Accepted.** Code review round 1 gave GO (`009a-successor-code-round1-claude.md`, fb781b7). Front matter `status: done` means statically accepted only. |
| Executable verification | **Pending.** Nothing has been executed. Z0 has not authorised running the code or the tests yet. Whether the tests pass is unknown. |
| Formal assurance admission | **Pending.** It hasn't been admitted under any approved assurance revision. The increment is uncredited, with no containment clearance and no V-obligation closure. |
| Security and craftsmanship Goldfish assessment | Not part of round 1, because the baseline came later. The structural-quality report is recorded separately (`009a-successor-structural-quality.md`). |

The existing containment restrictions stay in force.

## Ledger-specific regression obligations (RO-1 to RO-6)

Both antagonistic Goldfish in round 1 found validity rules in brief §1 that the code implements (`ledger.py`) but **no test exercises**. A wrong implementation that skipped any of them would still pass the suite.

These obligations belong to the **ledger**. They are not to be absorbed into 009b or 009c. They are discharged only by a change to the ledger's own tests, under a separately approved ledger increment or repair.

| ID | Untested rule (brief §1) | Code |
|---|---|---|
| RO-1 | `at` year must be 2000–9999 | `ledger.py:161` |
| RO-2 | `role` ∈ {`coder`, `reviewer`} | `ledger.py:174-175` |
| RO-3 | `exit_class` ∈ {`ok`, `semantic_failure`, `quota`, `auth`, `timeout`, `crash`} | `ledger.py:177-178` |
| RO-4 | `verdict` ∈ {`GO`, `CHANGES`, `None`} | `ledger.py:179-181` |
| RO-5 | `config_digest` is exactly 64 characters from `0-9a-f` (only the uppercase case is tested) | `ledger.py:148-160` |
| RO-6 | `increment` is a non-empty string | `ledger.py:148-155` |

Suggested denials, from the round 1 reports:
- `Started(datetime(1999,12,31,23,59,59,tzinfo=timezone.utc), …)`, together with a rechained payload `"1999-12-31T23:59:59.000000Z"`;
- `role="admin"`;
- `exit_class="ok2"`;
- `verdict="MAYBE"`;
- `config_digest="a"*63`;
- `increment=""`.

Each must give `malformed` from `apply`, `MalformedEvent` from `encode`, and `malformed` from `decode` and `fold`.
