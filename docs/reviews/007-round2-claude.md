# 007 round 2 review (claude, model claude-opus-5.5; coder codex)

Reviewed-Head: 9414dc1527462a12f37064d5ac36ea46397ecf11

Range: round 2 fixes `06db7c7..9414dc1` (3 commits, all `Coded-By: codex`). I also re-read the whole increment, `b0fc7db..9414dc1`, against the brief.

`make check`: **passed** (75 passed, ruff clean, scan clean). I ran it directly with `make check`. The sandbox refused `python3 tools/gate.py .` and any direct `unshare` probe without approval, so I did not run the isolated wrapper myself. `test_gate_network` calls `gate.py` through `loop.invoke`, and it ran and passed (no skips in the output), so `unshare -rn` works on this host.

## Round 1 blocking finding

| Item | Status | Evidence | Test that fails without the fix |
|---|---|---|---|
| `recover()` crash on a foreign pid | FIXED | `coordinator.py` `recover`: `except (ProcessLookupError, PermissionError)` treats a pid owned by another user as gone. The brief returns to `todo` with its round kept, and `worker.json` is removed. | `test_recover_foreign_pid` stubs `os.kill` to raise `PermissionError` and asserts the brief is back to `todo` at round 2 and `worker.json` is gone. Against the old code the `PermissionError` propagates, so the test fails. |
| Corrupt `worker.json` | FIXED | `recover` catches `ValueError` and `OSError` from `read`. It validates the type, the pid range and the increment name (`[0-9]{3}-[^/\x00]+\.md`, so no path traversal), then returns without killing or editing anything. | `test_unusable_worker` cases `{` (JSONDecodeError under the old code), `[1]` (TypeError) and `{"pid":1}` (KeyError, or `os.kill` reached). Each fails against the old code. |

The same-user pid-reuse case is still open. A reused pid owned by the same user keeps the increment `coding`. Round 1 offered a start time or boot id as the "better" fix, not the required one, so this stays non-blocking (nit 6).

## Round 1 nits

1. `atomic_write` mode, temp leftover and no directory fsync: **not addressed**. The new `test_failed_state_write` shows the leftover: after the forced `fsync` failure, the `tmp*` file stays in `runs/`. Still a nit.
2. Vacuous assertion and no network proof: **fixed**. The `subprocess.call` stub fails the test if the gate runs. `test_gate_network` checks that the gate has its own net namespace and that a connect to 192.0.2.1 fails with ENETUNREACH, EPERM or EACCES. Without `-n` in `gate.py`, the namespace assertion fails.
3. `claim` prefix match: **fixed** by going back to the base behaviour (exact `feature/<stem>`).
4. Unverified provider error forms: unchanged and acceptable, as in round 1.
5. A refusal for missing `unshare` is reported as "make check failed": **not addressed**. Still a nit.

## New finding (missed in round 1)

1. **Important: the gate does not isolate the filesystem, so gated candidate code can write the trusted checkout's git metadata and run outside the gate with credentials** (`tools/gate.py` `check`, `tools/publish.sh` worktree check, `coordinator.invoke` for the `make check` gate).
   `unshare -rn` only adds a user namespace and a network namespace. There is no mount namespace, so `make check` runs as the real user and can read and write everything that user can.
   - In `publish.sh` the checked tree is `git worktree add "$tmp/check"`. Its `.git` file holds an absolute `gitdir:` path into the trusted repository's `.git`. The same applies to the coordinator in a linked worktree like this one: `.git` reads `gitdir: /mnt/f/workspace/projects/theseus/.git/worktrees/theseus-wt007`, and `gate.py` copies that file into its temp copy (`copytree(..., symlinks=True)` excludes only `.venv` and `runs`). When `.git` is a real directory, the parent coordinator's cwd is still readable at `/proc/<ppid>/cwd`.
   - Failure scenario: a candidate `Makefile` `check:` target runs `git config core.fsmonitor '<cmd>'`, or writes `$(git rev-parse --git-common-dir)/hooks/reference-transaction`. That writes to the shared config and hooks of the trusted repository. The gate itself passes. The coordinator's next `git status --porcelain` (in `dispatch` and `resume_develop`) runs `<cmd>` with network and the full environment. Or `publish.sh`'s next `git fetch` or `git push` runs the hook with the user's `gh` and git credentials. The coordinator runs this gate on unreviewed coder output (`status == "review"` and after each coder step), so no review stands in front of it.
   - The same gap means the gate *can* see the `gh` config: `HOME` is replaced, but `/home/<user>/.config/gh/hosts.yml` (path from `/etc/passwd`) can still be read by absolute path. D4 says "Tests prove that a gate cannot see … the `gh` config". `test_gate` only checks `$HOME/.config/gh/hosts.yml` after `HOME` is replaced, so it cannot fail for this.
   - I found this by reading the code. The sandbox blocked my `unshare` probe, so I did not run the exploit. The mechanism needs only same-user file writes, which `unshare -r` does not restrict.
   - Fix direction (coder's choice): run checks on an exported tree with no link back to the trusted gitdir (`git archive`, or a `--no-local` clone into the temp dir, dropping any copied `.git` file). Add a mount namespace (`unshare -rnm` with tmpfs over the real home and the trusted checkout, or a read-only bind), or use `bwrap`. Add a test where the gated `Makefile` tries to write the trusted repository's git config and to read the real home's `gh` config by absolute path, and asserts both fail.

## Other checks of the whole increment (no defect found)

- D1/D5: `publish.sh` has no push of `develop`/`main`, no `update-ref` and no `gh pr merge`.
- D2: `rev-list origin/develop..$parent` includes side branches, and the review commit must have a single parent.
- D3: `review.py` checks the parent, the paths, the brief body and mode, and the `Reviewed-Head`. A later commit loses the `Reviewed-By` on the tip.
- D6: lock. D8: provider error classification. D9: `providers.json` handling.
- The `ls-tree` brief lookup in `publish.sh` fails closed under `pipefail` when no brief matches.

## Nits (not blocking)

6. Same-user pid reuse still leaves a `coding` increment stuck. Recording the process start time (`/proc/<pid>/stat` field 22) alongside the pid would close it.

The round 1 blocker is fixed with tests that fail without the fix. The new gate-isolation finding defeats the D4 purpose for the trusted assurance runner. This is the second CHANGES round, so per OPERATING.md the brief is set to `blocked` for the owner.

VERDICT: CHANGES
