# Review 003, round 1 (reviewer: claude, coder: codex)

Scope: `git diff 07c8eb4..HEAD` against `docs/increments/003-feature-branches-and-prs.md`.

## make check

PASSED at 455cb1d once the worktree had a `.venv`: 33 tests passed, ruff clean, secret scan ran.
(An earlier run in this round failed only because the worktree's `.venv` had no packages.)

## Findings

### 1. Merged develop tip has no Reviewed-By, so develop → main promotion stalls (important)
Evidence: `tools/publish.sh`, in `publish_feature`, runs
`gh pr merge "$pr" --merge --match-head-commit "$sha"` with no `--body` or
`--subject`. GitHub then creates a merge commit titled "Merge pull request #N …"
with no trailers. The unchanged promotion code reads
`git log -1 --format='%(trailers:key=Reviewed-By,valueonly)' "$tip"`
for the develop tip. After `resume_develop` fast-forwards local develop to that
merge commit, the tip has no `Reviewed-By`. The script logs
"waiting for a single known reviewer" and exits 0 on every run, so `main` never
advances. The brief says "keep today's develop → main promotion rule unchanged",
and the brief also demands `--merge` so that trailers survive. Both only work
if the merge commit itself carries the trailer.
Fix: pass `--body "Reviewed-By: $reviewer"` (and keep `--merge`), or make the
promotion read the trailer from the second parent of a merge tip. Add a test
that, after the merge, the develop tip passes the promotion reviewer check.
The current `test_feature_publish` stops at the fake `gh pr merge` call and
never exercises this.

### 2. A failing check is re-run and re-commented on every cron tick (minor)
Evidence: for an unmerged feature branch with a reviewer trailer, `publish_feature`
runs `make check` in a fresh worktree and calls `gh pr comment` on every
invocation. A failing branch gets a new identical comment on each run. Record
the last SHA that was checked, or skip the comment when the PR already has one
for this SHA.

### 3. Test gaps (minor)
- The `moved` case asserts only that no merge happens. It doesn't check that
  the check result comment is still posted, or that the script alerts.
- No test covers a feature branch that is already merged (the early
  `is-ancestor` exit) or `diverged` remote branches.
- The `auth` case verifies the alert text only by a loose `"gh"` substring.

### 4. publish.sh trusts the Reviewed-By trailer without checking the verdict (important)
Evidence: the merge gate accepts any commit whose `Reviewed-By` names a provider
other than the coder. A review commit carrying the trailer with `VERDICT: CHANGES`
would therefore pass. OPERATING.md intends the trailer to mean GO.
Fix: the gate must read `docs/reviews/NNN-round<k>-<reviewer>.md` for the latest
round and require its last line to be `VERDICT: GO`. Add a test where a CHANGES
review with a Reviewed-By trailer is refused.

## What was checked and looks right
- The coordinator imports `runs/feature.bundle` only onto a checked-out
  `feature/*` branch and requires the bundle head to equal that branch.
  A legacy `develop.bundle` is refused. `develop` is unchanged in
  `test_bundle_import`.
- `claim` cuts `feature/<stem>` from `develop` and refuses to stack another
  increment on an unmerged feature branch. `resume_develop` follows
  `origin/develop` only when it contains the feature tip.
- `publish.sh` pushes feature branches, opens one PR (list-before-create),
  refuses self-review across every `Coded-By` on the branch, re-runs
  `make check` in a fresh worktree, compares the PR head SHA, and merges with
  `--merge` and `--match-head-commit`. `gh` credentials come from the user's
  login: token variables are unset and an unauthenticated `gh` raises an alert.
- OPERATING.md edits are consistent with the brief.

VERDICT: CHANGES
