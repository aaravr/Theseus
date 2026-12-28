# 009a-R approval record

**Z0's decision, 2026-12-28, quoted verbatim (items relevant to 009a-R):**

> 3. Approve the bounded 009a ledger remediation scope R1–R7. Prioritise integrity, deterministic replay and the craftsmanship violations. Preserve the existing public contract and avoid speculative refactoring.
>
> 4. Codex implements the ledger remediation and Claude independently reviews it using fresh Goldfish contexts. Require correctness, security and craftsmanship assessment within the existing bounded review policy.
>
> 5. Ensure verification and replay operate on the same immutable record sequence. Add regression tests covering iterator exhaustion, tuple subclasses, unsupported timezone behaviour and the six missing validity cases.
>
> 6. Reduce the complexity of apply() and _valid() through cohesive domain responsibilities, not arbitrary extraction into small helper functions merely to satisfy metrics.
>
> 7. … Ledger remediation may proceed separately, but no component depending on the unresolved ledger defects may receive trusted admission.
>
> 8. Preserve the original 009a GO and all subsequent findings as historical research evidence.
>
> No candidate execution, unattended dispatch, merges, assurance clearance or relaxation of existing containment restrictions is authorised.

**Approved scope:** R1–R7 as recorded in `docs/reviews/009a-successor-ledger-obligations.md` §5, made specific in `docs/increments/009a-r-ledger-remediation.md` (brief by Claude, written to that approved scope; no separate brief review cycle was authorised, so none was run).

**Roles:** Codex codes (`Coded-By: codex`) in read-only sessions, tests first. Claude reviews in fresh Goldfish contexts: correctness, security, craftsmanship. At most two rounds with one repair; a second CHANGES escalates to Z0.

## Code review GOs

Pending.

## Status

Not started. No executable verification, admission or clearance is claimed. The original 009a-successor static GO (`fb781b7`) and all subsequent findings stay unchanged.
