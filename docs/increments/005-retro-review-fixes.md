---
status: done
coder: codex
reviewer: claude
round: 2
---
# 005 · Fix what the retrospective review found

Address every finding in docs/reviews/retro-2026-12-25-codex.md that is still true after 002 and 003:
1. **Queue eligibility.** OPERATING.md lists every status, `proposed` included (a planner's brief awaiting independent review). Agents take only `todo` or `changes` (and `review`, as reviewer). `blocked` and `proposed` are skipped. The coordinator enforces the same, with tests.
2. **Writable review.** Replace the read-only Gemini review command with one that can write the review file and commit (for example `--approval-mode yolo` in the increment's worktree, with the review prompt forbidding code edits).
3. **Superseded release instructions.** Remove or mark as superseded anything in README.md, OPERATING.md and brief 002 that pushes `develop` or `main` directly, or enables the old cron. The current procedure: reviewed PRs into `develop`, then exact-SHA re-test and promotion.
4. **Range validation.** Confirm that the publish gate checks the whole proposed range (every commit since the base), not only the tip or a first-parent walk that stops at an earlier review. Add a test for "coder commits, then the same provider approves in the next commit".
5. History stays as it is. No rewrite; finding 5 is recorded only.

Depends on #1 and #3; this branch is stacked on 003.
