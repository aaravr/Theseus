# Commit authorship and provenance

Theseus studies autonomous coding, so who or what wrote each change is part of the evidence. Nothing is hidden, and every AI contribution is recorded.

| Change | Git author | Trailers |
|---|---|---|
| Human-led design, methodology, decisions | Raghu Ethirajan | — |
| Human-led code written with an AI assistant | Raghu Ethirajan | `AI-Assisted-By: <tool> (<model>)` |
| Theseus framework code written by an agent (Codex, Gemini, Claude, Qwen) | Raghu Ethirajan | `AI-Assisted-By: <harness> (<model>)`, `Coded-By:` |
| Autonomous experimental coding, in benchmark-project workspaces only | Theseus Bot | `Agent: Theseus`, `Provider:`, `Harness:`, `Model:`, `Run-ID:`, `Increment:`, `Coded-By:` |
| Independent review, verdict GO | (the review commit's author, as above) | `Reviewed-By: <provider>`; the full review lives in `docs/reviews/` |
| Independent review, verdict CHANGES | (as above) | none: `Reviewed-By` means approval, so a CHANGES review never carries it, and never carries `Coded-By` |
| Integration and release | Raghu Ethirajan, by merging pull requests | — |

**Theseus Bot** is a git identity, not an agent or a GitHub account. It stands for the autonomous Theseus runtime when it builds a benchmark application, whichever model did the coding. The execution ledger records the actual provider, model, reviewer, checkpoints, verification and any substitutions. Workspaces set `user.name "Theseus Bot"` and `user.email "theseus-bot@noreply.theseus.invalid"`, a reserved domain that never routes. The framework repository itself is always committed under Raghu Ethirajan.

**Trailers are provenance, not authority.** Who coded and who reviewed is decided by the launch records that the launcher (Z1 in `docs/architecture-contract.md`) keeps for every run. Z1 writes the trailers as a readable copy. Z1 refuses a commit that has no launch record, or whose trailer disagrees with it. Independence is checked against the providers of every commit reachable from the head and not from the base, merged side branches included. Agents return local git bundles only. Only Z1 pushes feature branches, opens pull requests and posts checks, and only Z0 merges.

Rules:
- Subjects follow Conventional Commits: `feat(scope): …`, `fix(…)`, `docs(…)`, `test(…)`, `chore(…)`.
- Never use `Co-Authored-By`. Provenance trailers are plain text, not GitHub co-author attribution.
- `Coded-By` and `Reviewed-By` stay machine-readable (`codex`, `gemini`, `claude`, `qwen-local`): the publish and merge rules depend on them.
- Coding and approval are separate commits. A coder's commits carry `Coded-By` and never `Reviewed-By`; the reviewer's own commit carries `Reviewed-By` only on GO.
- Every change reaches `develop` or `main` through a pull request with a GO review from a provider that did not write it. That includes human-led and Claude-written docs. No direct pushes.
- Keep the history meaningful: one pull request per increment, with a clear subject and body. Disagreements between reviewers are recorded in the review files, not hidden.

Examples:

A coder's commit, then the reviewer's GO commit:

```
feat(routing): enforce cross-provider review independence

Prevent candidate authors from reviewing their own changes.
Preserve provenance across provider failover.

AI-Assisted-By: Codex (gpt-5.5)
Coded-By: codex
```

```
docs(review): 006 round 1, GO

AI-Assisted-By: Claude Code (claude-sonnet-5.5)
Reviewed-By: claude
```

A review that requests changes carries neither trailer:

```
docs(review): 006 round 1, CHANGES

AI-Assisted-By: Claude Code (claude-sonnet-5.5)
```

An autonomous run in a benchmark workspace:

```
feat(recovery): resume interrupted coding increment

Agent: Theseus
Provider: OpenAI
Harness: Codex
Model: gpt-5.5
Run-ID: experiment-0042
Increment: 005
Coded-By: codex
```
