# Review metrics · 009d application coordinator

Per-review data collected for research (Z0, 2026-12-28). Claude coded. Codex reviewed in fresh read-only sessions. This is one increment, n = 1. The definitions are as in `review-metrics-009b.md`.

| Review | Verdict | Tokens | Latency (parallel) | Blocking / should-fix / nit |
|---|---|---|---|---|
| R1 correctness | GO | 21,070 | ~41 s | 0 / 1 / 1 |
| R1 security | **CHANGES** | 19,487 | ~41 s | **1** / 0 / 0 |
| R1 craftsmanship | GO | 20,608 | ~41 s | 0 / 1 / 1 |
| R2 correctness | GO | 24,996 | ~41 s | 0 / 0 / 1 |
| R2 security | GO | 19,012 | ~41 s | 0 / 0 / 1 |
| R2 craftsmanship | GO | 22,970 | ~41 s | 0 / 0 / 1 |

## What each review uniquely contributed

- **Security**, the dimension Z0 required: **B1**. The accepted 009b policy never checked that its `controls` container is an exact tuple, so a generator could hide a Z0 pause on a later call. This is FP-001's third occurrence. It was missed by every earlier 009b review (two brief rounds plus a confirmation, and two code rounds, each covering correctness and craftsmanship) and by 009d's correctness and craftsmanship reviews. It was fixed at 009d's boundary and recorded as policy obligation PO-1.
- **Correctness:** found that C8's contrasting case changed two inputs at once.
- **Correctness and craftsmanship together:** both found that C2's positive case was masked by a cooldown.
- **All three, in round 2:** each found the same overstatement in FP-001's evidence wording.

## Outcome

- **Confirmed:** all round-1 findings, fixed in `0345af3` and recorded as resolved in round 2.
- **False positives:** none.
- **Elapsed time:** about 23:18Z (approval `6de3c05`) to about 23:26Z (acceptance `f34b64f`), roughly 8 minutes including the repair.
- **Human interventions:** Z0's approvals, and Z0's mid-run instruction on mailbox alerts. No operational failures occurred.

**Research note:** the security dimension found a defect that the accepted sibling component's own correctness and craftsmanship reviews never asked about. The defect sits at a composition boundary. That supports keeping security in scope for composition increments. It is one observation, not evidence of comparative effectiveness.
