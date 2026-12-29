# Branch-protection recommendations (WP1, prepared separately; not applied, not reviewed)

**Author:** Claude (operator). **Status: PROPOSAL for Z0.** No setting has been changed.

**Observed 2026-12-29 (read-only `gh api`):** `main` and `develop` have no branch protection, and the repository has no rulesets.

## Mandatory now (each closes a concrete failure)

| # | Setting, on `main` and `develop` | Failure it prevents | Evidence of effect | Cost |
|---|---|---|---|---|
| BP1 | Block force pushes | A mistaken `git push --force` rewrites accepted history, which also breaks every exact-SHA binding in the review records | The settings read-back shows `allow_force_pushes: false` | One setting |
| BP2 | Block deletion | The branch is deleted by mistake or by a misused token | `allow_deletions: false` | One setting |
| BP3 | Require a pull request before merging, with **0** required approvals (there is one human owner), and **enforce for administrators** | A direct `git push` to `main` or `develop` from any session holding the owner's credentials. Agents run as the owner's user: the 2026-12-25 incident record lists the `gh` token and SSH key as reachable | `required_pull_request_reviews` present; `enforce_admins: true`. A direct push is refused (Z0 may test it with an empty branch, optionally) | One setting. Z0 then merges only through the PR UI |

## Not recommended now

- **Required status checks.** No trusted CI exists, and the only defined check (`make check`) runs candidate code, which is suspended. Add them when Phase 0A provides the assurance check (INV-17).
- **Required approvals ≥ 1.** These would block the sole owner.

## Optional

- Linear history.
- Signed commits (planned with 0A.6).
- A tag ruleset protecting `archive/*` tags, if the hygiene step 4 archive tags are adopted.

## Residual risk (disclosed, not closed)

Branch protection cannot tell Z0 apart from an agent using Z0's own token. A session with the owner's `gh` token could still open and merge a PR through the API. Only separate identities close this, through GitHub Apps and agent identities without merge rights (roadmap 0A.5).

## How Z0 would apply it (not run)

Use GitHub → Settings → Branches → Add rule, once for `main` and once for `develop`:
- tick "Require a pull request before merging" and set approvals to 0;
- tick "Do not allow bypassing the above settings";
- leave "Allow force pushes" and "Allow deletions" unticked.

Read back the result with `gh api repos/<owner>/<repo>/branches/<branch>/protection`.

## Review status (appended 2026-12-29)

**Independent review:** Codex, `docs/reviews/branch-protection-round1-codex.md`. Verdict **CHANGES**: 3 blocking (B1 bypass controls; B2 emergency recovery and owner access; B3 activation criterion for required checks), 4 should-fix and 1 nit.

**This proposal is not accepted.** Z0 authorised review only, with no repair and no settings applied. A required pull request is not independent assurance.
