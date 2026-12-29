# Failure patterns

A lightweight record of failure patterns that independent review has **validated**: found, confirmed and fixed with regression tests. It isn't a learning system. Each entry is one structured file. Nothing here is automated.

| ID | Pattern | Validated occurrences |
|---|---|---|
| [FP-001](FP-001-unstable-collections.md) | Unstable collections at domain boundaries | 3: ledger M1, routing A1, policy PO-1 |

## Applicability check (Z0, 2026-12-28)

Run this check by hand, with the result recorded in the brief or review record:

- **For every new increment brief:** before review, against each validated pattern. The brief author does it, and the brief reviewer checks it.
- **For existing components:** whenever a new pattern is validated or an occurrence is added.

**FP-001 check.** For each public function that takes a collection (as a parameter, or as a collection-typed field of a parameter), record:
1. Does it require an exact `tuple` (`type(x) is tuple`) before reading any element?
2. Does it read the collection more than once, or in more than one place?
3. Is there a regression test with a generator, an iterator, a list and a hostile subclass, each shown unread?
4. If the answer to 1 is no, is the input produced only internally? Where is that precondition documented?

**Result codes:** *guarded* (1 and 3 hold); *internal* (4 holds and is documented); **open** (neither).

## FP-001 applicability, existing components

This operator check is by reading at `6f4668e`, plus R2-B and R2-C in progress. No execution was used. Rows marked open are candidates for Z0 and are not yet validated by an independent review.

| Component | Function and collection | Reads more than once | Result | Evidence |
|---|---|---|---|---|
| Ledger | `fold`, `append`, `verify_internal`, `verify_anchored`: `log` | yes (verify, then decode) | guarded | 009a-R R1; X1, X2 |
| Ledger | `apply`: the tuple fields of `facts` | yes | internal | Precondition "EMPTY or ledger-produced Facts" (R5 docstring) |
| Policy | `evaluate`, `decide`: `controls` | once per call, but a call can hide a pause | guarded (R2-A, under review) | P13 |
| **Policy** | `evaluate`, `decide`: the tuple fields of `facts` (`steps`, `outcomes`, `verdicts`) | **yes** (`policy.py:204-302`: `_charges`, `_attempts`, `_approved`, `_last_exit`) | **internal, but undocumented in the component contract.** The module docstring states "a ledger projection", and `Facts` doesn't enforce its field types at construction | Candidate **PO-2** for Z0 |
| Routing | `choose`: `coders`, `history`, `role` | yes (validate, then select) | guarded | A1; R12 |
| Routing | `RoutingConfig.roster` | yes | guarded (exact tuple in `__post_init__`) | R8 |
| Coordinator | `next_step`: `controls` | n/a (passed on) | guarded at 009d, and now also in the policy | 009d C5; R2-A P13 |
| Coordinator | `next_step`: `log`, `routing_history` | n/a (passed on) | guarded by their components | ledger R1; routing A1 |
| Coordinator | `facts.coders` passed to routing | routing reads it twice | guarded (routing checks the exact tuple, and `fold` produces it) | A1 |

**Candidate PO-2, not validated, recorded for Z0.** The policy reads the `facts` collections several times. A hand-built `Facts` whose `steps` is a generator would be read inconsistently. In every current composition `Facts` comes from `ledger.fold`, which produces exact tuples, so the current risk is internal only. Fixing it means either:
- documenting the precondition on `evaluate` and `decide`, or
- enforcing exact tuples for the `Facts` fields, either in the ledger's `Facts` construction or at the policy boundary.

That is a design choice for Z0.
