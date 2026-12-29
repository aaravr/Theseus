# WP1 repair implementer notes (Codex), verbatim

- **Implementer:** Codex, `codex exec -s read-only`, running read-only commands only. Tokens used: 13,485.
- **Output applied verbatim** by the operator, with an allowlist of `OPERATING.md` only.

---

NOTES:
- Repaired line 23 — Restored test-first verbatim after R6 (S4).
- Repaired line 25 — Restored the prohibition against weakening or deleting a test, a check or this file to make `make check` pass, verbatim (S4).
- Repaired line 31 — Restored the dated craftsmanship acceptance requirement verbatim after the implementer paragraph (S4).
- Original lines 47–48 — Removed unsupported R13 and one adjacent blank line (B1), as directed by Z0 item 1. R14 retains its number and wording at repaired line 53.
- Independently verified all nine quoted passages against their named sources by read-only inspection. `0ba2cd7:OPERATING.md` lines 20, 22 and 23 establish the coding scope, test-first requirement and original prohibition. On `origin/feature/009e-runtime-cycle`, `docs/reviews/009e-approval-z0.md:451` preserves test-first requirements, `docs/experiments/egm-001-009a-successor.md:80,100` establishes the policy date and craftsmanship requirement, and `docs/increments/009d-application-coordinator.md:144` corroborates that requirement. On `origin/feature/008-verification-obligations`, `docs/decisions/0006-008-decomposition.md:14` corroborates test-driven cycles. Local `docs/hygiene/z0-authority-2026-12-29-repairs.md:15` expressly authorises all three restorations.
- Found no concrete inaccuracy in the proposed wording. The explicit `make check` referent preserves the original purpose clause without restoring an execution instruction.
- Declined all other changes, including renumbering, changes to README.md and unrelated round-1 findings, because they fall outside the authorised repair.
- Read-only implementation output only. No files written, tests run, `make` invoked or repository code executed. Independent confirmation remains outstanding.