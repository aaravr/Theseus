# 009c · Mandatory acceptance addendum A1 (Z0, 2026-12-28)

This addendum is part of the approved 009c brief (`docs/increments/009c-provider-routing.md`, approved at `45eff93`, reviews at `3e58338`). Where they differ, the addendum wins. It was added by the operator at Z0's direction and is not a brief repair round. It comes from both round-1 brief reviews: correctness S3 and craftsmanship S1.

## A1 · Exact containers at the routing boundary

- **The rule.** `choose` requires `type(coders) is tuple`, `type(history) is tuple` and `type(role) is Role`.
  - Anything else raises `TypeError` before any element is read: generators, iterators, lists, tuple subclasses (including ones that override `__iter__` or `__contains__`), and the ledger's role string `"reviewer"`.
  - This is a programming error at the domain boundary, consistent with the ledger's R1 (baseline §3). It is not a typed `Rejected`.
- **Use one snapshot.** Validation and selection use the same exact tuple, and author exclusion (`p not in coders`) is evaluated against it. No other copy or view of the input may be used.
- **Why.** If a collection isn't stable, validation and selection can see different contents. For example, an exhausted generator makes `p not in coders` true for every `p`, so a former coder gets chosen as reviewer, which is self-review. This is failure pattern FP-001 (`docs/failure-patterns/FP-001-unstable-collections.md`), which also covers ledger M1.

## R12 · Regression tests (mandatory, written first with R1–R11)

| Positive control | Denial |
|---|---|
| Reviewer with exact `coders=("codex",)`, an exact empty `history` and an exact `Role.reviewer` → `gemini` | Each of these raises `TypeError` and never returns `codex` or any other choice: `coders` as a generator `(p for p in ("codex",))`, as `iter(("codex",))`, as `["codex"]`, as a plain tuple subclass, and as a tuple subclass whose `__iter__` and `__contains__` hide `"codex"`. `history` as a list, a generator, or a tuple subclass whose `__iter__` yields a different history. `role` as the string `"reviewer"` and as `"coder"`. |

The hostile subclass must record whether its methods were called, and the test asserts they weren't, which shows nothing was read before the rejection.

## Budget, roles and dimensions

- **Roles:** Codex codes in read-only sessions, tests first and then code. Claude reviews in fresh Goldfish contexts.
- **Required acceptance dimensions:** correctness, security and craftsmanship. Z0 added security, which goes beyond the brief's standard-risk classification.
- **Budget:** at most two implementation review rounds with one repair. A second CHANGES escalates to Z0.
- **Independence:** routing stays independent of the execution policy (`drafts/assurance/policy/`), of infrastructure, and of provider-specific implementation details. Provider names appear only as configuration data.

## Other review findings

The remaining round-1 should-fix items and nits are recorded in `docs/reviews/009c-brief-round1-claude-*.md`: correctness S1, S2 and S4, N1–N3; craftsmanship N1–N7. They are recommended, not mandatory. The coder may adopt the test-strengthening ones (correctness S1, S2 and N1–N3) where they agree with the brief. Correctness S4 and craftsmanship N6 (the budget) are resolved above.
