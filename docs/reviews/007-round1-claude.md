# 007 round 1 review (claude; coder codex)

Reviewed-Head: a0f88471265407cab841afb8bb245d9e30e57155

Range: `b0fc7db..a0f8847` (4 commits, all `Coded-By: codex`). Read: brief, `git diff b0fc7db..HEAD`.

`make check`: **passed** (66 passed, ruff clean, scan clean), run directly with `make check`. I could not run `python3 tools/gate.py .` itself because the sandbox required approval for it, so the isolated wrapper was not run end to end by me. The gate is nonetheless exercised by `test_gate`, `test_gate_refuses_missing_unshare` and `test_feature_publish`, which passed.

## Per-item status

| Item | Status | Evidence | Test that fails without the fix |
|---|---|---|---|
| D1 no push of develop/main | FIXED | The develop and main push/promote block is deleted from `tools/publish.sh`. The only `git push` left is the feature branch (`publish.sh:26`). | `test_feature_publish` asserts remote and local `main` and `develop` stay unchanged. `test_publish_separate_trailers` asserts no `develop` on the remote. Both would fail against the old script. |
| D5 no merge | FIXED | `gh pr merge` replaced by `log "ready for owner review"` (`publish.sh:93`). | `assert "pr merge" not in calls` (`test_feature_publish`). |
| D2 untrailered commits | FIXED | `publish.sh:49-60` walks `rev-list origin/develop..$parent`, which includes side branches. It refuses an empty or non-provider `Coded-By`. The review commit is exempt because the range stops at its parent. | Cases `unmarked` and `side_unmarked`. |
| D3 review bound to head | FIXED | `tools/review.py:21-41` requires a single-parent review commit and paths limited to the report, `docs/reviews/*` and the brief. It also requires an unchanged brief body and mode, and exactly one `Reviewed-Head:` equal to the parent. `publish.sh:71` calls it. The coordinator calls it after a review (`coordinator.py`, reviewer branch), plus a clean-tree and trailer check. | Cases `forged` (code file under a copied trailer), `body`, `stale` and `later`. |
| D4 gate isolation | FIXED (one test gap) | `tools/gate.py:12-33` uses an empty temporary `HOME`, an env of only `HOME` and `PATH`, `unshare -rn` (refuses if unavailable) and a venv copy. `publish.sh` and `coordinator.invoke` both route through it. | `test_gate` proves canary env, gh config and the shared venv are unreachable. `test_gate_refuses_missing_unshare` covers refusal. Nothing proves the network is actually unreachable. See nit 2. |
| D6 run lock | FIXED | `coordinator.py` `run()` takes `flock(LOCK_EX\|LOCK_NB)` on `runs/coordinator.lock` and returns silently. | `test_lock_and_recovery` (lock held, so no status is written and the brief is untouched). |
| D7 atomic state and recovery | PARTIAL | `atomic_write` (temp file, flush, fsync, `os.replace`) is used by `save` and the brief writes. `recover()` returns a dead-worker `coding` brief to `todo`, keeping the round. `recover()` crashes on a stale pid owned by another user. See finding 1. | The recovery half is covered by `test_lock_and_recovery`. Nothing tests atomicity or fsync. |
| D8 classification | FIXED | Per-provider anchored `fullmatch` on whole lines, and an unknown nonzero exit is `crash` (`coordinator.py`, `ERRORS` and `invoke`). | `test_provider_errors` covers a quota line with exit 0 and a failing `test_authentication`, which is a crash. |
| D9 out_until / providers.json | FIXED | `availability()` normalises a naive time to UTC and catches `ValueError`, `TypeError`, `AttributeError`, `KeyError` and `OSError`. It reports and returns "all available". | `test_naive_time` and `test_bad_providers` (`{`, `[]`, bad time). |
| OPERATING.md | FIXED | The push-develop and promote rules are removed. It says agents return bundles only. D10 is recorded as deferred to 0A.4. | n/a |

## Findings

1. **Important: `recover()` crashes the coordinator on a stale `worker.json` whose pid now belongs to another user** (`coordinator.py`, `recover`: `os.kill(worker["pid"], 0)` catches only `ProcessLookupError`).
   Failure scenario: the coder dies or the machine restarts (common on WSL), and `runs/worker.json` keeps the old pid. After the restart that pid is reused by a root or other-user process. `os.kill(pid, 0)` then raises `PermissionError`, which is uncaught. `dispatch` calls `recover()` on every run, so the coordinator aborts on every invocation until someone deletes `worker.json` by hand. When the reused pid belongs to the same user, the increment stays `coding` forever, the D7 stuck state again. The brief says a `coding` increment whose recorded process is gone must return to `todo`. Fix: treat `PermissionError` as "not our worker", which is gone. Better, also record the process start time or a boot id with the pid. Add a test that stubs `os.kill` to raise `PermissionError`.
   Also corrupt `worker.json`: `read` still has no handling (`coordinator.py:22`), so `recover()` raises on bad JSON. D9 flagged `read` for this.

## Nits (not blocking)

1. `atomic_write` creates the temp file with mode 0600 and replaces the brief with it, so the brief's permissions change. It also leaves the temp file behind on an exception and does not fsync the directory.
2. `test_gate_refuses_missing_unshare` ends with `assert not Path("checked").exists()`, a file nothing creates, so that assertion is vacuous. No test shows `unshare -rn` blocks network access. D4 asks for "no network".
3. `claim` now accepts any `feature/NNN-*` branch (`coordinator.py:173`). That is beyond the brief and is untested directly.
4. Provider error forms in `ERRORS` are the coder's guesses at real CLI output, and I could not verify them. An unrecognised real quota message now becomes `crash`, which stops the loop rather than failing over. This is acceptable under D8 but worth a sample-output fixture later.
5. When `gate.py` refuses because `unshare` is missing, `publish.sh` records it as "make check failed", writes the failed marker for that SHA and comments on the PR. The brief says "refuse and report", so this is tolerable but misleading.

D1 to D6, D8 and D9 are fixed with tests that fail without the fix. D7 has the one gap above, so the verdict is CHANGES.

VERDICT: CHANGES
