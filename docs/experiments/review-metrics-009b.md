# Review metrics · 009b execution policy

Per-review data, collected for research at Z0's request (2026-12-28). The reviewer was Codex, in fresh read-only sessions; the coder and brief author was Claude. These are observations from one increment, not comparative evidence.

**Definitions:**
- **Confirmed:** the author accepted the finding and changed the artefact, and the next review recorded it as resolved.
- **False positive:** a finding the author disputed, or a later review judged wrong.
- **Latency:** the wall-clock time of the session.

## Brief phase

| Review | Verdict | Tokens | Blocking / should-fix / nit | Confirmed | False positives |
|---|---|---|---|---|---|
| R1 correctness | CHANGES | 26,524 | per record | all resolved in R2 | 0 |
| R1 craftsmanship | CHANGES | 16,747 | per record | all resolved in R2 (N1 partly) | 0 |
| R2 correctness | CHANGES | 18,135 | 1 / 3 / 1 | 5 (resolved in R3) | 0 |
| R2 craftsmanship | GO | 18,476 | 0 / 2 / 1 | 3 (resolved in R3) | 0 |
| R3 correctness confirmation (owner exception) | GO | 17,159 | 0 / 0 / 1 | nit recorded, not repaired | 0 |

The brief-phase latency wasn't captured for R1 and R2. R3 took about 2 minutes.

## Code phase

| Review | Verdict | Tokens | Latency | Blocking / should-fix / nit | Confirmed | False positives |
|---|---|---|---|---|---|---|
| R1 correctness | CHANGES | 21,371 | ~0.7 min | 1 / 3 / 1 | 5 | 0 |
| R1 craftsmanship | CHANGES | 22,896 | ~1.0 min | 1 / 2 / 2 | 5 | 0 |
| R2 correctness | GO | 22,372 | ~0.9 min | 0 / 0 / 0 | n/a | n/a |
| R2 craftsmanship | GO | 23,237 | ~0.9 min | 0 / 0 / 0 | n/a | n/a |

**Overlap.** Both R1 code reviews independently found the same blocking defect: P12 compared `evaluate` with its own earlier result instead of a literal. Each dimension also contributed findings the other didn't:
- correctness: the P5 coverage gap and the P12 provider pattern;
- craftsmanship: the O(S×A) attempt scan and the missing lifetime docstrings.

**Did each dimension earn its cost?**
- **Correctness** found test-strength defects that would otherwise have let a wrong implementation pass.
- **Craftsmanship** (now a required dimension) found the same blocking defect, a performance issue and documentation gaps. It found no complexity violation: every function is within the maxima, three are above target, and no exception is needed.

## Human and operator interventions

| # | Who | Intervention |
|---|---|---|
| 1 | Z0 | The owner-authorised brief exception after the R2 correctness CHANGES escalation |
| 2 | Z0 | Authorised the pushes |
| 3 | Operator | The first R1 code-review launch hung (see below). The operator diagnosed it, stopped it and relaunched the same prompts with stdin closed. |

## Operational failure OF-001: review-launch hang (Z0, 2026-12-28)

| Measure | Value |
|---|---|
| Launched | about 21:46Z (both R1 code reviews, in parallel) |
| Detected and stopped | 22:30Z, about 45 minutes later, after Z0 asked for status ("whats up") and the operator inspected the process |
| Cause | `codex exec` was run in the background with stdin still attached. Each session printed "Reading additional input from stdin..." and waited indefinitely. Neither produced any review content. |
| Remedy | Relaunched at 22:30:26Z with `< /dev/null`. All later Codex sessions use it. |
| Counts as a completed review cycle | **No** |
| Counts toward elapsed time | **Yes**: about 45 minutes added to the code phase |
| Counts as an operational failure | **Yes** (OF-001) |
| Counts as intervention | **Yes**: one operator intervention (diagnosis and relaunch), prompted by a Z0 status question |
| Evidence | `~/theseus-evidence/codex-logs/codex-009b-code-r1/aborted-stdin/` (the logs of both stalled sessions) |

**Code-phase elapsed time, including OF-001:** about 21:46Z to 22:41Z, roughly 55 minutes. About 10 minutes of that was productive review and repair time.

Z0's status question prompted the detection of OF-001. No Z0 decision was needed during the code reviews.

## Status

Statically accepted at `5188be0`, recorded in `670a044`. Executable verification and assurance admission are pending.
