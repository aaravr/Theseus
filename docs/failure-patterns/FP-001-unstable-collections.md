---
id: FP-001
title: Unstable collections at domain boundaries
status: active
first_seen: 2026-12-28
---
# FP-001 · Unstable collections at domain boundaries

**Pattern.** A domain function accepts a collection that is typed or documented as a `tuple`, but doesn't enforce it, and then reads it more than once: once to validate or verify it, and again to use it. If the input is a generator, an iterator, a mutable list or a `tuple` subclass that overrides `__iter__`/`__contains__`, the two reads can see different contents. The check passes on one view and the decision acts on the other.

**Typical effect.** Fail-open. An exhausted iterator looks empty, and a hostile subclass shows the checker something other than what the user of the collection sees. The annotation doesn't help, because nothing enforces it at runtime.

**Remedy.**
1. Require `type(x) is tuple` at the boundary and raise `TypeError` before reading any element. Don't accept subclasses.
2. Validate and use the same exact tuple.
3. Write regression tests with a generator, an iterator, a list and a hostile tuple subclass that records whether it was read, and assert that it wasn't.

`isinstance`, `cast` or copying with `tuple(x)` are not substitutes: they admit subclasses or run caller code.

## Occurrences

| Where | What could fail open | Finding | Remedy | Regression tests |
|---|---|---|---|---|
| Ledger `fold`, `append`, `verify_internal`, `verify_anchored` | Integrity verification: `fold(iter(log))` returned `EMPTY`, and a subclass could get one chain verified while a different one was decoded | 009a-successor security assessment M1 (`79e58b1`), rated material in `009a-successor-ledger-obligations.md` §3 (`9705064`) | 009a-R R1 (`222bb3b`, branch `feature/009a-ledger-remediation`), accepted at `0ee95d3` | X1 iterator exhaustion and X2 tuple subclass in `drafts/assurance/ledger/tests/test_ledger_remediation.py` (`83ea73f`) |
| Routing `choose` (009c) | Author exclusion: an exhausted `coders` generator makes a former coder eligible as reviewer, which is self-review | 009c brief round 1: correctness S3 and craftsmanship S1 (`3e58338`) | Mandatory addendum A1 (`docs/increments/009c-acceptance-addendum.md`), implemented in `bf96cab` (`routing.py:265-268`) and accepted in round 1 | R12 in `drafts/assurance/routing/tests/test_routing.py` (`782b8e8`, `:550-647`) |

**Residual.** 009c's `config` is trusted as validated (RT-3, security N1). A `RoutingConfig` subclass, or one mutated with `object.__setattr__`, is outside A1's scope, so the composition root must build it only through the normal constructor.

**Third occurrence (009d security round 1, B1).** 009b's `policy.evaluate`/`decide` enumerates `controls` without an exact-tuple check (`policy.py:168-183`). A generator holding `PauseRequested()` pauses one call, then a second call sees it exhausted and proposes a launch. That is a Z0-pause bypass. It is recorded as policy obligation **PO-1**, and the accepted policy is not changed. 009d guards it at the use-case boundary (`next_step` raises `TypeError` unless `type(controls) is tuple`), with regression test `test_c5_unstable_controls_cannot_hide_a_pause`. All four inputs are rejected. The generator and iterator are shown unconsumed, and the hostile subclass is shown with iteration and length unread (indexing is not instrumented). The plain list is shown rejected only. This precision was raised by all three round-2 reviews.

| Where | What could fail open | Finding | Remedy | Regression tests |
|---|---|---|---|---|
| Policy `evaluate`/`decide` (009b), reached through 009d `next_step` | The Z0 pause: unstable `controls` hide `PauseRequested` | 009d code round 1, security B1 | 009d boundary check, then closed at the component by 009-R2 R2-A (`6f4668e`; three Codex GOs) | `test_c5_unstable_controls_cannot_hide_a_pause` (009d); P13 (`e5f81eb`) |

**Related constraint.** The ledger's open strict-typing obligation (009a-R craftsmanship S1) must not be "fixed" with `isinstance`, because that would reopen this pattern.

**How to use this entry.** Brief authors and reviewers check every collection-typed parameter of a domain function against this pattern. Add a row whenever it recurs.
