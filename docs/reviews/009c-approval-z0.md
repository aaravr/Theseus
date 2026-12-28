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

Candidate: `bf96cab` (tests `782b8e8`, code `bf96cab`, both by Codex). Round 1, three fresh Claude Goldfish, quoted verbatim:

1. Correctness (`docs/reviews/009c-code-round1-claude-correctness.md`): "**BLOCKING:** none." … "VERDICT: GO"
2. Security (`docs/reviews/009c-code-round1-claude-security.md`): "Author exclusion cannot be bypassed through `coders`, `history` or `role`." … "VERDICT: GO"
3. Craftsmanship (`docs/reviews/009c-code-round1-claude-craftsmanship.md`): "**No unit exceeds a maximum, so no exception is required.**" … "VERDICT: GO"

**009c is statically accepted** in all three required dimensions. No repair round was used.

**Open, non-blocking obligations carried by routing:**

| ID | Source | Obligation |
|---|---|---|
| RT-1 | Correctness S1 | Two check-order pairs are untested: `invalid_provider` before `invalid_time` in one entry, and `invalid_time` before `time_regression` at index ≥ 1 |
| RT-2 | Craftsmanship S1 | Public contract docstrings are missing (`Role`, `WaitReason`, `RejectReason`, `Chosen`, `Wait`, `RoutingConfig` raising `ValueError`, events not validating) |
| RT-3 | Security N1 | `config` is trusted as a validated `RoutingConfig`. The application composition root must build it only through the normal constructor. |

The remaining nits are recorded in the reviews.

## Status

- **Executable verification:** pending.
- **Assurance admission:** pending.
