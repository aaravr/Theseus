# Z0 authority, 2026-12-29: bounded repairs after the WP1–WP3 review milestone (verbatim)

Recorded by Claude (operator). It answers mailbox event 91 and the round-1 outcomes (`docs/hygiene/wp1-outcome.md` at `b8b73e7`; `docs/assessments/wp2-wp3-outcome-round1.md` at `f776526`).

```text
Mailbox event 91 and the three work-package review outcomes are acknowledged.

The writable trusted Git metadata finding is a priority security concern. Preserve its evidence and record its relationship to the previous containment escape without conducting further escape probes.

1. WP1 — Operating instructions

Authorise one bounded repair.

* Remove R13 because it has no accepted source of authority.
* Restore test-first, the prohibition against weakening tests or the operating instructions, and craftsmanship as an acceptance dimension.
* Preserve their original accepted scope and meaning.
* Do not introduce new governance rules.
* Ask the reviewer to propose exact replacement text where appropriate, and verify it against the authoritative sources before applying it.

Obtain one independent confirmation covering accuracy, safety and readiness.

If CHANGES, stop and escalate.

If GO, authorise publication of the documentation-only branch following secret, scope and exact-SHA reconciliation checks, using an ordinary fast-forward where applicable.

Publication is not merge authorisation.

2. WP2 — Environment decision

My preferred direction is a dedicated isolated Linux VM rather than the existing WSL development distribution.

Reassess this choice against the existing accepted architecture, criterion 4, V-01–V-07 and the outstanding VM procedure findings.

Identify the minimum safe route to interim functional verification without claiming full 0A.R acceptance.

Do not introduce a routing or containment exception.

Authorise one bounded WP2 documentation repair and independent confirmation.

For the host remediation:

* Prioritise R-A1 independently of the eventual execution environment.
* Provide the exact proposed configuration changes, affected mounts, expected permission changes, persistence requirements, verification criteria, operational impact and rollback.
* Account for existing Windows ACLs and explicitly verify the effective permissions of trusted Git metadata after remediation.
* Assess R-A2–R-A4 individually, with necessity, dependencies and risks.

Do not apply any host configuration changes or restart WSL.

R-A1 will require separate owner-controlled application after review.

I do not accept residual container-escape risks at this stage.

3. WP3 — Interim execution preparation

Authorise one bounded repair of environment-independent findings.

Prioritise:

* Exact expected test IDs rather than counts.
* Launcher-controlled output collection and verification.
* Evidence ownership and integrity.
* Exact-SHA binding.
* Independent positive and negative controls.
* Explicit failure handling and prevention of false success reports.

Defer environment-specific Podman flags and seccomp finalisation until WP2 establishes the selected environment and its pinned runtime version.

Preserve every outstanding review finding and identify its disposition. Do not mark WP3 accepted while environment-specific blockers remain.

Do not claim that blocking memfd_create and execveat alone establishes containment.

Obtain bounded independent confirmation of the repaired scope. No additional repair is authorised without owner disposition.

4. Branch protection

Independently review the proposal in b8b73e7.

Assess:

* Required pull requests.
* Force-push and deletion restrictions.
* Independent review requirements.
* Dismissal of stale approvals following changes.
* Administrator and automation bypass permissions.
* Required checks once trustworthy verification checks exist.
* Emergency recovery and owner access.

Do not apply settings yet.

Do not represent a required PR alone as independent assurance.

5. Publication

WP1 documentation-only publication is conditionally authorised following independent GO and the prescribed checks.

Hold WP2 and WP3 publication pending owner review.

Preserve all historical review outcomes and failed attempts. No history rewriting.

6. Governance and research

Record the unsourced R13 and omitted rules as specification-authoring defects.

Record the writable Git metadata finding separately as an environmental security defect.

Track repair-induced findings, review effort and owner interventions without retrospectively changing earlier verdicts.

Distinguish portable verification requirements from environment-specific controls.

009e remains frozen at baae83d. DO-22 remains open. CO-4, CD-1, PO-2 and RT-3 retain their dispositions.

7. Stop conditions

Stop after the authorised bounded repairs, independent confirmations and conditional WP1 publication.

Report exact SHAs, remaining blockers, review outcomes and decisions required.

No candidate execution, test execution, infrastructure reconfiguration, WSL restart, containment exceptions, branch-protection changes, independent assurance admission, legacy automation reactivation or merges are authorised.
```

## Operator's reading (not a verdict)

- **"Ask the reviewer to propose exact replacement text" (WP1).** A fresh Claude Goldfish session (Claude is the 009-rotation reviewer provider) proposes the text, quoting each source verbatim. The operator checks mechanically that every quoted passage exists in its source. Codex, the implementer, applies the repair. A different fresh Claude session then gives the single confirmation. The proposing session is not the confirming session.
- **Where the security defect is recorded.** The writable-Git-metadata defect is recorded on the WP2/WP3 branch, which is held. It is not on the WP1 branch, which will be published. It describes an unremediated weakness of the owner's workstation, and the repository is public. Publishing it waits for Z0's review.
- **Push refspec.** The WP1 branch's upstream is configured to `develop` (`branch.docs/operating-instructions-correction.merge=refs/heads/develop`). Any publication therefore uses an explicit refspec to `refs/heads/docs/operating-instructions-correction`, never a bare `git push`.
