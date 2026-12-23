# Operating guide (for every agent: Codex, Gemini, Claude, local Qwen)

Any agent can drive Theseus from this file alone. You need no other conversation and no one's permission. If the person running you says "continue", do the next thing below.

## Branches
- All increments target **`develop`** through feature pull requests. Never commit to, merge into or push `main` yourself.
- `main` holds only fully tested, reviewed code. `tools/publish.sh` (cron, no model) promotes a `develop` commit to `main` only after it re-runs `make check` itself on that exact commit, in a clean checkout, and finds a `Reviewed-By` from a provider other than the coder.

## Feature branches and merge requests (user rule, 2026-12-23)
- Every increment is coded on its own branch, `feature/<NNN-short-name>`, cut from `develop`.
- The branch is pushed, and a pull request (merge request) is raised against `develop`.
- The pull request is merged into `develop` only after an independent `VERDICT: GO` and a passing `make check` re-run by the harness on the branch tip.
- `develop` reaches `main` only through the promotion rule under Branches.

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
4. Commit with the trailer `Coded-By: <you>`, then set `status: review`. Don't change the git user: the repository is configured for "Raghu". Never add `Co-Authored-By` lines; use only the `Coded-By` and `Reviewed-By` trailers.

## Reviewing an increment (you are the reviewer, from a fresh session)
1. Read only the brief, `git diff <base>..HEAD` and the output of `make check`, which you run yourself.
2. Write `docs/reviews/NNN-round<k>-<you>.md`: findings, each with evidence, and the verdict last as `VERDICT: GO` or `VERDICT: CHANGES`.
3. On GO: set `status: done`, `reviewer: <you>`, and commit with the trailer `Reviewed-By: <you>`.
4. On CHANGES: set `status: changes`, `round: k+1`. The coder fixes from the findings. After 2 CHANGES rounds, set `blocked`.

## Hard rules
- No private-project code, data or credentials, ever. Theseus is public.
- No secrets in files or commits. `make check` scans for them.
- Don't push yourself. `tools/publish.sh` pushes feature branches and `develop` from cron, and promotes it to `main` only as described under Branches.
- To stop safely, leave the tree committed and the increment's status accurate. The next agent continues from git alone.

## Commands to run another agent headless (from the repository root)
- Codex: `codex exec -s workspace-write -C . "<prompt>"`
- Gemini: `gemini --approval-mode yolo -p "<prompt>"` (review with `--approval-mode plan`, which is read-only)
- Claude: `claude -p "<prompt>" --permission-mode acceptEdits`
- Local Qwen: `codex exec -p local -s workspace-write -C . "<prompt>"` (needs LM Studio running)

A standard prompt: `Follow OPERATING.md in this repository. Continue as <role>.`

## Commits with read-only .git
When the sandbox cannot write Git metadata, work in a temporary local clone
on the current feature branch from the clean checkout. Use the original checkout's configured
name and email for each commit via Git's command-line configuration. Run
checks in the clone with the checkout's .venv linked into it. Leave the
original checkout clean or copy back the exact committed tree for handoff. From the clone, set BASE to the original feature branch
SHA and RUNS to the original checkout's absolute runs directory, then run:

```sh
ref=$(git symbolic-ref HEAD)
case "$ref" in refs/heads/feature/*) ;; *) exit 1 ;; esac
git bundle create "$RUNS/feature.bundle.tmp" "^$BASE" "$ref" &&
    mv -n "$RUNS/feature.bundle.tmp" "$RUNS/feature.bundle"
```

The coordinator verifies this single-branch bundle before selecting work
and after each agent exits. It accepts only a fast-forward on the checked-out feature branch and
removes the bundle after success. A refused bundle stays in place and
stops dispatch. Do not overwrite a pending bundle.
