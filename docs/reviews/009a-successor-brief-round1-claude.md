# 009a-successor brief review · Round 1 · Claude

## Scope and method

- **Under review:** `docs/increments/009a-successor-ledger.md` at be99680, written by Codex and committed verbatim. The diff is `0ba2cd7..be99680`.
- **Compared against:** the permanently blocked `docs/increments/009a-state-event-ledger.md` and its two Codex reviews, all on `feature/009a-state-event-ledger` at bdbe728.
- **Context:** `OPERATING.md`, `docs/architecture-contract.md` (§2 rules, §5, §8) and `docs/execution-invariants.md` (INV-05, 10, 26).
- **Method:** a static review only. No repository code, tests or builds were executed, no provider was run by the reviewer, and the brief was not edited.

**Independence, disclosed.** Claude wrote the blocked 009a rules that this successor carries forward. The successor document itself, and its three corrections, are Codex's. This review therefore checks Codex's restatement and corrections, but it is not independent of the original rule set. Codex's two earlier reviews remain the independent assessment of those carried-over rules.

## Summary

The brief does what Z0's instruction of 2026-12-28 asks:
- It is based on develop 0ba2cd7, is self-contained, and carries the accepted 009a rules forward unchanged in meaning.
- It makes the three corrections:
  - strict UTF-8 strings;
  - fixed integer bounds that don't depend on the interpreter's conversion limit;
  - an unambiguous collection rule covering `StepFact.assignments`.
- Each correction has exact literal fixtures, and I traced every one against the rules.
- I found no path to agent or provider execution, pushes, PRs or publication, and no assurance claim.

There are no blocking findings: one should-fix and one nit.

## Corrections checked

| Correction | Where | Assessment |
|---|---|---|
| Strict UTF-8 strings | Lines 29, 73, 76, 153, 177; L12 (lines 543–576) | **Resolved.** Validity requires `v.encode("utf-8", errors="strict")` for every string, enforced the same way by `apply`, `encode` (before serialisation) and `decode` step 5. Python's `json.loads` turns the escape `\ud800` into a lone-surrogate `str`, so step 5, not step 1, is the stage that rejects it. That is what line 177 says. Raw surrogate bytes (`b"\xed\xa0\x80"`) fail at step 1. Both routes give `malformed`. |
| Fixed integer bounds | Lines 30, 65–66, 72, 78, 174; L12 (lines 578–634) | **Resolved.** The range is 1–2,147,483,647, inclusive. When `json.loads` is given a custom `parse_int`, it passes the raw digit string to it and doesn't convert the number itself, so checking the token's length and its lexicographic order (for 10-digit tokens) happens before any conversion. Validity compares numerically, so `10**5000` is rejected without any string conversion, and `encode` validates before `json.dumps`. The same bytes therefore give `malformed` whatever the conversion limit. Negative and zero tokens fail the first-digit rule, consistent with the range. |
| Collection rule | Lines 31, 89; L4 (lines 424–426) | **Resolved.** Collections, including nested ones, are tuples whose elements are frozen dataclasses, strings or integers, and `StepFact.assignments` is named explicitly as `tuple[int, ...]`. This removes the contradiction Codex flagged as S4 in 009a round 2. |

## Fixtures traced

Every expected result below was derived by hand from §§1–5:
- **L12 maximum-integer rows:**
  - From `F1`, the event `Assigned(…, 2147483647, 1, …)` reaches rule 6 (`assignment_sequence`): rule 5 doesn't apply, and 2147483647 ≠ 1.
  - The event `Assigned(…, 1, 2147483647, …)` reaches rule 7 (`step_sequence`), because `current_step` is 0.
  - The event `Outcome(…, 2147483647, …)` reaches rule 10 (`unknown_assignment`), because 2147483647 ≥ 1.
  - The `A`, `S` and `O` byte pieces are in sorted key order and match `encode`.
- **L12 above-bound and oversized rows:** all are `malformed` at rule 1, and at decode step 2.
- **L12 surrogate rows:** `malformed` at seq 1 and at seq 0 respectively. Rechaining raw bytes needs no string encoding, so those logs pass `verify_internal`.
- **L1 payloads 0–2:** in sorted key order, with `"verdict":null`.
- **L6, L7, L8 and L9:** each starting prefix and expected reason follows the rule precedence. The explicit `F3`, `fold(P6)` and L7 field values match the effects listed in §2.

## SHOULD-FIX

### S1. The string positive controls are ASCII-only

**Evidence:** lines 543–548 (L12 positive control), lines 352–362 (L1), and line 178 (the canonical check rejects `\u` escapes where `ensure_ascii=False` would emit the character).

Every accepted string in the fixtures is ASCII. Some implementations would wrongly reject every non-ASCII string, or encode with `ensure_ascii=True`. Such an implementation passes every positive control, yet it breaks the rule at line 73 or the canonical form at line 158.

**Change:** The coder should add the following, as part of the written-first tests:
- a positive control with a valid non-ASCII string, for example `provider="é"`, encoded as the raw UTF-8 bytes `\xc3\xa9`, and accepted by `apply`, `encode`, `decode` and `fold`;
- a denial with the same value spelled `"\u00e9"`, which `decode` rejects as `malformed` because it fails the canonical check.

Both expected values follow directly from §4, so this needs no change to the brief's rules.

## NIT

### N1. One change is not listed in "Changes from 009a"

**Evidence:** lines 27–33, and lines 661–662 ("Done when" items 4 and 5).

In the blocked 009a brief, item 4 ended "Handoff is by git bundle, or as Z0 directs". Here it reads "Agent handoff is by git bundle only", and item 5 adds "under separately applicable authority. This brief grants no execution authority."

These are Codex's own round 1 N1 suggestion from 009a. They tighten the rule, and they agree with contract §2 ("Agents hand work over only as git bundles"). But Z0 asked for only the three corrections, and this fourth change isn't declared.

**Change:** none needed for approval. Record it as a disclosed, stricter, contract-aligned change. The coder and the code reviewer should treat the bundle-only wording as binding.

## Scope and authority

- **Scope:** §§1–5 and "Out of scope" contain no 009b material (counters, limits, holds, statuses, `decide`) and no 009c material (eligibility, roster, cooldowns, quarantine).
- **Location:** `drafts/assurance/ledger/`, as Z0 decided (D-a2), with both import allowlists.
- **Execution and publication rules** (lines 47–54 and 644–662):
  - no agent executes repository code or tests;
  - `make check` is suspended;
  - agents never push, open PRs or publish anything;
  - handoff is by bundle only;
  - "done" means statically reviewed with execution deferred.
- **Claims:** the brief claims no invariant and no assurance credit (lines 636–642).
- **Roles:** after a GO, the coding and code-review roles are Z0's decision (line 650). This review assigns none.

VERDICT: GO
