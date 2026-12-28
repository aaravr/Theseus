# 009a brief review · Round 2 · Codex

## Summary

The revision resolves B1, B3 and S1–S3. B2 is partly resolved. The canonical encoding contract still admits valid events that Python cannot encode as specified, and canonical decoding can depend on the interpreter's integer conversion limit.

Four of Z0's five explicitness requirements are met. The initial projection, digest bytes, verification error precedence and L6/L7 rules are explicit. Canonical decoding remains incomplete.

Static review only of `70d18f1..HEAD`. No repository code, tests, builds or providers were executed. No files or statuses were changed.

All line references below are to `docs/increments/009a-state-event-ledger.md` unless otherwise stated.

## Round 1 disposition

| Finding | Disposition | Evidence |
|---|---|---|
| B1 | Resolved | Lines 87–115, 125–128, 140, 290 define every initial field, startup effects, rejection precedence and the three startup cases. |
| B2 | Partly resolved | Lines 149–204, 282–284, 292 specify strict decoding, digest bytes, diagnostic shapes and verification precedence. The remaining encoding-domain defect is described below. |
| B3 | Resolved | Lines 129–141, 266–278, 287–288 supply distinct starting histories for reuse, gaps, open assignments, retries, advancement and return. |
| S1 | Resolved | Lines 87–115, 259–264, 285–287 specify immutable nested facts, complete expected replay state, closed outcomes, unique coders and preservation of earlier projections. |
| S2 | Resolved | Lines 185–204, 283, 290, 292 fix the insertion diagnostic, equal-time boundary, isolated regression and whole-log integrity precedence. |
| S3 | Resolved | Lines 219–238, 291 explicitly permit test-only imports and require a nonempty production set with positive and negative probe fixtures. |

## BLOCKING

### B2. The valid event domain exceeds the canonical codec's domain

**Evidence:** lines 67–77, 125, 151–168, 174–177, 292.

Two concrete cases remain.

1. `Started(T(0), "\ud800", "a"*64)` satisfies the stated validity rules. Its increment is a nonempty Python string. With `ensure_ascii=False`, the prescribed JSON serialization retains the lone surrogate, and strict UTF-8 encoding raises `UnicodeEncodeError`. Rule 1 permits the event, yet `append` cannot produce its record. Rejecting it as malformed would require an additional validity constraint.

2. `step=10**5000` is an integer in the permitted range. Python's configurable decimal integer conversion limit can cause `json.dumps` and the default `json.loads` integer parser to raise `ValueError`. Consider an intact first `Assigned` payload after startup with assignment 1 and that step written in decimal. With the usual 4,300-digit limit, decoding gives `malformed`. With the limit disabled, the canonical check succeeds and `apply` gives `step_sequence`. The same record bytes therefore produce different replay diagnostics.

The decoder's instruction to map failures to `malformed` handles exceptions but cannot establish deterministic replay across those configurations.

**Change:** Require all event strings to be strictly UTF-8 encodable. Define a fixed, portable integer domain for event fields and enforce it consistently in validation, encoding and decoding, independently of the interpreter's conversion setting. Add literal denial fixtures for an escaped lone surrogate and an oversized decimal integer, alongside accepted boundary values. Specify the corresponding `apply`, `encode` and `fold` results.

## SHOULD-FIX

### S4. The collection constraint contradicts the assignment history type

**Evidence:** lines 87, 98, 109, 262, 287.

The general rule permits only tuples of frozen dataclasses or strings. `StepFact.assignments` explicitly requires a tuple of integers. Both FG and P6 require integer tuples.

The field declaration and fixtures make the intended implementation clear, so this does not independently block approval.

**Change:** Include integers among the permitted immutable tuple elements.

## NIT

No new nit. Round 1 N1 remains outside the authorised repair, as recorded at lines 31 and 324.

## Scope and authority

The revised timestamp format and stated 27-character length agree for the specified year range. The canonical byte comparison covers alternative spellings accepted by the parser. The L6 and L7 histories produce their stated results, and the ordered rejection rules resolve the overlapping cases examined.

Lines 44–57, 142–147, 191–200, 206–222 and 294–312 preserve the separation from 009b and 009c, the draft-only location, the limitations of internal verification and the uncredited status. I found no new authority for agent execution, provider execution, pushes, PR creation or publication, and no new assurance claim.

Under Z0's decision at lines 31–35 and 301, this verdict permanently blocks 009a. No further repair round is authorised.

VERDICT: CHANGES