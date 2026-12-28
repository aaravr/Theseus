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

### R2-B (CO-3): statically accepted, round 1, no repair

Candidate: tests `3f59419`, then code `959c8b8` (Codex). Three Claude Goldfish reviews, recorded verbatim (`009-r2b-code-round1-claude-*.md`):

1. Correctness: no blocking or should-fix findings. NITs N1 (the typing test checks only `type(encode(...)) is bytes`) and N2 (the `_wire_*` checks are redundant with `_valid` and only partly exercised). "VERDICT: GO"
2. Security: no blocking or should-fix findings. NIT-1 (the `str` key type of the decoded dict is asserted, not checked; not reachable) and NIT-2 (the subclasses are shown rejected, not shown unread). "VERDICT: GO"
3. Craftsmanship: **SHOULD-FIX S1**. `_wire_event` constructs events positionally, which restates field order a second time. A later reorder of two same-typed fields would fail closed by locking out the whole ledger, with the wrong reason. NITs N1–N4. "VERDICT: GO"

**CO-3 is closed at the component, by static review.** Executable verification is pending.

**New obligation CO-4, from R2-B craftsmanship S1:** construct events by keyword in `_wire_event`. It isn't repaired here, because a GO round starts no repair round. It is recorded for Z0's disposition.

### R2-C (RT-1, RT-2): round 1 CHANGES; one repair (within the approved budget)

Candidate: tests `b9f8d78`, then docstrings `b61749e` (Codex).

**Operator scope gate.** Before review, the operator compared the ASTs with docstrings stripped. They differed: the change is not docstrings only. The candidate was committed as produced, and the failure was stated in the commit subject. The reviewers therefore saw that statement in `candidate-log.txt`, so their reviews were not blind to it.

Two Claude Goldfish reviews, recorded verbatim (`009-r2c-code-round1-claude-*.md`):

1. Correctness: **BLOCKING B1**. `_apply` lost its `cooldown` parameter, but the caller still passes four arguments and the body still reads `cooldown`, so `choose` raises `TypeError` on any valid control entry. The fix is to restore the signature. NITs N1 (the RT-1 positive control doesn't isolate the instant fault) and N2. "VERDICT: CHANGES"
2. Craftsmanship: **BLOCKING B1** (the same defect, out of scope). NITs N1 (the same as correctness N1) and N2 (the docstring repeats the identifier regex). "VERDICT: CHANGES"

**Repair 1** goes to the same coder (Codex). Its scope is B1 only, plus optionally the N1 test hardening within the tests-only scope. A second CHANGES escalates to Z0.

**Repair 1:** `ad800e1` (Codex) restores the `cooldown: timedelta` parameter in `_apply`. It is a one-line change. N1 was deferred by the coder, on the grounds that R9 already covers the isolated naive instant. The operator AST gate now passes: `routing.py` matches `959c8b8` once docstrings are stripped. Evidence: `codex-009r2c-repair1/`.

### R2-C (RT-1, RT-2): statically accepted, round 2 after one repair

Two Claude Goldfish reviews, recorded verbatim (`009-r2c-code-round2-claude-*.md`):

1. Correctness: B1 is resolved, and the repair introduces nothing new. NITs: N1 says the intermediate commit `b61749e` is known to be broken, so integration must not cherry-pick or bisect onto it alone. N2 says Done-when 4 needed recording; it is recorded below. "VERDICT: GO"
2. Craftsmanship: B1 is resolved. NITs N1 and N2 carry over from round 1, and no change is requested. "VERDICT: GO"

**RT-1 and RT-2 are closed at the component, by static review.** Executable verification and admission are pending for R2-A, R2-B and R2-C. The remediation branch is to be integrated as a whole merge. The broken intermediate commit `b61749e` must never be cherry-picked alone.
