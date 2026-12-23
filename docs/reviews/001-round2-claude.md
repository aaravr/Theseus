# Review 001 round 2: bootstrap coordinator (reviewer: claude, coder: codex)

Inputs: the brief, `git diff cff78cc..HEAD`, and `make check`, which I ran: 23 tests pass, ruff clean, scan clean.
Gemini is out (`runs/providers.json`) and codex coded the round, so claude reviews. Claude did not code any round.

## Round 1 findings

1. **Silent failure loops: fixed.** `watchdog.sh` now alerts on a `result` of `check failed`, `crash`, `timeout` or `no eligible provider`. `test_failure_alert` covers each failure from both `todo` and `review`, and checks that the alert fires once and fires again after a recovery.
2. **Secret scan on untracked files: fixed.** `scan.py` uses `git ls-files --cached --others --exclude-standard` and skips files that are listed but missing. `test_scan_worktree` covers both cases.
3. **Alert spam: fixed.** The watchdog stores the last reason in `runs/watchdog.last` (ignored by git through `runs/`). It alerts only when the reason changes and clears the file once the state is healthy.
4. **Test gaps: fixed.** Added tests for the changes-to-review round trip with coder history, a stop on `blocked`, a post-coding check failure, and a multi-round publish case.
5. **Nit: fixed.** A brief with no front matter or no status counts as `blocked`, and `test_stop_blocked` covers it.

## Remaining notes (not blocking)

- A persistent failure alerts once and the increment stays in its state, so cron keeps retrying. That matches my round 1 option of alerting instead of blocking, and a person is told.
- A different failure reason after the first one alerts again, which is the intended behaviour.

VERDICT: GO
