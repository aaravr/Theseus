# 009a brief review · Round 1 · Codex

## Summary

The split is sound. 009a has one purpose and leaves retry policy, pause handling and provider routing to later increments. Assignment identity, unconditional no-push, candidate diff scope and per-function assertions resolve the corresponding round 2 findings. Replay determinism remains partly unresolved.

Approval is blocked by an undefined initial projection, incomplete decoding and verification contracts, and acceptance cases whose expected results depend on unspecified histories.

Static review only of `c5f3645..HEAD`. No repository code, tests or builds were executed. No files or statuses were changed.

All line references below are to `docs/increments/009a-state-event-ledger.md` unless otherwise stated.

## BLOCKING

### B1. The initial projection and first accepted event are undefined

**Evidence:** lines 72–83, 89–99, 120, 137, 196.

`append` validates against `fold(log)`, so even the first append requires `fold(())`. The brief gives initial values for `next_assignment` and `current_step`, but leaves `increment`, `config_digest` and `last_at` undefined before `Started`.

Rule 2 rejects “Any event before a `Started`”. L9 repeats that wording. Taken literally, it rejects the first `Started` itself. L9 also overlooks the higher-priority `malformed` rejection for invalid events before startup.

**Change:** Define the complete empty `Facts`, including absent startup fields and empty collections. Specify that a well-formed first `Started` initializes them, that rule 2 applies only to well-formed non-`Started` events, and that time comparison requires an existing `last_at`. Give L9 all three startup cases with exact results.

### B2. Canonical decoding and verification have no complete deterministic error contract

**Evidence:** lines 56–62, 96, 120–137, 188–190.

A correctly chained record can contain invalid UTF-8, invalid JSON, duplicate keys, an invalid timestamp or a valid event encoded with noncanonical whitespace. `verify_internal` correctly ignores those semantic issues, but `fold` does not specify whether to reject them, normalize them or propagate decoder exceptions. Two implementations can therefore disagree about the same intact log.

The digest formula also uses `ascii(seq)` and `ascii(prev)` without defining them as byte encodings. Python's `ascii()` returns a string representation and adds quotes around string values.

Finally, `verify_anchored` lacks an exact error return shape and sequence convention for anchor failures. L3 implies length precedes head when both differ, but the normative rule does not explicitly establish that precedence.

**Change:** Define strict decoding, timestamp syntax and canonical byte comparison. Map invalid or noncanonical payloads to `LedgerRejection(malformed, seq)` after successful integrity verification. Specify decimal ASCII sequence bytes and unquoted ASCII previous-digest bytes. Define anchored success and failure values, including diagnostic positions and internal-integrity, length, head precedence. Add fixed denial fixtures for these cases.

### B3. L6 and L7 require incompatible results unless their starting histories are supplied

**Evidence:** lines 66–68, 100–105, 193–194.

L6's positive history ends with assignment 3 open. At that point, reusing assignment 2 or requesting assignment 4 gives `assignment_open`, because rule 5 precedes rule 6. Once assignment 3 closes, assignment 4 is the correct next number. The stated gap denial requires a different prefix.

L7 says a further assignment to an incomplete step is accepted. An incomplete step can be below `current_step` after a failed outcome followed by advancement to a new step. Rule 7 rejects returning to that earlier step. An incomplete step can also have an open assignment.

**Change:** Give each denial an explicit starting prefix, timestamp and assignment number. For L6, test reuse of 2 and skipping to 4 immediately after assignment 2 closes, before assignment 3 opens. Restrict L7's positive retry to the current incomplete step with no open assignment. Include advancement past an incomplete step and rejection of a subsequent return.

## SHOULD-FIX

### S1. Complete the projection and immutability assertions

**Evidence:** lines 72–83, 170–172, 191–193.

L5's listed expected facts omit the increment, configuration digest, last timestamp, step roles, assignment histories and outcomes. Equality between two folds cannot detect a consistently incorrect projection. L4 checks frozen field assignment, but mutable nested collections can still allow previously returned facts to change.

**Change:** Provide the complete expected projection for G. Specify immutable nested collections, unique first-seen coder identities and outcomes only for closed assignments. Require a subsequent accepted event to leave the earlier projection unchanged.

### S2. Strengthen the integrity and precedence controls

**Evidence:** lines 96–109, 132–137, 189–196.

L2 leaves the inserted record and its expected failure position unspecified. No case directly exercises `time_regression` as the winning rejection or equal timestamps as an accepted boundary. L5 establishes semantic failure on an intact chain, but does not establish that a later integrity error takes precedence over an earlier semantic error.

**Change:** Fix the insertion position and record contents. Add equal-time acceptance, isolated time regression, and a log containing an early semantic violation followed by a later integrity failure. Assert the exact first diagnostic in each case.

### S3. Reconcile the test import boundary with L10

**Evidence:** lines 152–165, 197.

The production allowlist excludes `ast`. Tests “may also import `pytest`”, which leaves unclear whether they may import `ast`, filesystem helpers and the ledger modules themselves. L10 requires an AST probe over production files.

**Change:** Explicitly permit the test-only imports needed for source inspection and importing the implementation. Require the probe to inspect a nonempty production module set and retain both permitted and forbidden fixtures.

## NIT

### N1. Keep the completion wording consistent with bundle-only handoff

**Evidence:** lines 45–50, 218–219; `docs/architecture-contract.md:40`.

The execution section expressly prohibits agent pushes and requires bundle-only handoff. The completion phrase “or as Z0 directs” introduces unnecessary ambiguity about handoff methods. The future execution condition also deserves an explicit reference to the standing authorisation requirement.

**Change:** Retain bundle-only agent handoff throughout and clarify that any future agent execution requires separately applicable authority. The present brief grants none.

---

The ledger remains appropriately uncredited. Its internal verification limitations, draft location and separation from provider execution are sound. I found no present authorisation for agents to execute repository code, push, create PRs or publish status. The unresolved issues concern the ledger's deterministic contract and acceptance criteria. No repair round is authorised. 009a remains blocked.

VERDICT: CHANGES