# 009b brief review — Correctness confirmation, round 3 (owner-authorised exception)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`) over a scratch input folder holding only the round-3 brief, the round-2→3 diff, both round-2 reviews, Z0's exception excerpt, `ledger.py` at fb781b7 and the baseline at 151698d. Candidate: brief at ee8b3cb. Commands run (audited from the log): three `cat`/`grep`/`sed` reads. Tokens: 17,159. Evidence: `~/theseus-evidence/codex-logs/codex-009b-brief-r3/`. Recorded verbatim below; the operator did not filter it.

---

## Round 2 disposition

| Finding | Status | Evidence |
|---|---|---|
| B1 — Fixture construction | **Resolved** | `brief.md:43,150–153,165` permits test-only `datetime`, requires field-for-field reachable ordinary projections, and confines synthetic states to P9 with only `next_assignment` overridden. Consistent with `ledger.py:81–96,158–181,185–254`. |
| S1 — Exact runtime types | **Resolved** | `brief.md:58–64,78–81,162,166` specifies exact control classes and exact integers for configuration and grants. P6 and P10 include subclass rejection cases. |
| S2 — Approval readiness | **Resolved** | `brief.md:12–15,181,186–193` requires the approved commit, verbatim brief approvals and Z0 disposition, separately from subsequent code-review GOs. |
| S3 — P7 precedence | **Resolved** | `brief.md:113–125,163` distinguishes the open coder history, closed coder history with grant, and completed reviewer history with or without grant. All expectations follow first-match precedence. |
| N1 — Acceptance count | **Resolved** | `brief.md:147,157–168,186` explicitly identifies P1–P12 in both acceptance and code-review instructions. |

## BLOCKING

None.

The ordinary fixture requirements agree with `ledger.apply`, including started metadata, assignment sequencing, open-assignment tracking, outcome association, completion and reviewer verdicts. The P9 exception is explicit, narrowly bounded and sufficient to exercise both sides of the inclusive capacity limit.

P7's three `quota` outcomes consume the default failover budget. An open assignment selects row 6. Without that assignment, a grant raises the limit to four and permits row 13. A final reviewer `GO` selects row 5 regardless of the grant. Pause and resume remain consistent throughout.

## SHOULD-FIX

None.

## NIT

**Authorisation wording.** `z0-exception.md:3` expressly limits the repair to B1 and recorded should-fix items, while `brief.md:15` also names both prior N1 findings. The corresponding changes are editorial clarifications of acceptance coverage and standing rules (`brief.md:147,186,188–193`). They introduce no additional substantive requirement. The diff stays within the substantive repair scope, although the brief describes the authorisation slightly more broadly than the supplied excerpt.

## Craftsmanship scope

**SCOPE PRESERVED**

The revision retains the production import boundary, public function signatures, decision structure, domain responsibilities and routing independence. Frozen configuration and flexible helper decomposition directly address craftsmanship S1 and S2. Consolidating standing rules addresses craftsmanship N1. The fixture exception and additional import are test-only.

Exact runtime validation sharpens the existing rejection contract without introducing a new API or architectural dependency. The original repair budget remains explicitly exhausted, and the exceptional confirmation grants no further repair.

Static review only. No code, tests or builds were executed, no network was accessed and no files were modified. Executable verification and assurance admission remain pending.

VERDICT: GO