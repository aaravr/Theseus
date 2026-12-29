# Branch-protection recommendations (revision 2: the B1–B3 repair; not applied)

**Author:** Claude (operator). **Status: PROPOSAL for Z0.**
- No setting has been changed.
- This proposal grants no authority to apply or publish anything. Each needs separate Z0 authority.
- Revision 1 (`b8b73e7`) and its review (`docs/reviews/branch-protection-round1-codex.md`, CHANGES) stay on record.

**Scope of this revision.** Z0 authorised one narrowly scoped repair of round-1 B1–B3 (`docs/hygiene/z0-authority-2026-12-29-reassessment.md` §6). The texts for B1–B3 adopt the reviewer's proposed replacements. The operator checked them against `docs/architecture-contract.md` §2a and `docs/execution-invariants.md` (INV-17, INV-19, INV-21). Round-1 S1–S4 and N1 are **not** repaired here. They remain open for owner disposition (§5).

**Observed 2026-12-29 (read-only `gh api`):** `main` and `develop` have no branch protection, and the repository has no rulesets.

**A required pull request is not independent assurance.** Neither tier below makes it one.

## 1. Tier 1: baseline protections that can be applied now (subject to separate Z0 activation authority)

These need nothing beyond the existing owner account. They prevent accidents and ordinary direct pushes. They **do not** establish exclusive Z0 merge authority (§1.2).

| # | Setting, on `main` and `develop` | Failure it prevents | Evidence of effect | Cost |
|---|---|---|---|---|
| BP1 | Block force pushes | A mistaken `git push --force` rewrites accepted history, which also breaks every exact-SHA binding in the review records | Read-back shows `allow_force_pushes: false` | One setting |
| BP2 | Block deletion | The branch is deleted by mistake or by a misused token | `allow_deletions: false` | One setting |
| BP3 | Require a pull request before merging, with **0** required approvals (there is one human owner), and **enforce for administrators** | A direct `git push` to `main` or `develop` from any session holding the owner's credentials | `required_pull_request_reviews` present; `enforce_admins: true` | Every update needs a pull request |

### 1.1 Mandatory prerequisite for activation: recovery (round-1 B2)

- **Prerequisite.** Z0 must keep administrative access that is independent of agent and automation credentials, with verified account-recovery arrangements. Before activation, Z0 records two things:
  - the expected protection configuration, as the read-back JSON for each branch;
  - the recovery procedure below.
- **Failure scenario.** A broken check, a mistaken rule or an unavailable reviewer blocks every merge, including recovery changes.
- **Baseline recovery procedure.** Under administrator enforcement, the repository admin can still edit protection. That ability is the recovery path. It is not a standing bypass of the rules.
  1. Read back and save the current protection.
  2. Make the smallest change needed to unblock, and record it.
  3. Merge the recovery change.
  4. Restore the saved configuration.
  5. Read it back and compare it with the recorded expected configuration.
  6. Record every action and its outcome.
- **Evidence.** The before and after read-backs must be identical to the recorded expected configuration.
  - The stronger evidence belongs to Tier 2. That means demonstrating recovery on the replica with administrator enforcement enabled, confirming that ordinary direct pushes stay blocked afterwards, and detecting drift.
  - Changes to the expected protection settings need the applicable independent review and Z0's signed approval under INV-19 once 0A.6 exists.
- **Cost.**
  - Custody of the recovery credentials.
  - A maintained procedure.
  - Replica exercises, in Tier 2.
  - Possible publication downtime.
  - No standing bypass of binding rules.

### 1.2 Interim limitation: administrator and automation bypass (round-1 B1)

- **What Tier 1 provides.** Required PRs provide a publication record and prevent ordinary direct pushes.
- **What it does not provide.** They provide no independent assurance and no exclusive Z0 merge authority:
  - sessions holding Z0's credentials may merge PRs;
  - given sufficient permissions, those sessions may also change protection, including the recovery path in §1.1.
- **Where the owner's credentials are today.** Agents run as the owner's user. The 2026-12-25 incident record lists the `gh` token and the SSH key as reachable. Tier 1 therefore **does not** close this. Tier 2 does.

### 1.3 Required status checks: none in Tier 1 (round-1 B3)

- **Deferred.** Required status checks are deferred, and become mandatory at trusted activation (Tier 2, §2.3).
- **Why none now.** No trustworthy verification check exists, and candidate execution remains suspended.
  - Requiring an unavailable check would block publication.
  - Trusting a candidate-controlled result would give false assurance.

## 2. Tier 2: target architecture (0A.5 and 0A.6; not applicable yet)

### 2.1 Bypass (round-1 B1)

