# Operating guide (for every agent: Codex, Gemini, Claude, local Qwen)

Any agent can drive Theseus from this file alone. You need no other conversation and no one's permission. If the person running you says "continue", do the next thing below.

## Branches
- All work happens on **`develop`**. Never commit to, merge into or push `main` yourself.
- `main` holds only fully tested, reviewed code. `tools/publish.sh` (cron, no model) promotes a `develop` commit to `main` only after it re-runs `make check` itself on that exact commit, in a clean checkout, and finds a `Reviewed-By` from a provider other than the coder.

## Who does what
Roster order: **codex → gemini → claude → qwen-local** (the last only as the final fallback).
- **Coder:** the first available provider in roster order. Available means not marked out in `runs/providers.json`.
- **Reviewer:** the first available provider that is **not** the coder, and that hasn't coded any earlier round of the same increment.
- Never review your own work. If no eligible reviewer is available, set the increment to `blocked`, note why, and stop.
- If a provider fails with a quota, rate-limit or auth error, record it in `runs/providers.json` (`{"<provider>": {"out_until": "<ISO time>", "why": "..."}}`) and hand the step to the next provider. A quota error is never a repair round.

## The queue
Each increment is a file in `docs/increments/`, named `NNN-short-name.md`. Its front matter: `status: todo | coding | review | changes | done | blocked`, `coder:`, `reviewer:`, `round:`.
Take the lowest-numbered increment that isn't `done`. If none is left, act as **planner**: draft the next 1–3 briefs from `docs/architecture/` and `docs/contracts.md`, as `status: proposed`. A different provider must review a brief and set it to `todo` before anyone codes it.

## Coding an increment (you are the coder)
1. Set `status: coding`, `coder: <you>`, then commit.
2. Write the tests first, then the code. Keep the change small: one increment, one purpose.
3. Run `make check`. It must pass. Never weaken or delete a test, a check or this file to make it pass.
4. Commit with the trailer `Coded-By: <you>`, then set `status: review`. Don't change the git user: the repository is configured for "Raghu". Follow docs/COMMITS.md for subjects, authorship and provenance trailers. Never add `Co-Authored-By` lines.

## Reviewing an increment (you are the reviewer, from a fresh session)
1. Read only the brief, `git diff <base>..HEAD` and the output of `make check`, which you run yourself.
2. Write `docs/reviews/NNN-round<k>-<you>.md`: findings, each with evidence, and the verdict last as `VERDICT: GO` or `VERDICT: CHANGES`.
3. On GO: set `status: done`, `reviewer: <you>`, and commit with the trailer `Reviewed-By: <you>`.
4. On CHANGES: set `status: changes`, `round: k+1`. The coder fixes from the findings. After 2 CHANGES rounds, set `blocked`.

## Hard rules
- No private-project code, data or credentials, ever. Theseus is public.
- No secrets in files or commits. `make check` scans for them.
- Don't push yourself. `tools/publish.sh` pushes `develop` from cron, and promotes it to `main` only as described under Branches.
- To stop safely, leave the tree committed and the increment's status accurate. The next agent continues from git alone.

## Commands to run another agent headless (from the repository root)
- Codex: `codex exec -s workspace-write -C . "<prompt>"`
- Gemini: `gemini --approval-mode yolo -p "<prompt>"` (review with `--approval-mode plan`, which is read-only)
- Claude: `claude -p "<prompt>" --permission-mode acceptEdits`
- Local Qwen: `codex exec -p local -s workspace-write -C . "<prompt>"` (needs LM Studio running)

A standard prompt: `Follow OPERATING.md in this repository. Continue as <role>.`
