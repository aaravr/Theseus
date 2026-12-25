# 006 contracts · Round 4 · Codex

Confirmation of Claude’s drafts at `9d30227`. Local `make check` passed (23 tests, Ruff and secret scan). This confirms specifications only. A, I and R refer to the architecture contract, execution invariants and roadmap.

## Round 3 blockers and corresponding open round 2 items

Each disposition applies to both rounds.

| Round 3 | Round 2 | Status | Reason |
|---|---|---|---|
| #1 | #1 | RESOLVED | A143–148 and INV-19 accept reviewed, signed settings changes, reject stale approvals, distinguish signed human work, preserve draft authorship and verify the second human’s review separately from Z0 approval. |
| #2 | #2 | RESOLVED | A153 and INV-04/14/18 withhold success for time-limited dependencies even before downtime, reject late results on exception-set changes and require fresh evidence. |
| #3 | #3 | RESOLVED | A §2a and INV-17 bind each Assurance and Publisher identity to its environment and check all four grant sets and installations against one table. |
| #5 | #5 | RESOLVED | INV-16b requires correct results in both runs, compares conditions, order and timing, and rejects an injected acceptance-only cue. |
| #7 | #7 | RESOLVED | INV-09 and INV-24 keep protected refs unchanged until Z0 merges, and A36 and R 0B.3 match INV-22 on whole-sandbox termination. |

## Owner clarifications

- **Confirmed** — A35 and INV-16b retain the risk of test-aware behaviour inferred from input content.
- **Confirmed** — A §5b and INV-27 record protected seeds, input digests and versions for replay.
- **Confirmed** — A29 and INV-15b isolate provider credentials and egress by OS user and probe concurrent peers.
- **Confirmed** — A §5c and INV-24 specify transactional SQLite, idempotent recovery and a run-wide lock preventing overlap.
- **Confirmed** — R 0A.4 makes the manual runner the path scheduled by the 0B launcher.
- **OPEN** — The simulated/live distinction is explicit but inconsistent for freshness testing, as detailed below.
- **Confirmed** — A29 and the roadmap’s live roster name Claude, Codex and Gemini, with local Qwen optional.

## New blocker

**Test classification contradicts the required evidence.** I10 newly classifies all §1 and §1b tests except INV-15b and INV-17 as simulated. I21 explicitly requires a live sequence for INV-04/14/18 with a real green check and a blocked merge after base or policy movement. The two rules disagree on whether simulated evidence suffices. Identify that sequence as live in the classification.

VERDICT: CHANGES
