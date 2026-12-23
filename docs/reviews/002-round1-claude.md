# Review 002 round 1 — claude (coder: codex)

Reviewed the brief, `git diff 8d0c0a4..HEAD` and `make check` (run myself: 25 passed, ruff clean, scan clean).
Gemini is out per `runs/providers.json`, so claude is the first eligible reviewer.

## Brief items
1. `tools/publish.sh`
   - (a) Pushes develop fast-forward only. It stops with "develop behind or diverged" otherwise. Covered by the diverged-branch test.
   - (b) Promotion needs a known `Reviewed-By` on the tip. It scans every commit in `base..tip`, not only first-parent, and refuses when any `Coded-By` matches the reviewer. It runs `make check` itself in a detached worktree at the exact SHA. It advances main with a compare-and-swap `update-ref` and a plain push, so it never forces. The tests show a failing check leaves main unmoved. The test also checks that an untracked file in the checkout does not leak into the check, so the worktree is clean.
   - (c) `flock -n` on `runs/publish.lock`.
2. Bundle import (`coordinator.import_bundle`) is the route chosen, and OPERATING.md documents it. It requires HEAD on develop, a verified bundle with exactly one head, `refs/heads/develop`, and a tip that descends from HEAD. It refuses staged changes. A dirty tree is accepted only if it matches the bundle tip exactly, with no extra untracked files. The bundle is removed only after success, and a refusal stops dispatch. Matches the brief.
3. Tests use temporary repositories and no network. They cover promotion, a failing check, self-review, a diverged branch and a non-fast-forward bundle (also the copied-tree case).
4. README has the three cron lines and the setup notes.

## Findings (none blocking)
- Nit: after a failed check, `publish.sh` re-runs the full check every 10 minutes for the same SHA and exits 1 each time. It is safe but noisy. Consider remembering the last failed SHA.
- Nit: the "main is checked out" stop comes after the full check. An early test would save a run. Safety is unaffected.
- Note: `make check` in the worktree resolves `theseus` from the worktree via `python -m pytest`, because there is no editable install. That is intended, but it would break if an editable install were added later.

VERDICT: GO
