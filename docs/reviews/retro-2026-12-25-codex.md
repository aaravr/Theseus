# Retrospective review of Claude's direct pushes

I used git show to inspect 116bd29, 01af974, 6b9e565 and 0fc80f0 on main and e75de8d on develop. I applied today's docs/COMMITS.md rules retrospectively. This review cannot supply the missing pre-merge approvals.

## Findings

1. **The original publisher could accept self-review.** At 01af974, tools/publish.sh lines 10–14 read both trailers from the tip alone. A provider could code in one commit and approve in the next because the approval commit has no coder. Any nonempty reviewer passed that check, and the script pushed the live main ref even if it moved after inspection. By e75de8d the script checked known providers, inspected earlier commits and pinned the push. Its first-parent walk still stops at a previous review trailer and skips missing coder values. Validate the complete proposed range and its independent GO evidence before merging.

2. **The documented release safeguards were premature and conflict with current policy.** At e75de8d, OPERATING.md promises a clean check of develop before promotion, but the script still pushes local main without running make check. The README cron example enables that script. Brief 002 item 1 would add testing but explicitly pushes both protected branches, including unreviewed develop changes. Replace those instructions with reviewed pull requests for both branches and retain exact-commit testing before promotion. Mark the old procedure as superseded before enabling cron.

3. **The queue can select ineligible work.** From 01af974, OPERATING.md tells agents to take the first unfinished brief, including blocked briefs. It requires planners to write proposed briefs but omits proposed from the status list. Define proposed as awaiting independent brief review and stop or skip blocked work explicitly.

4. **Some reviewer instructions cannot be completed as written.** The Gemini command in 01af974's OPERATING.md prescribes read-only plan mode for review, while review steps 2–4 require writing a report, updating the brief and committing. Specify a writable review workspace or a coordinator handoff that records the reviewer's verdict.

5. **Historical provenance falls short of today's rules.** All five changes bypassed reviewed pull requests. The first three carry Co-Authored-By, and none records AI-Assisted-By. At 0fc80f0 the guide bans co-author lines but permits only coding and review trailers, excluding required AI attribution. The current guide now points to docs/COMMITS.md. Preserve the historical record and enforce the current trailer and PR rules on new work.

## Scope and verification

The README diagram target exists. AGENTS.md, CLAUDE.md and GEMINI.md consistently delegate to OPERATING.md. The Codex command correction in 6b9e565 covers both Codex and local Qwen. I found no credentials or private-project material in the requested file versions, including .gitignore and the original publisher.

I ran make check on the current 2d5a5a9 checkout. All 23 tests, Ruff and the secret scan passed. I inspected historical scripts statically and did not run any publisher.

VERDICT: CHANGES