- **Target control (0A.5).** Implement contract §2a:
  - **Ruleset A** has no bypass for anyone, Z0 included.
  - **Ruleset B** restricts updates. Its only exemption is Z0's administrator role.
  - Grant no bypass to Apps, Actions, deploy keys or other automation.
  - Inventory token permissions and workflow write access.
  - Keep owner credentials outside agent environments.
- **Evidence.**
  - Verify grants, installations, bypass lists and effective permissions against §2a.
  - Demonstrate INV-17 and INV-21 on the replica before relying on production protection.
  - If GitHub does not support Ruleset B for personal accounts, use the documented §2a fallback.
- **Cost.** Separate credentials, replica testing, permission maintenance and drift monitoring.

### 2.2 Recovery (round-1 B2)

- **Evidence.** The §1.1 procedure is demonstrated on the replica with Ruleset A and Ruleset B active. The demonstration must show three things:
  - Z0 can restore the approved configuration;
  - ordinary direct pushes remain blocked afterwards;
  - protection drift is detected by the read-only protection token named in §2a.
- **Approval.** Changes to the expected settings are activated only under INV-19.

### 2.3 Required checks: exact-SHA and trusted-identity prerequisites (round-1 B3)

- **The requirement.** At 0A.5, require `theseus-assurance` from **Theseus Assurance specifically**:
  - on the **exact PR head SHA**;
  - with the branch **up to date**.
- **Activation.** Only after INV-17 demonstrates, on both replica branches, that:
  - an identically named check from another identity cannot satisfy protection;
  - the authorised check on the exact head does satisfy it;
  - merge restrictions remain effective.
- **Production.** Verify the production configuration and grants by read-back.
- **Failure scenarios.**
  - A check with the expected name is supplied by an unintended identity.
  - A success on an earlier revision gives false confidence.
- **Cost.**
  - Trusted verification infrastructure.
  - Replica testing.
  - Re-verification after relevant changes.
  - Merge latency.
  - Downtime when verification is unavailable.

## 3. Not recommended now

- **Required approvals ≥ 1.** These would block the sole owner. Independent review continues under OPERATING.md, outside GitHub (round-1 S1, open).

## 4. Optional

These are unchanged from revision 1 and remain open as round-1 S4:
- linear history;
- signed commits (planned with 0A.6);
- a tag ruleset protecting `archive/*` tags, if the hygiene step 4 archive tags are adopted.

## 5. Round-1 findings not repaired here (open for owner disposition)

| Finding | Summary | State |
|---|---|---|
| S1 | Explicit treatment of independent review and stale approvals | open; the reviewer proposed text |
| S2 | Force-push and deletion evidence only by read-back | open; the reviewer proposed text |
| S3 | Direct-push test on an empty branch; operational cost | open. The revision-1 suggestion to "test with an empty branch" is **withdrawn** here, because it may not match the rule, and testing a production branch is unsafe. The rest is open |
| S4 | Optional mechanisms lack failure scenarios | open |
| N1 | "Mandatory now" read as authority | addressed by the Tier 1 heading |

## 6. How Z0 would apply Tier 1 (not run; separate authority)

1. **Record first:** the §1.1 prerequisite, and the expected configuration.
2. **Apply:** GitHub → Settings → Branches → Add rule, once for `main` and once for `develop`:
   - tick "Require a pull request before merging" and set approvals to 0;
   - tick "Do not allow bypassing the above settings";
   - leave "Allow force pushes" and "Allow deletions" unticked.
3. **Read back:** `gh api repos/<owner>/<repo>/branches/<branch>/protection` for each branch, and compare with the recorded expectation.

## Review status

| Round | Reviewer | Revision | Verdict |
|---|---|---|---|
| 1 | Codex | `b8b73e7` | CHANGES (B1–B3 blocking; S1–S4; N1) |
| 2 (B1–B3 repair) | Codex | `49939dc` | CHANGES (B2.1, B2.2 blocking, repair-induced; S5, S6; N2) |

**Round 2 outcome (appended 2026-12-29):** Codex, `docs/reviews/branch-protection-round2-codex.md`. Verdict **CHANGES**.
- B1 and B3 are resolved. B2 is partly resolved.
- Two new blocking findings were introduced by the repair:
  - **B2.1:** the activation prerequisite asks for a read-back that cannot exist while the branches are unprotected;
  - **B2.2:** the recovery sequence can restore a mistaken configuration, and it has no restoration requirement when the recovery merge fails.
- Should-fix: S5 (Tier 2 recovery under the §2a fallback) and S6 (the incident cited as current credential reachability). Nit: N2.
- The work stops and is escalated to Z0. **This proposal is not accepted.** No settings were applied and nothing was published.
