# Review 001 round 1: bootstrap coordinator (reviewer: claude, coder: codex)

Inputs: the brief, `git diff 2ee6a4d..HEAD`, and `make check`, which I ran: 11 tests pass, ruff clean, scan clean.
Gemini is out (`runs/providers.json`), and codex coded the round, so claude reviews.

The structure matches the brief. Roster order, the provider-out check, exit classification, self-review exclusion (including coders found in git history), the pre-review check and the publish trailer gate all work and are tested. The findings below are what I want fixed.

## Findings

1. **Persistent failures loop silently and the watchdog never fires (must fix).**
   `coordinator.run` calls `beat(result, provider)` after every step, and it breaks on `check failed`, `crash` or `timeout`. That refreshes `runs/status.json`, so `watchdog.sh` (mtime under 30 minutes, status not blocked or done) stays quiet.
   - Evidence: `coordinator.py:128-130` runs the pre-review `make check`. On failure it calls `beat("check failed")` and breaks. Cron then repeats this every 10 minutes with the increment still `review`, and nobody is told.
   - The same happens after coding when the post-code check fails (`result = "check failed"`), and when an agent crashes or times out every run.
   - The brief wants the loop to run unattended and the watchdog to catch a stalled state. Today a failing check or a crashing agent is the most likely stall, and it is invisible.
   - Fix: count consecutive non-ok results per increment in a state file. After N (for example 3), set the increment to `blocked` with a note and commit, or have the watchdog alert on a `result` other than `ok`, `quota` or `auth`. Add a test for each path.

2. **The secret scan misses files that are not yet tracked (must fix).**
   `scan.py` reads `git ls-files`, and OPERATING.md has the coder run `make check` before committing. A new file containing a key is untracked at that point, so the check passes and the file is committed unscanned.
   - Fix: scan `git ls-files --cached --others --exclude-standard`. Also skip a file that is listed but missing from the work tree, because `path.read_bytes()` raises `FileNotFoundError` there. Add a test.

3. **The watchdog re-alerts every run on a settled state (should fix).**
   While the status is `blocked` or `done`, `watchdog.sh` appends an alert and calls notify every 15 minutes, indefinitely. Once notify is a real channel this is spam. Alert only when the reason changes, for example by comparing it with the last line of `alerts.log`.

4. **Test gaps (should fix).**
   - The `changes` to coding to review round trip is untested.
   - So are the stop on `blocked`, the coder-history lookup through `git log`, and a post-coding check failure.
   - The publish test covers only a self-review refusal on one commit. It does not cover a multi-round case where an earlier round's coder is the reviewer.

5. **Nit.** `current()` raises `KeyError` or `IndexError` on a brief with no front matter or no `status`. It would be better to treat that as blocked and alert.

Findings 1 and 2 are required for GO. The rest can be done in the same round.

VERDICT: CHANGES
