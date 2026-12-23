# Commit authorship and provenance

Theseus studies autonomous coding, so who or what wrote each change is part of the evidence. Nothing is hidden, and every AI contribution is recorded.

| Change | Git author | Trailers |
|---|---|---|
| Human-led design, methodology, decisions | Raghu Ethirajan | — |
| Human-led code written with an AI assistant | Raghu Ethirajan | `AI-Assisted-By: <tool> (<model>)` |
| Theseus framework code written by an agent (Codex, Gemini, Claude, Qwen) | Raghu Ethirajan | `AI-Assisted-By: <harness> (<model>)`, `Coded-By:` |
| Autonomous experimental coding, in benchmark-project workspaces only | Theseus Bot | `Agent: Theseus`, `Provider:`, `Harness:`, `Model:`, `Run-ID:`, `Increment:`, `Coded-By:` |
| Independent review | (the review commit's author, as above) | `Reviewed-By: <provider>`; the full review lives in `docs/reviews/` |
| Integration and release | Raghu Ethirajan, by merging pull requests | — |

**Theseus Bot** is a git identity, not an agent or a GitHub account. It stands for the autonomous Theseus runtime when it builds a benchmark application, whichever model did the coding. The execution ledger records the actual provider, model, reviewer, checkpoints, verification and any substitutions. Workspaces set `user.name "Theseus Bot"` and `user.email "theseus-bot@noreply.theseus.invalid"`, a reserved domain that never routes. The framework repository itself is always committed under Raghu Ethirajan.

Rules:
- Subjects follow Conventional Commits: `feat(scope): …`, `fix(…)`, `docs(…)`, `test(…)`, `chore(…)`.
- Never use `Co-Authored-By`. Provenance trailers are plain text, not GitHub co-author attribution.
- `Coded-By` and `Reviewed-By` stay machine-readable (`codex`, `gemini`, `claude`, `qwen-local`): the publish and merge rules depend on them.
- Keep the history meaningful: one pull request per increment, with a clear subject and body. Disagreements between reviewers are recorded in the review files, not hidden.

Examples:

```
feat(routing): enforce cross-provider review independence

Prevent candidate authors from reviewing their own changes.
Preserve provenance across provider failover.

AI-Assisted-By: Claude Code (claude-opus-5.5)
Reviewed-By: codex
```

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
