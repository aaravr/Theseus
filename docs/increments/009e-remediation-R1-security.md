# 009e security remediation R1: store acquisition and commit acknowledgement (S1, S2)

**Status:** authorised by Z0 (2026-12-29, `009e-approval-z0.md`, § security remediation). Specification by the operator; Codex implements; Claude Goldfish reviews.

**Nature:** owner-prioritised hardening of two **non-blocking** should-fix findings from the first-pass static GO at `85904b9` (`009e-code-round1-claude-security.md`, S1 and S2; correctness NIT-2 is the same defect as S1). This is **not** a repair of a blocking defect and **not** a retrospective change to the round-1 verdicts. `85904b9` stays the original first-pass static acceptance record.

**Baseline:** brief `df40fd1`, addendum A1 `7c55c8a`, implementation `b90b049`, tests `18370d7`. All four pinned components are unchanged.

## R1.1 Port contract: no substantive change

Both fixes enforce return values that the accepted contract already fixes exactly. They add no port, no result type, no halt reason and no public behaviour for a conforming store.

| Contract text (brief `df40fd1`) | What R1 enforces |
|---|---|
| `acquire() -> Lease \| Busy` (§ Ports); `Lease(epoch: int)` is frozen | Only an exact `Busy`, or an exact `Lease` whose `epoch` is an exact `int`, is accepted |
| "The release sits in a `try/finally` that is entered immediately after `acquire` returns a `Lease`" (§ Lease lifecycle) | The `try/finally` is entered only for a validated `Lease`. A non-lease value gets no release, because none was acquired |
| `append(...) -> AnchorOk \| StoreConflict`; on success "it then returns the new `AnchorOk(length + 1, record.digest)`" (contract item 3) | Only an exact `StoreConflict`, or an exact `AnchorOk` equal to that value, is accepted |
| A port return of the wrong type is an adapter defect and raises `TypeError` (FP-001, § Store reads; E7, E11) | The same rule now applies to `acquire` and `append` |

A conforming store behaves exactly as before, so E1–E12 are unaffected.

## R1.2 S2: validating the acquisition result

In both `start` and `AdvanceIncrement.run_once`, the result of the single `store.acquire()` call is classified **before anything else touches it**:

1. **`type(result) is Busy`:** `start` returns `StartHalted("busy")` and `run_once` returns `BusyResult()`. Nothing is read, appended or released, as before.
2. **`type(result) is Lease`, then `type(result.epoch) is int`:** the result is a valid lease token, and the existing `try/finally` is entered immediately (§ Lease lifecycle unchanged). The exact-type check on the outer value comes first, so a `Lease` subclass is rejected without any attribute access. `bool` and `int` subclasses fail the epoch check.
3. **Anything else** (including `None`, a `Busy` or `Lease` subclass, a `Lease` whose epoch is not an exact `int`, or another port marker such as `StoreConflict()` or `Released()`): raise `TypeError`, **before** the `try`. Nothing is read, appended or run. The clock and the controls are not read. **`release` is not called**, so an unvalidated token is never passed back to the store.

**Consequence, accepted:** if a defective store has in fact granted a lease internally while returning a malformed value, that grant is not released by the application. It ends no later than the store-defined deadline (A1.1). This is the same position as a raising `release` (A1.2).

**What R1 does not establish:** the application cannot check freshness or monotonicity of epochs. Its state is fresh on every cycle, so it has nothing to compare against. Those remain store obligations (contract item 2), enforced by the fenced commit.

## R1.3 S1: validating the commit acknowledgement

In `_persist`, after `ledger.append` has produced `updated`, the reply of the single `store.append(lease, anchor, updated[-1])` call is classified as follows. `expected_ack` is `AnchorOk(len(updated), updated[-1].digest)`, the exact acknowledgement contract item 3 specifies.

1. **`type(reply) is StoreConflict`:** `Halted(store_conflict)`, as before.
2. **`type(reply) is AnchorOk`, then `type(reply.length) is int` and `type(reply.head) is str`, then `reply == expected_ack`:** a recognised acknowledgement. The returned state uses that value as the new anchor.
   - The exact-type checks come first, so the equality comparison is between exact `int`s and exact `str`s only. An `int` or `str` subclass with an overriding `__eq__` cannot spoof the comparison.
3. **Wrong type** (including `None`, `False`, `NotHeld()`, `Released()`, a `StoreConflict` or `AnchorOk` subclass, or an `AnchorOk` whose fields are not an exact `int` and `str`): raise `TypeError`.
4. **Exact types but any other value** (for example the stale `expected` anchor echoed back, a wrong length or a wrong head): raise `ValueError`.

In cases 3 and 4, the exception propagates through the existing `finally`, which attempts the release of the **validated** lease exactly once (§ Lease lifecycle unchanged). It follows that an unrecognised acknowledgement can never lead to any of these:
- **runner invocation**: the `Assigned` commit raises inside `_dispatch` before `run`;
- **advancement of local runtime state**: no later append, no recovery result and no dispatch follows a failed commit in the same cycle;
- **a false success report**: no `StartOk` for `Started`, and no `Ran` for an outcome.

