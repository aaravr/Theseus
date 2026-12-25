---
status: done
coder: codex
reviewer: claude
round: 2
---
# 003 · Feature branches and pull requests against develop

The user's rule (2026-12-23): every new feature is pushed as `feature/<feature_name>`, and a merge request is raised against `develop`.

1. **The coordinator** cuts `feature/<NNN-short-name>` from `develop` when it claims an increment, and it imports the coder's bundle onto that branch, never onto `develop`. Fast-forward only.
2. **`tools/publish.sh`**, run by cron with no model involved:
   - push every `feature/*` branch that is ahead of its remote;
   - open a pull request against `develop` if none is open (`gh pr create --base develop`), with the brief's title and a link to the brief;
   - merge it (`gh pr merge --merge`, never squash or rebase, so the trailers survive) only when all of these hold:
     - the branch tip has `Reviewed-By` from a provider other than every `Coded-By` on the branch;
     - `make check` passes when the script re-runs it in a fresh worktree at that SHA;
     - the pull request's head SHA equals that SHA.
   - Post the check result as a pull request comment.
   - Then keep today's `develop` → `main` promotion rule unchanged.
3. **`gh` authentication** comes from the user's own login (`gh auth login`). If `gh` isn't authenticated, log it and alert; never fall back to another identity.
4. **Tests**, using temporary repositories and a fake `gh` on PATH, no network:
   - the pull request is opened once;
   - a merge is refused when the review is missing, the check fails, the head SHA has moved or the reviewer is self;
   - the bundle import lands on the feature branch only.
