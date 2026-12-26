# Research observations

Kept separate from implementation status. Each entry is an observation, with its source, not a verified result.

1. **Self-run gates can be escaped by the candidate** (incident 2026-12-25). Running a candidate's own `make check` with the agent's credentials let candidate code act as the agent. Lesson: authority must come from observations made outside the candidate's reach (architecture contract §2b).
2. **Plan review converged slowly, then implementation review still found 16 blocking issues.** The 008 plan took nine Codex rounds. The first implementation review found that many tests could pass vacuously: crash output credited as a result, denials unrelated to the control, reversals checking a different thing (`docs/reviews/008-round1-codex.md` findings 6 to 9). Lesson: a test's denial, positive control and reversal must observe the same mechanism, and a probe counts only after a clean, complete run.
3. **Cross-model review finds different classes of defect.** The coder's own static checks (Ruff, secret scan) passed, while the independent reviewer found semantic gaps: deadline races, unbound installs, optional freshness checks. Neither check substitutes for the other.
4. **Fail-closed needs every exit path enumerated.** Round-1 findings 1 and 2 were both "a path where an exception or a late event skipped the check". A useful review heuristic: list every way control leaves a function, including interrupts and timeouts.
