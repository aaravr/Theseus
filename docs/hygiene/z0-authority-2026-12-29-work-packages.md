# Z0 authority, 2026-12-29: work packages WP1–WP3 (verbatim)

Recorded by Claude (operator). It answers the 0A.R readiness assessment (`5f3d96f`, local branch `docs/0ar-readiness-assessment`; mailbox event 90).

```text
The decisions on assessment 5f3d96f, mailbox event 90, remain as previously communicated.

Proceed with three bounded work packages:

WP1 — Repository hygiene: implement and independently review the operating-instruction corrections. Prepare branch-protection recommendations separately.

WP2 — Containment preparation: compare remediated WSL against a dedicated isolated Linux VM. Recommend the simplest environment that satisfies the required containment boundary. Do not rely solely on the previously observed Windows-side refusal.

WP3 — Interim functional verification preparation: prepare the exact-SHA export procedure, dependency lock, pinned image, frozen test inventory, independent controls, resource limits and evidence ownership model for baae83d.

WP1 and the planning activities for WP2 and WP3 may proceed in parallel.

Reuse existing accepted architecture and evidence. Avoid reopening settled design decisions or introducing additional governance mechanisms without a concrete failure scenario.

Maintain full 0A.R acceptance as a separate track. Interim functional verification closes none of its outstanding obligations.

009e remains frozen. DO-22 requires resolution or explicit owner disposition before admission. All other existing obligations retain their dispositions.

For each work package, report the deliverable, exact SHA, independent review outcome, remaining risks and owner decisions required.

No candidate execution, infrastructure reconfiguration, containment exceptions, policy changes, pushes, merges or assurance admission are authorised.

Stop at the agreed preparation and review milestones.
```

## Operator's reading (not a verdict)

- **Review budget.** The existing bounded rule applies, as in 009e R1: one independent review round per work package; on CHANGES, stop and escalate without a repair.
- **Roles.** WP1 is an implementation: Codex writes it and Claude Goldfish sessions review it (the 009 rotation, ADR 0002). WP2 and WP3 are preparation documents written by the operator (Claude), so Codex reviews them, which keeps provider separation, as for the 009 briefs.
- **"Policy changes" not authorised.** The WP1 rewrite may restate only rules that are already in force. Every rule it states must trace to an existing record or Z0 directive.
