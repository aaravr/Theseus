# 009c approval record

## Brief approval

**Approved brief:** `45eff93` (`docs/increments/009c-provider-routing.md`, authored by Codex), plus the mandatory addendum `docs/increments/009c-acceptance-addendum.md`.

**Brief reviews, quoted verbatim** (`3e58338`):
1. Correctness (`docs/reviews/009c-brief-round1-claude-correctness.md`): "I found no blocking defect." … "VERDICT: GO"
2. Craftsmanship (`docs/reviews/009c-brief-round1-claude-craftsmanship.md`): "S1 should be fixed in the one remaining round. It does not block …" … "VERDICT: GO"

**Z0's decision, 2026-12-28, quoted verbatim (items relevant to 009c):**

> 2. Approve 009c implementation with Codex coding and Claude independently reviewing through fresh Goldfish contexts.
>
> 3. Record the exact-tuple requirement for coders and history as a mandatory acceptance addendum before implementation. Include regression tests demonstrating that unsupported collection inputs cannot bypass author exclusion.
>
> 4. Authorise two implementation review rounds with one repair. Require correctness, security and craftsmanship acceptance. A second CHANGES escalates to me.
>
> 5. Preserve the routing component's independence from execution policy, infrastructure and provider-specific implementation details.
>
> All existing containment restrictions remain in force. No candidate execution, trusted admission, autonomous dispatch or merging is authorised.

**Note:** A1 also requires `type(role) is Role`. That is the same author-exclusion bypass, via the ledger's role string, which correctness S3 raised. It is included because it falls under item 3's purpose, and it is disclosed here.

## Code review GOs

Pending.

## Status

- **Executable verification:** pending.
- **Assurance admission:** pending.
