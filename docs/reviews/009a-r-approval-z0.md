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

Candidate: `222bb3b` (tests `83ea73f`, code `222bb3b`, both by Codex). Round 1, three fresh Claude Goldfish, quoted verbatim:

1. Correctness (`docs/reviews/009a-r-code-round1-claude-correctness.md`): "No blocking findings in the correctness dimension." … "VERDICT: GO"
2. Security (`docs/reviews/009a-r-code-round1-claude-security.md`): "M1 and L1 are closed with no residual bypass I could find, and the new time codec is fixed-position, total and fails closed." … "VERDICT: GO"
3. Craftsmanship (`docs/reviews/009a-r-code-round1-claude-craftsmanship.md`): "**Nothing exceeds a maximum.** E1 (`decode`) and E2 (`verify_internal`) lapse, and no new exception is needed." … "VERDICT: GO"

**009a-R is statically accepted** in all three required dimensions. No repair round was used.

**Open, non-blocking obligations carried by the ledger:**
- Craftsmanship S1: the new annotations would not pass a strict type checker (`ledger.py:213-215`, `:244`, `:58`). The remedy must keep exact-type checks (no `isinstance`).
- Nits recorded in the three reviews, including the new `typing` import that contradicts the brief's "no new import" wording (allowlisted; no boundary effect).

## Status

- **Executable verification:** pending.
- **Assurance admission:** pending. No component depending on the ledger receives trusted admission until it is executably verified.

Statically accepted. No executable verification, admission or clearance is claimed. The original 009a-successor static GO (`fb781b7`) and all subsequent findings stay unchanged.
