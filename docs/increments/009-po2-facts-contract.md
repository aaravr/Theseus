---
status: proposed
round: 0
---
# 009-PO2 · `Facts` collection contract at its construction boundary (uncredited)

**Authority:** Z0, 2026-12-29, item 2: "PO-2: prefer enforcing immutable tuples at the Facts construction boundary rather than relying on documentation alone. Prepare a separate scoped brief covering the collection contract, nested mutability and compatibility implications. No implementation authorised yet."

**Status:** proposed. **No implementation is authorised.** Roles, dimensions and review start await Z0. The operator suggests:
- Codex codes, as the ledger coder.
- Claude reviews correctness, security and craftsmanship. The risk is elevated, because this touches the integrity projection.
- The bounded policy applies.

## Problem (PO-2, from the FP-001 applicability check, `docs/failure-patterns/README.md`)

`policy.py` reads `facts.steps`, `facts.outcomes` and `facts.verdicts` several times in one decision (`policy.py:204–304`). `Facts` (`ledger.py:94–111`) is a frozen dataclass whose collection fields are annotated `tuple[...]`, but it checks nothing at construction. Direct construction is documented as unchecked (`ledger.py:97–98`).

So a caller can build a `Facts` whose `steps` is a generator, a list or a hostile tuple subclass. Each policy read would then see a different or mutated sequence, which is FP-001 inside the policy.
- **Today**, every production `Facts` comes from `ledger.fold` and `ledger.apply`, which build only exact tuples. So this is a precondition, not a reachable defect.
- **The precondition sits only in annotations,** and the policy's public boundary accepts any `Facts`.

## Proposed contract

1. **Collection fields:** in `Facts.__post_init__`, each of `steps`, `outcomes`, `coders` and `verdicts` must satisfy `type(x) is tuple`. Otherwise it raises `TypeError`, before any element is read, following the FP-001 remedy. No copy, `isinstance` or `cast` is used.
2. **Element exactness:** each element must be of the exact declared class:
   - `StepFact` in `steps`, `OutcomeFact` in `outcomes`, `str` in `coders` and `VerdictFact` in `verdicts`;
   - `OpenAssignment` or `None` for `open_assignment`.

   This closes subclass substitution, where a `StepFact` subclass overrides attribute access.
3. **Nested mutability:** `StepFact.assignments` must be an exact tuple of exact `int`. That check belongs to `StepFact.__post_init__`, so it holds wherever a `StepFact` is built.
   - The other nested fact types hold only scalars: `int`, `str`, `bool` and `str | None`.
   - The brief must decide whether their scalar fields are also checked exactly. The operator's suggestion is yes, for `bool` against `int` confusion, provided the cost is accepted (see below).
4. **Explicit non-goals:**
   - **Relational validity is still not checked at construction,** for example ordering, or `current_step` matching `steps`. That stays the ledger transitions' job, as `ledger.py:97–98` documents.
   - The contract makes `Facts` shape-sound, not semantically valid.
   - **Frozen dataclasses are not a security boundary.** `object.__setattr__` can still mutate them in-process, and the contract doesn't claim otherwise.

## Compatibility implications (to be assessed by the brief's reviewers)

- **Ledger transitions:**
  - `_replace(...)` calls `__init__`, and so `__post_init__`, on every accepted event. Checking elements exactly then costs O(n) per transition, so `fold` becomes O(n²) in log length.
  - The brief must choose one of two options:
    - (a) accept that cost, given the bounded increment size;
    - (b) check only container exactness in `__post_init__` (O(1)), and leave element checks to the nested types' own constructors.

    The operator suggests (b): every element is itself a checked dataclass, so element exactness follows from construction. One residual remains: a subclass instance built elsewhere and inserted directly. That is closed by checking `type(e) is StepFact` only at the policy boundary. This is decided in brief review.
- **Tests that build `Facts` directly** must still pass unchanged: `test_ledger.py`, `test_ledger_remediation.py`, `test_ledger_typing.py` and `test_policy.py:99`. All of them build exact tuples by inspection. The brief must list each construction site and show it conforms.
- **Policy:** with the contract in `Facts`, the policy needs no new checks. PO-2 closes at the ledger component.
- **Coordinator and 009e:** no change. They take `Facts` only from `fold`.
- **Exception type:** `TypeError`, matching FP-001 and 009d. It is raised only for directly constructed invalid `Facts`, never for any log `fold` accepts.
- **Canonical bytes, digests and rejection precedence:** unchanged, because `Facts` isn't serialised.

## Acceptance tests (sketch; written first if approved)

- **F1:** each collection field given a generator, an iterator, a list or a hostile tuple subclass raises `TypeError`, and each is shown unread or unconsumed. The positive control is an exact-tuple `Facts`.
- **F2:** `StepFact.assignments` non-tuple and subclass cases give `TypeError`.
- **F3:** a `fold` over a representative accepted log is unchanged, with literal expected `Facts`.
- **F4:** the existing ledger and policy suites are unchanged.

## Scope (if approved)

`drafts/assurance/ledger/ledger.py` (the `Facts` and fact dataclasses only), plus a new `drafts/assurance/ledger/tests/test_facts_contract.py`.
