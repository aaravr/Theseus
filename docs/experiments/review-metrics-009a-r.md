# Review metrics · 009a-R ledger remediation

Per-review data collected for research (Z0, 2026-12-28). Codex coded in read-only sessions; Claude reviewed in fresh Goldfish sessions. This is one increment, n = 1, and not comparative evidence. The definitions are as in `review-metrics-009b.md`.

## Coding

| Session | Tokens | Latency | Commands |
|---|---|---|---|
| Codex tests X1–X11 | 33,834 | 1 min 43 s | 4 reads |
| Codex code R1–R7 | 46,993 | 2 min 10 s | 5 reads |

## Review (round 1; no repair used)

| Dimension | Verdict | Cost | Latency | Output tokens | Blocking / should-fix / nit | Distinct contribution |
|---|---|---|---|---|---|---|
| Correctness | GO | $0.83 | 2 min 19 s | 14,187 | 0 / 0 / 5 | A contract-preservation proof by reading. It showed X1/X2 catch a "copy with `tuple(log)`" fix and that X11 can't isolate the parser. |
| Security | GO | $0.60 | 1 min 46 s | 9,972 | 0 / 0 / 2 | M1 and L1 closure confirmed. There is no TOCTOU window, the codec accepts only canonical input, and the hand-built-`Facts` `tzinfo` path was noted. |
| Craftsmanship | GO | $1.11 | 3 min 44 s | 22,200 | 0 / 1 / 7 | The full metrics table. Four functions sit at CC 8, with no headroom. **S1:** strict typing would fail, and the easy fix (`isinstance`) would reopen M1. The 590-line module was found cohesive. |

**Overlap.** All three dimensions independently flagged the new `typing` import, which contradicts the brief's wording. Correctness and security each flagged the `apply` docstring's exception list. Only craftsmanship found the strict-typing defect.

**Confirmed and false positives.** Nothing has been confirmed by a repair, because none was needed. No finding has been disputed, so there are no false positives so far.

There is one measurement discrepancy: Codex estimated `_parse_at` at CC 7, while the craftsmanship reviewer counts 8 (the generator `for`). Both are within the maximum.

**Human interventions.** Z0 approved the scope and the roles. The run needed no intervention.

**Elapsed time.** From approval (`7779a56`, about 22:30Z) to static acceptance (`0ee95d3`) took about 15 minutes.

## Status

Statically accepted at `222bb3b`, and recorded as done in `0ee95d3`. Executable verification and assurance admission are pending. Craftsmanship S1 is an open, non-blocking ledger obligation.