**Non-claims:**
- Acknowledgement validation shows only that the store's reply conforms to the contract. It does **not** prove that the record is durable. Durability remains the store's contractual obligation, and a store that returns a well-formed, correct `AnchorOk` without committing cannot be detected by any check on the reply.
- An unrecognised reply does not prove that nothing was stored either. Whatever is durable is established only by a later cycle's read and `verify_internal`. If an `Assigned` was in fact stored, a later cycle recovers it as one `crash`, through the existing E3 path.

## R1.4 Acceptance tests (written before production code)

These go in a **new** file, `drafts/assurance/application/tests/test_cycle_hardening.py`. `test_cycle.py` (E1–E12) is not modified. Observation is by test-side doubles that wrap or subclass `InMemoryLedgerStore` and record every port call; no test touches private fake state. Each malformed case is parametrised over the values listed.

**E13, acquisition (S2), for both `start` and `run_once`:**
- **(a) Positive controls:**
  - an exact `Lease` from the fake proceeds: `start` gives `StartOk(anchor)`, then a `run_once` gives the literal `Ran(...)`. Each lease is released exactly once;
  - an exact `Busy` gives `StartHalted("busy")` and `BusyResult()`, with zero reads, appends and releases, the runner not called, and the clock and controls not read.
- **(b) Malformed results**, each → `TypeError`: `None`; `Busy` and `Lease` subclass instances; an object that only has an `epoch` attribute; `Lease(True)`; `Lease("1")`; `Lease(1.0)`; `Lease(n)` where `n` is an `int` subclass; `StoreConflict()`; `Released()`.
  - For each: zero reads, appends and releases; the runner is not called; the clock and the controls are not read; the store's records are unchanged.
  - `release` is never called with the malformed value.
- **(c) An instrumented `Lease` subclass** counting `__getattribute__` (with external counters) → `TypeError` with zero instrumented calls.

**E14, commit acknowledgement (S1), at each of the four commit points:** `Started` (in `start`), the recovery `crash`, `Assigned` (dispatch) and `Outcome` (completion). Each test double scripts the reply of exactly one chosen `append` call. Variants: the record is first committed by the real fake and then the reply is replaced, and the record is not committed at all.
- **(a) Positive controls:**
  - the fake's own exact `AnchorOk` proceeds, giving the literal `StartOk`, `Ran` or `Held` result as in E1 and E3;
  - an equal but distinct `AnchorOk` object proceeds, which shows equality is by value and not identity;
  - an exact `StoreConflict` gives `Halted(store_conflict)` or `StartHalted("store_conflict")`, as before.
- **(b) Wrong type**, each → `TypeError`: `None`; `False`; `NotHeld()`; `Released()`; a `StoreConflict` subclass instance; an `AnchorOk` subclass instance; `AnchorOk(True, …)` where the expected length is 1; an `AnchorOk` whose `length` is an `int` subclass with `__eq__` always returning `True`; an `AnchorOk` whose `head` is a `str` subclass with `__eq__` always returning `True`.
- **(c) Exact types but the wrong value**, each → `ValueError`: the `expected` anchor echoed back; a length off by one; a head that differs.
- **(d) For each case in (b) and (c), the prohibited downstream actions are asserted not to occur:**
  - **`Started`:** no `StartOk`.
  - **Recovery `crash`:** no `Assigned` append, and the runner is not called.
  - **`Assigned`:** the runner is not called, and no outcome append is attempted.
  - **`Outcome`:** no `Ran`, and the runner is called exactly once.
  - **In every case:**
    - no further `append` is attempted after the scripted one;
    - the validated lease is released exactly once, and the store has no valid lease afterwards.
- **(e) Recovery after a stored but unrecognised `Assigned` acknowledgement:** the next cycle stores exactly one `crash` for it and proceeds as in E3. The literal store contents and runner calls are asserted.

## R1.5 Scope, gates and review

- **Production change:** `drafts/assurance/application/cycle.py` only. `ports.py`, `config.py` and `adapters/fakes.py` are unchanged, as are the components and `test_cycle.py`.
- **Tests:** the new `test_cycle_hardening.py` only. It is committed before the production change.
- **Operator deterministic gates** (AST only, as in round 1):
  - scope;
  - the E8 import allowlist and forbidden calls;
  - A1.5 rules 1–6;
  - §5 metrics;
  - confirmation that `test_cycle.py`, `ports.py`, `config.py`, `fakes.py` and the components are byte-identical to `b90b049` and `18370d7`.
  - If `cycle.py` exceeds 400 lines, the reviewers make a cohesion assessment (§5).
- **Review:** one bounded independent static review round in fresh Claude Goldfish sessions: correctness, security and craftsmanship. It covers R1 **and its impact on previously accepted 009e behaviour** (E1–E12). A CHANGES verdict stops the work; no repair is authorised.

## R1.6 Restrictions (unchanged)

- No agent executes the candidate or the tests. No executable verification, no assurance admission, and no merge into develop or main.
- CO-4, CD-1 and PO-2 are unchanged. RT-3 is **not** executably verified or independently admitted.
- The craftsmanship findings and nits are deferred and tracked separately (`docs/increments/009e-deferred-obligations.md`). They are not in R1's scope.
