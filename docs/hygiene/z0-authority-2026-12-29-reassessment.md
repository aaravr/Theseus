# Z0 authority, 2026-12-29: reassessment after mailbox event 92 (verbatim)

Received in the operator session after mailbox event 92. The text between the rules is recorded exactly as Z0 sent it.

---

Mailbox event 92 is acknowledged.

Do not initiate another conventional WP2/WP3 repair round.

The ten repair-induced blockers, including the false-success paths, demonstrate that the current preparation approach requires reassessment before further implementation.

1. Freeze WP2 and WP3

Preserve 73ca464, 48ef25b, all findings, review records and evidence.

Both packages remain CHANGES and unpublished.

Do not selectively repair only the five incorrect node IDs and the unknown outcome handling while leaving the other verification-integrity blockers unresolved.

2. RF-003 — Complexity reduction experiment

Authorise a read-only independent advisory assessment, not another implementation repair.

Ask Codex to assess whether the seven newly introduced WP3 tools are necessary for the bounded interim functional verification objective.

For each tool, identify:

* The mandatory requirement it satisfies.
* The concrete failure scenario it addresses.
* Whether established tooling or an independently reviewed manual procedure can satisfy that requirement.
* Which assurance claims would be lost by removing it.
* The remaining security and correctness risks.

Propose the smallest safe execution and evidence-collection procedure using established tooling.

Do not weaken existing containment requirements or acceptance criteria.

Distinguish interim functional evidence from adversarial verification and independent assurance admission.

Claude must independently evaluate the proposal against the accepted requirements. Do not apply any changes.

Record this as RF-003, distinguishing complexity reduction from incremental repair. Preserve the original review verdicts.

3. WP2 and R-A1

R-A1 remains unapplied.

Separate trusted Git metadata remediation from candidate execution preparation.

Prepare a concise inventory of the existing integrity prerequisites and the exact unresolved R-A1 findings.

Any future procedure must establish trusted metadata integrity before invoking Git on the affected repository.

Effective Windows ACL acceptance criteria, reliable denial checks and mount verification remain mandatory.

Do not probe the previous escape mechanism.

Retain the dedicated isolated Linux VM as the preferred direction, subject to its unresolved procedure, sealing, evidence-transfer and criterion 4 requirements.

Do not represent a simpler interim procedure as resolving those requirements.

4. Owner decisions

Provide the exact text of E1–E6 and I1-F1, their alternatives, dependencies, consequences and your recommendations.

Do not infer my acceptance of these decisions.

5. WP1

Prepare an owner disposition table for the three confirmation nits and all remaining round-one should-fix findings.

Identify which are material to accuracy, safety or readiness and which can be deferred.

Confirm that the reviewed operating files are byte-identical at the published tip 2ea03dc.

Prepare the proposed documentation-only PR scope and merge prerequisites.

Do not open or merge the PR yet.

6. Branch protection

Authorise one narrowly scoped proposal repair addressing B1–B3:

* Administrator and automation bypass.
* Emergency recovery and owner access.
* Exact-SHA and trusted-identity prerequisites for mandatory checks.

Obtain independent confirmation.

Distinguish immediately applicable baseline protections from the stronger target architecture.

If CHANGES, stop and escalate.

Do not apply GitHub settings or publish the repaired proposal without separate authority.

7. Stop conditions

Stop after the RF-003 advisory assessment, WP1 disposition proposal, exact owner decision inventory and branch-protection confirmation.

009e remains frozen at baae83d.

DO-22 remains open. CO-4, CD-1, PO-2 and RT-3 retain their existing dispositions.

No candidate execution, test execution, infrastructure reconfiguration, WSL restart, containment exceptions, policy changes, pushes, PR creation, merges, assurance admission or legacy automation reactivation are authorised.

Report exact SHAs, findings, review outcomes and remaining decisions through the mailbox.

---

## Operator's reading (not part of the authority)

- **Where the work goes.** The work goes on a new local branch, `docs/z0-advisory-2026-12-29`, cut from the published WP1 tip `2ea03dc`. The WP2/WP3 branch stays frozen at `48ef25b`, with no further commits.
- **RF-003.** RF-003 is advisory. Codex assesses the WP3 tools read-only at `48ef25b`, and Claude evaluates that assessment independently. No file under `docs/verification/interim/` changes.
- **Branch protection.** Claude, who wrote the proposal, makes one repair. A fresh Codex session then confirms it. If the confirmation is CHANGES, the work stops.
- **Nothing outward.** Nothing is pushed and no PR is opened.
