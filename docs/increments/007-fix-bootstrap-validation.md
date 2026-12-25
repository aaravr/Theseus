---
status: blocked
coder: codex
reviewer:
round: 2
---
# 007 · Fix the 0A.1 validation defects before extraction

Fix defects D1 to D9 in `docs/reviews/0A1-validate-pr1-3-4-claude.md` in place, keeping the existing code and tests, so that the corrected tools seed `theseus-assurance` (roadmap 0A.2). Keep changes minimal. Do not build the 0A.4 runner here.

1. **D1 and D5.** Remove every path in `tools/publish.sh` that pushes `develop` or `main`, promotes, or merges. What remains: push `feature/*` branches, open pull requests, run gates and report. Merging stays with the owner. Tests prove that no code path updates `develop` or `main` or calls `gh pr merge`.
2. **D2.** Refuse any commit in `base..head` (every commit reachable from the head and not from the base, side branches included) that has no `Coded-By`, unless it is the reviewer's own review commit.
3. **D3.** Accept a review only if the review commit changes nothing except `docs/reviews/*` and the brief's front matter, and the report names the head SHA it reviewed. Refuse any later commit after the review. Tests cover a forged trailer plus file on changed code, and a stale GO.
4. **D4.** Gates run with a temporary empty `HOME`, a scrubbed environment (no `GH_*`, `GITHUB_*` or `*_TOKEN` variables), no network where `unshare -rn` is available (otherwise refuse and report), and a fresh copy of the venv, never the shared one. Tests prove that a gate cannot see a canary token or the `gh` config.
5. **D6.** An exclusive `flock` around each whole coordinator run. A second run exits without doing anything.
6. **D7.** Atomic state writes (write to a temporary file, fsync, rename). A `coding` increment whose recorded process is gone returns to `todo` and keeps its round.
7. **D8.** Classify an outage only from each provider's known error forms, and treat an unknown nonzero exit as a crash. Tests cover a failing `test_authentication` (not an outage) and a quota message printed with exit 0.
8. **D9.** Normalise an `out_until` with no time zone to UTC. A malformed `providers.json` is reported and treated as "all providers available", never a crash.
9. Update `OPERATING.md` so it no longer tells cron or agents to push `develop` or `main`. Agents return bundles only.

D10 (missing gates) is deferred to 0A.4. Note that in `OPERATING.md`.
