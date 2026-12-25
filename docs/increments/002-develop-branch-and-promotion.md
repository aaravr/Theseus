---
status: done
coder: codex
reviewer: claude
round: 1
---
# 002 · Separate `develop` and `main`; commits without operator help

> **Superseded release instructions.** The direct pushes, develop bundle
> imports and cron setup below are historical. Follow OPERATING.md for
> feature branch imports, reviewed PRs into `develop` and promotion after
> a clean re-test of the exact SHA.

The user's rule (2026-12-23): work is pushed to a separate branch, and only fully tested code goes to `main`.

1. **`tools/publish.sh`**, run by cron with no model involved:
   - (a) Push `develop` to `origin/develop` whenever it is ahead. This is a fast-forward only; log and stop if the branches have diverged.
   - (b) Promote to `main` only when all of these hold:
     - the `develop` tip carries `Reviewed-By` from a known provider;
     - no commit since `main` has that same provider as its `Coded-By` (keep today's self-review checks);
     - `make check` passes when the script runs it itself, in a fresh `git worktree` at that exact SHA, with the result logged.

     Then fast-forward `main` to that SHA and push it. Never force-push, and never promote a SHA whose check failed.
   - (c) Use a lock file so two cron runs never overlap.
2. **Codex can't write `.git` in its sandbox**, so today the operator imports its commits by hand from `runs/*.bundle`. Remove that step. Either have `theseus/coordinator.py` import a bundle the coder leaves (verify it, fast-forward `develop` only, refuse anything else), or find a supported Codex setting that lets it commit. Document which one you chose in OPERATING.md.
3. **Tests**, using temporary repositories and no network:
   - promotion happens only for a reviewed commit that passes its checks;
   - a failing check blocks promotion;
   - self-review is refused;
   - a diverged branch stops the run;
   - the bundle import refuses a non-fast-forward.
4. **README:** the cron lines (publish every 10 minutes, watchdog every 15 minutes, coordinator every 10 minutes with a lock).
