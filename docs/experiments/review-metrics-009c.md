# Review metrics · 009c provider routing

Per-review data collected for research (Z0, 2026-12-28). Codex authored and coded in read-only sessions. Claude reviewed in fresh Goldfish sessions. This is one increment (n = 1). The definitions are as in `review-metrics-009b.md`.

## Authoring and coding (Codex)

| Session | Tokens | Latency | Commands |
|---|---|---|---|
| Brief authoring | 35,051 | 1 min 33 s | 4 reads |
| Tests R1–R12 | 21,764 | 2 min 06 s | 3 reads |
| Code | 27,153 | 1 min 06 s | 4 reads |

## Reviews (Claude Goldfish)

| Review | Verdict | Cost | Latency | Output tokens | Blocking / should-fix / nit |
|---|---|---|---|---|---|
| Brief correctness | GO | $0.76 | 3 min 24 s | 20,153 | 0 / 4 / 3 |
| Brief craftsmanship | GO | $0.54 | 1 min 38 s | 9,135 | 0 / 1 / 7 |
| Code correctness | GO | $0.59 | 2 min 29 s | 14,039 | 0 / 1 / 2 |
| Code security | GO | $0.49 | 1 min 40 s | 9,383 | 0 / 0 / 2 |
| Code craftsmanship | GO | $0.47 | 1 min 43 s | 10,170 | 0 / 1 / 4 |

## What each review uniquely contributed

- **Brief correctness and brief craftsmanship** both independently found the unstable-collection bypass of author exclusion (FP-001). Z0 made the fix mandatory (A1, R12). After that, every code dimension confirmed R12 holds.
- **Code correctness:** RT-1, two check-order pairs left untested.
- **Code security:** RT-3, config trust. It also checked the reflected-`__eq__` route by reading and found it unreachable.
- **Code craftsmanship:** RT-2, the contract docstrings, and the silent fall-through in `_apply`.
- **Shared:** correctness and security both flagged the R9 "custom tzinfo" fixture as not hostile, and correctness and craftsmanship both flagged the R11 non-empty assertion.

## Outcome

- **Confirmed:** A1 was confirmed by implementation and review.
- **False positives:** none disputed.
- **Elapsed time:** about 10 minutes from approval (`cb4a595`) to static acceptance (`f8d063f`), with no repair.
- **Human interventions:** Z0 approved the roles and made A1 mandatory. No intervention was needed during the run.
- **Operational failures:** none. `< /dev/null` is used on all background Codex sessions since OF-001.

## Status

Statically accepted at `bf96cab`, recorded in `f8d063f`. Executable verification and assurance admission are pending. RT-1, RT-2 and RT-3 are open, non-blocking obligations.
