---
status: todo
round: 1
---
# 009-R2 · Targeted component remediation (uncredited)

**Authority.** Z0's decision of 2026-12-28 (`docs/reviews/009-r2-approval-z0.md`). Each item below is a separate candidate. Each has its own coder, its own reviewer from the other provider, and the existing bounded review policy: at most two rounds with one repair. A second CHANGES escalates to Z0.

**Branch.** `feature/009-r2-remediation`, from the integration branch `feature/009d-application-coordinator` at `cb28225`. After acceptance, the remediated revisions are integrated back into that branch. Nothing goes into `develop` or `main`.

**Standing rules.**
- No agent executes repository code or tests.
- No push, PR or publication by an agent.
- Static acceptance only.
- Never weaken an exact-type or integrity check to satisfy a type checker (FP-001).

## R2-A · PO-1: pause invariant at the policy's public boundary

**Roles:** coder Claude (the 009b coder), reviewer Codex. **Dimensions:** correctness, security, craftsmanship.

- **Rule.** `policy.evaluate` and `policy.decide` raise `TypeError` unless `type(controls) is tuple`. They raise before any element is read and before the facts are read.
  - The pause invariant then holds at the policy's own boundary, whoever calls it.
  - Element validation is unchanged: unknown controls and pause/resume order still give a typed `Rejected`.
- **Tests (P13, written first)**, each with a positive control and a denial:
  - An exact `(PauseRequested(),)` gives `Wait(z0_pause)` from `decide`, the same `paused=True` from `evaluate`, and the same result on a repeated call.
  - A generator, an iterator, a `list` and a hostile tuple subclass, each holding `PauseRequested()`, raise `TypeError` from both functions.
  - The generator and iterator are shown unconsumed.
  - The hostile subclass instruments `__iter__`, `__len__` and `__getitem__`, and is shown unread.
  - The list is shown rejected.
- **Scope:** `drafts/assurance/policy/policy.py` and `drafts/assurance/policy/tests/test_policy.py` only. P1–P12 stay unchanged.

## R2-B · CO-3: ledger strict typing

**Roles:** coder Codex (the ledger coder), reviewer Claude. **Dimensions:** correctness, security, craftsmanship, since the ledger is elevated risk.

- **Goal.** Make the annotations in `ledger.py` hold under a strict type checker (`mypy --strict` semantics; it isn't run, because no execution is allowed). Behaviour, the public contract, canonical bytes, digests and rejection precedence don't change.
- **Constraints:**
  - Keep every exact-type check (`type(x) is C`).
  - No `isinstance` on caller input.
  - No `cast` that hides an unchecked type.
  - No `Any`.
  - No `# type: ignore`.

  Permitted means:
  - explicit positive exact-type branches ending in a fail-closed default;
  - `typing.final` on classes, so that exact-type narrowing is sound;
  - `TypeGuard` functions whose body is the exact-type check;
  - explicitly typed constants in place of `get_args`.
- **Tests:** `test_ledger.py` and `test_ledger_remediation.py` are the behavioural oracle and stay unchanged. Add a small new test file only if it is needed to show that subclass rejection still holds wherever narrowing changed.
- **Scope:** `drafts/assurance/ledger/ledger.py`, plus optionally a new file `drafts/assurance/ledger/tests/test_ledger_typing.py`.

## R2-C · RT-1 and RT-2: routing check-order tests and contract docstrings

**Roles:** coder Codex (the routing coder), reviewer Claude. **Dimensions:** correctness, craftsmanship.

- **RT-1, tests only:**
  - A history entry that is invalid in both provider and instant gives `invalid_provider` at that index, before `invalid_time`.
  - A second entry with an invalid instant gives `invalid_time,1`, not `time_regression` and not `TypeError`.
  - Each test has a positive control.
- **RT-2, docstrings only:** add or complete the public contract docstrings named in 009c code review craftsmanship S1:
  - `Role`, `WaitReason`, `RejectReason` (that member order is the check order), `Chosen`, `Wait`;
  - `RoutingConfig`: it raises `ValueError`, and states the identifier rule;
  - the three events: construction doesn't validate, `choose` rejects.

  There is no behaviour change.
- **Scope:** `drafts/assurance/routing/routing.py` (docstrings only) and `drafts/assurance/routing/tests/test_routing.py` (added tests only).

## Not in this increment

- **RT-3** belongs at the runtime configuration construction boundary. It is handled in the runtime increment brief (009e).
- Simplifying 009d's now-redundant `controls` guard. That needs separate approval (see the downstream list in the approval record).

## Done when (each item)

1. The tests, where required, are committed before the code.
2. The item touches only its stated scope.
3. Every required review dimension returns GO, recorded verbatim.
4. Executable verification and admission are recorded as pending.
