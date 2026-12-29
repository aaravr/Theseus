# Branch-protection proposal: independent review (Codex Goldfish)

- **Reviewer:** Codex (`codex exec -s read-only`), a fresh, stateless session in the worktree at `c692cbd`. The proposal's author is Claude (the operator).
- **Under review:** `docs/hygiene/branch-protection-recommendations.md` (`b8b73e7`). Authority: Z0 item 4 (`z0-authority-2026-12-29-repairs.md`). Settings are **not** applied, and no repair is authorised.
- **Command audit:** read-only commands only. No `gh`, network, repository code or setting change. Tokens used: 11,116. Prompt sha256 `f0bbc3577a0fb238f089fddcfa54d8fe93bedbce11b0da7d0f3da33f283fa2e4`.

The review follows verbatim.

---

# Independent review — branch protection

**Revision:** `c692cbd`  
**Proposal:** `b8b73e7`, unchanged at the reviewed revision.

The proposal correctly identifies direct pushes as an immediate risk and acknowledges that shared owner credentials undermine identity separation. However, it omits several controls explicitly requested by Z0 and does not adequately distinguish the interim protection from the target architecture.

## BLOCKING

### B1 — Administrator and automation bypass controls are incomplete

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:13,28,32-37`; `docs/architecture-contract.md:45-60`; `docs/execution-invariants.md:31,41`.

A Publisher App with Contents write could merge a compliant PR without Z0's approval. A session holding sufficiently privileged owner credentials could also alter protection itself. Requiring PRs and enforcing administrator compliance does not establish exclusive merge authority.

Replace line 28 with:

> **Interim limitation.** Required PRs provide a publication record and prevent ordinary direct pushes. They provide no independent assurance or exclusive Z0 merge authority. Sessions holding Z0's credentials may merge PRs or, given sufficient permissions, change protection.
>
> **Target control (0A.5).** Implement contract §2a. Ruleset A has no bypass, including for Z0. Ruleset B restricts updates, with only Z0's administrator role exempt. Grant no bypass to Apps, Actions, deploy keys or other automation. Inventory token permissions and workflow write access. Keep owner credentials outside agent environments.
>
> **Evidence.** Verify grants, installations, bypass lists and effective permissions against §2a. Demonstrate INV-17 and INV-21 on the replica before relying on production protection. Use the documented §2a fallback if necessary.
>
> **Cost.** Separate credentials, replica testing, permission maintenance and drift monitoring.

### B2 — Emergency recovery and owner access are omitted

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:13,30-37`; `docs/hygiene/z0-authority-2026-12-29-repairs.md:86`; `docs/architecture-contract.md:147,165`.

With administrator enforcement enabled, an unavailable required check or mistaken approval requirement could leave the sole owner unable to merge a recovery change. Losing administrative access would compound the problem.

Insert before line 30:

> **Mandatory prerequisite for activation — recovery.** Z0 must retain administrative access independent of agent and automation credentials, with verified account recovery arrangements. Record the expected protection configuration and a recovery procedure before activation.
>
> **Failure scenario.** A broken check, mistaken rule or unavailable reviewer blocks every merge, including recovery changes.
>
> **Evidence.** Demonstrate recovery on the replica with administrator enforcement enabled. Confirm that Z0 can restore the approved configuration, that ordinary direct pushes remain blocked afterwards, and that protection drift is detected. Changes to expected protection settings require the applicable independent review and signed approval under INV-19. Record recovery actions and their outcomes.
>
> **Cost.** Recovery credential custody, a maintained procedure, replica exercises and possible publication downtime. No standing bypass of binding rules.

### B3 — Required checks lack a trustworthy activation criterion

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:17`; `docs/architecture-contract.md:54-60`; `docs/execution-invariants.md:31`; `docs/incidents/2026-12-25-gate-escape.md:13,29-30`.

A check with the expected name could be supplied by an unintended identity. A successful check on an earlier revision could also create false confidence. The proposal correctly defers checks but leaves their activation underspecified.

Replace line 17 with:

> **Required status checks — deferred, mandatory at trusted activation.** No trustworthy verification check currently exists. Candidate execution remains suspended. Requiring an unavailable check would block publication, while trusting a candidate-controlled result would provide false assurance.
>
> At 0A.5 require `theseus-assurance` from Theseus Assurance specifically, on the exact PR head, with the branch up to date. Activate only after INV-17 demonstrates on both replica branches that an identically named check from another identity cannot satisfy protection, the authorised check succeeds, and merge restrictions remain effective. Verify production configuration and grants by read-back.
>
> **Cost.** Trusted verification infrastructure, replica testing, re-verification after relevant changes, merge latency and downtime when verification is unavailable.

## SHOULD-FIX

### S1 — Independent review and stale approvals need explicit treatment

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:13,18`; `OPERATING.md:17-29,40-44`; `docs/execution-invariants.md:32`.

