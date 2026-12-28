# 009-R2 approval record

**Z0's decision, 2026-12-28, quoted verbatim:**

> 2. Approve targeted remediation of PO-1 in the 009b policy itself. The pause invariant must hold at the policy's public boundary, not only when called through the coordinator. Add appropriate regression tests.
>
> 3. Approve narrowly scoped remediation for CO-3, RT-1 and RT-2. Preserve exact-type validation while correcting strict typing. Do not weaken an integrity control to satisfy a type checker.
>
> 4. Address RT-3 at the appropriate runtime configuration construction and validation boundary. Do not duplicate domain validation or claim that frozen Python objects constitute a security boundary.
>
> 5. Preserve independent author/reviewer separation for each remediation. Use the existing bounded review policy. Integrate the remediated revisions into the feature integration branch and identify affected downstream acceptance evidence requiring confirmation.
>
> 9. Keep all components statically accepted only. No merge into develop or main.
>
> Post meaningful milestones and blockers to the coordination mailbox. Stop and escalate when the approved authority or review budget is exhausted.

**Author/reviewer separation:**

| Item | Coder | Reviewer | Dimensions |
|---|---|---|---|
| R2-A (PO-1) | Claude | Codex | correctness, security, craftsmanship |
| R2-B (CO-3) | Codex | Claude | correctness, security, craftsmanship |
| R2-C (RT-1, RT-2) | Codex | Claude | correctness, craftsmanship |

The R2-C dimensions are a proposal by the operator: the item is tests and docstrings only, with no behaviour change.

**Budget:** each item gets at most two rounds with one repair. A second CHANGES escalates to Z0.

## Downstream acceptance evidence requiring confirmation after integration

| Evidence | Affected by | Why | Confirmation needed |
|---|---|---|---|
| 009b acceptance (`670a044`; P1–P12 at `5188be0`) | R2-A | `policy.py` changes at its boundary | Covered by R2-A's own reviews. P1–P12 are unchanged. |
| 009a-R acceptance (`0ee95d3`; X1–X11, `test_ledger.py`) | R2-B | `ledger.py` is restructured for typing | Covered by R2-B's own reviews. Contract preservation must be shown against `222bb3b`. |
| 009c acceptance (`f8d063f`; R1–R12) | R2-C | Docstrings and added tests only | Covered by R2-C's reviews |
| **009d acceptance (`f34b64f`; C1–C8)** | R2-A, R2-B | 009d composes the changed policy and ledger. Its `controls` guard becomes redundant with the policy's own check, which counts as duplicated validation. | **Yes: one bounded static confirmation** that C1–C8 and the 009d contract still hold over the remediated components. Removing the redundant guard needs separate approval. **Not yet authorised: decision for Z0.** |
| FP-001 occurrence records | R2-A | The policy row moves from "open" to "fixed at the component" | Bookkeeping update |

## Code review GOs

### R2-A (PO-1): statically accepted, round 1, no repair

Candidate `6f4668e` (tests `e5f81eb`, code `6f4668e`, coder Claude). Three fresh Codex Goldfish, quoted verbatim:
1. Correctness (`docs/reviews/009-r2a-code-round1-codex-correctness.md`): "**BLOCKING:** None." … "VERDICT: GO"
2. Security (`…-security.md`): "No residual FP-001 bypass was identified within the R2-A contract. The policy enforces PO-1 independently of the coordinator." … "VERDICT: GO"
3. Craftsmanship (`…-craftsmanship.md`): "The production change is confined to the guard and its documentation." … "VERDICT: GO"

**PO-1 is closed at the component, by static review.** Executable verification is pending.

### R2-B (CO-3), R2-C (RT-1, RT-2)

Pending.
