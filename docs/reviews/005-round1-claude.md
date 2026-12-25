# Review of increment 005, round 1 (reviewer: claude, coder: codex)

Reviewed `e7c2665..HEAD` (bc3a8f5, a3a233a, 09514cc) against the brief and
`docs/reviews/retro-2026-12-25-codex.md`. `make check`: 51 tests passed, Ruff clean, secret scan clean.

## Brief items

1. **Queue eligibility: met.** `theseus/coordinator.py` adds `DISPATCHABLE = {todo, changes, review}`.
   `current()` skips `proposed`, `blocked`, `coding`, `done` and unknown values, and `run()` stops on anything not dispatchable.
   `proposed` is no longer treated as a review state. OPERATING.md lists `proposed` and states the rule.
   `test_queue_eligibility` covers 4 skipped statuses by 3 eligible ones.
2. **Writable review: met.** OPERATING.md's Gemini line now uses `--approval-mode yolo` in the worktree, with a prompt forbidding code edits.
   The coordinator adds the same restriction to the reviewer prompt.
3. **Superseded release instructions: met.** The README cron block is removed and replaced by a release procedure (reviewed PRs, exact-SHA re-test, promote the tested SHA).
   OPERATING.md no longer says cron runs the publisher and says to keep the legacy cron disabled.
   Brief 002 carries a superseded banner.
   Residual: `tools/publish.sh` still pushes local `develop` (line 115) and `main`. This is documented as "keep disabled", which the brief allows.
4. **Range validation: met.** `tools/publish.sh` was not changed.
   The feature gate (lines 40-52) reads Coded-By over the whole `origin/develop..$sha` range, and the main gate uses `rev-list base..tip`.
   Neither is a first-parent walk. The new `adjacent` case (coder commit, then a same-provider approval commit with no coder) and the `side` case (approval in a merged side branch) both refuse. This confirms the gate and satisfies the test requirement.
5. **History untouched: met.**

## Findings

1. **Commit subjects are not Conventional Commits (blocks GO).**
   - bc3a8f5 "Claim increment 005"
   - a3a233a "Dispatch only eligible increments and document reviewed releases"
   - 09514cc "Hand increment 005 to independent review"

   None has a `type(scope):` prefix. The earlier brief commit, e7c2665 `docs(increments): ...`, does. Expected forms are `chore(increments): claim 005`, `fix(coordinator): dispatch only eligible increments`, `docs(increments): hand 005 to review`.
   The Coded-By and AI-Assisted-By trailers are correct, and there is no Co-Authored-By.
   Fix: reword the three subjects if they are still unpublished, or otherwise record the deviation. Use conforming subjects from now on.
2. **`docs/COMMITS.md` is absent from the tree.** The retrospective and the commit rule cite it, but `docs/` has only architecture, increments and reviews. I applied the Conventional Commits rule as instructed. Add the file or fix the references. This is a nit and does not block on its own.
3. **Nit: ordering.** Skipping an earlier `coding` or `blocked` brief lets later briefs dispatch, even when they declare a dependency (005 says "Depends on #1 and #3"). This follows the brief's wording. Consider a dependency note in a later increment.

No secrets or private material found.

VERDICT: CHANGES