The sole-owner constraint justifies zero required GitHub approvals today. It does not remove independent review requirements. A reviewed PR can subsequently receive an unreviewed change.

Replace line 18 with:

> **Independent review.** Require zero GitHub approvals while Z0 is the only eligible human reviewer. A mandatory second account could prevent owner-authored changes from merging. Retain independent review under OPERATING.md and verify reviewer provenance, verdict and reviewed revision against the proposed merge. A PR alone is not independent assurance.
>
> **Stale approvals.** A change after review can invalidate the verdict. Require renewed review of changed content before merge. When an independent eligible GitHub reviewer becomes available, require at least one independent approval and dismiss stale approvals after new changes.
>
> **Evidence.** Confirm that the review applies to the current revision. Before enabling native approval enforcement, demonstrate on the replica that a subsequent change invalidates approval and blocks merge until renewed.
>
> **Cost.** Reviewer availability, repeated review and possible merge delays.

### S2 — Force-push and deletion evidence is too weak

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:11-13`; `docs/execution-invariants.md:31`.

A configuration read-back alone does not demonstrate effective restrictions across identities. Force-pushing also does not change an existing commit's SHA. It can remove that commit from reachable branch history.

Replace BP1 and BP2 with:

| Setting | Failure scenario | Evidence | Cost |
|---|---|---|---|
| BP1 — Block force pushes | A mistaken or compromised push replaces accepted history and removes reviewed revisions from branch ancestry. | Read back effective protection and demonstrate refused force pushes by the owner and Apps on both replica branches. | History corrections require forward commits or reverts. |
| BP2 — Block deletion | A mistaken command or misused credential deletes a protected branch reference. | Read back effective protection and demonstrate refused deletion attempts on disposable replica branches. | Intentional branch retirement requires an authorised configuration change. |

### S3 — Direct-push testing and operational cost need correction

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:13,30-37`; `docs/hygiene/z0-authority-2026-12-29-repairs.md:88,118`.

An empty, differently named branch may not match either protection rule. Testing a production protected branch risks an unintended update if protection fails. The PR UI is also not the only possible merge interface.

Replace BP3's evidence and cost cells with:

> **Evidence.** Read back required PR enforcement, zero required approvals, administrator enforcement and applicable bypass permissions for both branches. Under separate authorisation, demonstrate refused direct pushes on identically protected replica branches.
>
> **Cost.** Every protected-branch update requires a PR, including routine corrections. Z0 retains merge responsibility. Administrator enforcement also makes recovery dependent on retained administrative access.

### S4 — Optional mechanisms lack failure scenarios

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:20-24`; `docs/roadmap.md:16-17`.

Linear history has no identified repository-specific failure. The roadmap's signed approval tags do not establish a general signed-commit requirement. Archive tag protection is conditional but lacks evidence and cost.

Replace lines 20–24 with:

> ## Optional and deferred controls
>
> **Archive tag protection, conditional on archive adoption.** Accidental deletion or replacement could destroy the intended archival reference. Verify creation, update and deletion permissions on equivalent replica tags. Cost includes ruleset maintenance and authorised correction procedures.
>
> **Signed approval tags.** Follow 0A.6 for Z0 approval provenance and `allowed_signers`. A general signed-commit requirement remains outside this proposal.
>
> Linear history is not proposed because no concrete failure requiring it has been identified.

## NIT

### N1 — “Mandatory now” could imply immediate authority

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:3,7`; `docs/hygiene/z0-authority-2026-12-29-repairs.md:88,118`.

Replace line 7 with:

> ## Recommended mandatory interim controls, subject to separate Z0 activation authority

## Overall assessment

The proposed interim PR requirement is reasonable, and deferring untrustworthy checks is correct. The blocking deficiencies concern effective merge authority, emergency recovery and trustworthy verification activation. These require documented resolution before adoption.

Review was entirely static. No files or settings were changed, no repository code was executed, and no network requests were made. The reported live GitHub configuration was not independently verified.

VERDICT: CHANGES