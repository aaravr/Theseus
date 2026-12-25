# Review 003, round 2 (reviewer: claude, coder: codex)

Scope: `git diff cd9d8da..HEAD` (brief, `tools/publish.sh`, `tests/test_loop.py`) against the round 1 findings and `docs/increments/003-feature-branches-and-prs.md`.

## make check

PASSED at HEAD: 37 passed, ruff clean, secret scan ran.

## Round 1 findings

1. Merged develop tip had no Reviewed-By: FIXED. `gh pr merge` now passes `--body "Reviewed-By: $reviewer"` with `--merge` and `--match-head-commit`. The fake `gh` builds a real merge commit from that body. The `pass` case asserts `develop^2` is the feature tip and that `main` advances to the merge commit, so the unchanged promotion rule is exercised.
2. Re-run and re-comment on every tick: FIXED for failures. A `runs/failed-<pr>-<sha>` marker stops repeat checks and comments, and the `fail` case asserts a single comment and a single log entry. The marker handles the PR URL vs number difference. Residual (nit): the `moved` case still re-checks and re-comments each tick until the head matches. That is harmless and alerts.
3. Test gaps: FIXED. New `merged`, `diverged`, `changes` and `absent` cases. `moved` asserts the comment and the alert. `auth` asserts the exact alert text.
4. Verdict gate: FIXED. The script reads the brief's `round` at the tip, then `docs/reviews/NNN-round<k>-<reviewer>.md` at that SHA, and requires the last line to be `VERDICT: GO`. A missing file or a CHANGES verdict waits without commenting or merging, and the `changes` and `absent` cases cover both.

## New issues

None blocking. The gate depends on `round` staying equal to the reviewed round when GO is committed. OPERATING.md sets only `status` and `reviewer` on GO, so this holds.

VERDICT: GO
