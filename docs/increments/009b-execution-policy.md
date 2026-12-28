---
status: todo
coder: claude
reviewer: codex
round: 3
code_round: 2
---
# 009b · Deterministic execution policy (uncredited)

**Authority and roles:**
- **Authority:** Z0's decisions of 2026-12-28.
- **Roles:** Claude writes this brief and the implementation. Codex reviews both, independently, in fresh read-only sessions.
- **Review history:**
  - Round 1: CHANGES from both reviews (`docs/reviews/009b-brief-round1-codex-*.md`).
  - Round 2, the single approved repair: craftsmanship GO, correctness CHANGES (`docs/reviews/009b-brief-round2-codex-*.md`). Escalated to Z0; the original repair budget is exhausted.
  - Round 3 (this revision) is an **owner-authorised exception** by Z0 on 2026-12-28. It is limited to correctness B1, S1–S3 and N1 and craftsmanship S1, S2 and N1 from round 2. It gets one fresh read-only Codex correctness confirmation, which also confirms that these changes stay within the scope of the round-2 craftsmanship GO. No further brief repair is authorised: a CHANGES escalates to Z0.

**Provenance:**
- **Branch:** `feature/009b-execution-policy`, created from the approved ledger at fb781b7.
- **Ledger contract:** `docs/increments/009a-successor-ledger.md` and `drafts/assurance/ledger/ledger.py` at fb781b7, used read-only and unchanged.
- **Baseline:** `docs/architecture/craftsmanship-baseline.md` at 151698d.

**Standing rules (baseline §6):**
- No agent executes repository code or tests.
- No agent pushes, opens a PR or publishes anything. Handoff is by git bundle.
- Nothing claims executable verification, admission, clearance or V-closure.

## Goal

Given the ledger's `Facts` and Z0's control events, decide **what kind of step should happen next**, or why nothing should. The decision is a pure, total function.

The policy owns:
- the repair, attempt and failover budgets;
- the manual pause;
- the terminal outcomes;
- ledger capacity.

It **never chooses a provider** (that is 009c).

## Boundaries

- **Ring:** domain. The policy uses no I/O, time, randomness, git, subprocess, network, environment or LLM. Risk class: **standard**.
- **Production imports** may come only from `__future__`, `dataclasses`, `enum`, `typing`, `collections.abc` and `drafts.assurance.ledger.ledger`. The ledger's public names are used read-only.
- **Test imports** may additionally come from `pytest`, `ast`, `pathlib`, `datetime` (for the aware UTC `last_at` of ledger projections) and `drafts.assurance.policy.policy`.
- **Never import** `drafts/assurance/routing/` (009c). 009b and 009c never import each other.
- **Location:** `drafts/assurance/policy/policy.py`, with tests in `drafts/assurance/policy/tests/test_policy.py`.

## Inputs

1. **`facts: ledger.Facts`**, the exact type at fb781b7, as produced by `ledger.fold` or `ledger.apply`. The policy never calls `fold`, `append`, `apply` or the codec, so it relies on no unresolved ledger behaviour. It reads only these fields:
   - `started`;
   - `next_assignment`;
   - `open_assignment`;
   - `steps`, as `StepFact.step`, `.role`, `.assignments` and `.completed`;
   - `outcomes`, as `OutcomeFact.assignment` and `.exit_class`;
   - `verdicts`, as `VerdictFact.step` and `.verdict`.

   It doesn't re-validate the ledger's structural rules. The ledger's strings are compared only inside the policy rules that use them. A ledger role is converted to the `Role` enum in one place.
2. **`controls: tuple[object, ...]`**, in the order Z0 issued them. The valid controls are exactly three frozen dataclasses, matched by exact class (`type(c) is PauseRequested`, and so on). A subclass is an `unknown_control`:
   - `PauseRequested()`;
   - `Resumed()`;
   - `FailoverGrant(count: int)`.

   Anything else is rejected (see below). Authenticating the source of a control is an application concern.
3. **`config: PolicyConfig(attempt_bound: int, failover_bound: int)`**, a frozen dataclass; A and F name its fields. Each must satisfy `type(value) is int` and lie in 1–100. `__post_init__` raises `ValueError` otherwise, so `bool` and other `int` subclasses are refused.

**Constants:**
- `REPAIR_LIMIT = 2` comes from OPERATING.md and isn't configurable.
- `LEDGER_MAX = 2147483647` is the ledger's inclusive bound on assignment and step numbers (ledger brief §1). The ledger doesn't export it, so the policy restates it as a named contract constant.

## Evaluation

`evaluate(facts, controls, config) -> Evaluation | Rejected` is pure. It works in two stages.

**Control validation.** Controls are checked in order, starting from `paused = False`. The **first** invalid control gives `Rejected(reason: RejectReason, index: int)`, a frozen dataclass whose `index` is zero-based. `RejectReason` is an enum:

| Reason | When |
|---|---|
| `unknown_control` | The object's exact class isn't one of the three control classes |
| `already_paused` | A `PauseRequested` while paused |
| `not_paused` | A `Resumed` while not paused |
| `invalid_grant` | A `FailoverGrant.count` for which `type(count) is int` fails, or that isn't in 1–F |

**`Evaluation` fields.** Otherwise `evaluate` returns `Evaluation`, a frozen dataclass. In the definitions below, an outcome's role is the `role` of the `StepFact` whose `assignments` contains its assignment.

| Field | Definition |
|---|---|
| `paused` | True if the last pause/resume control is `PauseRequested` |
| `repair_used` | The number of `verdicts` with `verdict == "CHANGES"`, plus the number of coder outcomes with `exit_class == "semantic_failure"` |
| `failover_used` | The number of outcomes with `exit_class` in {`quota`, `auth`} |
| `failover_limit` | F plus the sum of every `FailoverGrant.count` |
| `attempts_in_step` | The attempt charges in the **last** step (0 if there are no steps) |
| `max_step_attempts` | The largest attempt-charge count over **all** steps (0 if none) |

**What charges attempts:** an outcome with `exit_class` in {`timeout`, `crash`}, or a reviewer outcome with `semantic_failure`.

**One outcome, one count:**

| Outcome | Coder | Reviewer |
|---|---|---|
| `ok` | none | `GO`: none; `CHANGES`: repair (through `verdicts`) |
| `semantic_failure` | repair | attempt |
| `quota`, `auth` | failover | failover |
| `timeout`, `crash` | attempt | attempt |

**Lifetimes.** Repair and failover counts last for the whole increment. Attempts are counted per step. All counts are derived from the facts, so no provider switch, pause or resume can change them.

## Decision

`decide(facts, controls, config) -> Decision` is pure and total. If `evaluate` returns `Rejected`, `decide` returns it unchanged. Otherwise the **first** matching row applies:

| # | Condition | Decision |
|---|---|---|
| 1 | `paused` | `Wait(z0_pause)` |
| 2 | `not facts.started` | `Wait(not_started)` |
| 3 | `repair_used >= REPAIR_LIMIT` | `Blocked(repair_exhausted)` |
| 4 | `max_step_attempts >= A` | `Blocked(attempt_exhausted)` |
| 5 | The last step's role is `reviewer` and its verdict is `GO` | `Done()` |
| 6 | `open_assignment` is set | `Wait(outcome_pending)` |
| 7 | `failover_used >= failover_limit` | `Wait(failover_exhausted)` |
| 8 | `next_assignment > LEDGER_MAX` | `Blocked(capacity_exhausted)` |
| 9 | There are no steps | `Launch(coder, 1)` |
| 10 | The last step is completed, with role `coder` | `Launch(reviewer, last + 1)` |
| 11 | The last step is completed, with role `reviewer` (CHANGES) | `Launch(coder, last + 1)` |
| 12 | The last step is incomplete, and its last outcome is a coder `semantic_failure` | `Launch(coder, last + 1)` |
| 13 | The last step is incomplete, any other case | `Launch(that step's role, last)` |

**Why the rows are ordered this way:**
- **Row 1** comes first, so a valid manual pause hides every other outcome, including `not_started`, until Z0 resumes.
- **Rows 3 and 4** fail closed over the **whole** history, before `Done`. An attempt exhaustion in an earlier step can't later become `Done`.
- **Row 7:** the failover hold is released only when `failover_limit > failover_used`, through cumulative grants. A `Resumed` never releases it.
- **Row 8:** every step has at least one assignment, and steps advance by at most one. So a new step number, `last + 1`, is never greater than `next_assignment`. Guarding `next_assignment` therefore bounds both the assignment and the step of any `Launch`.
- **Rows 9–13** pick a role and step that the ledger's structural rules 7–9 accept. The caller builds `Assigned` with `role.value`, the ledger's exact string.

**The decision types** are frozen dataclasses:
- `Wait(reason: WaitReason)`. `WaitReason` has the members `z0_pause`, `not_started`, `outcome_pending` and `failover_exhausted`.
- `Blocked(reason: BlockReason)`. `BlockReason` has the members `repair_exhausted`, `attempt_exhausted` and `capacity_exhausted`.
- `Done()`.
- `Launch(role: Role, step: int)`. `Role` has the members `coder` and `reviewer`.
- `Rejected(reason: RejectReason, index: int)`.

## Craftsmanship (baseline §§1–5)

- **The table is the behavioural specification.** `decide` keeps the precedence explicit. It may keep the leading guards (rows 1 and 2) itself and delegate the remaining hold and terminal conditions and the launch choice to cohesive helpers, each within the §5 limits. No helper count is prescribed. There is no table interpreter, registry or per-row function.
- **Counting** may share one outcome classification and one assignment-to-step association. Don't repeat the rule.
- **Typing is strict.** There is no `Any`, and no port, because there is no I/O.

## Acceptance tests P1–P12 (written first; static review only; no agent runs them)

**Fixtures:**
- Tests build `ledger.Facts` literals directly and never call `ledger.fold`, `append`, `apply` or the codec. A small helper may assemble the literals from a literal history. Expected values are literals.
- **Ledger projections** are the default fixture. Each is a state `ledger.apply` could reach from `EMPTY` through a valid history, field for field. A started projection carries an `increment`, a `config_digest` and an aware UTC `last_at` (`datetime(..., tzinfo=timezone.utc)`). The fields the policy reads keep their ledger relationships: `next_assignment` is one more than the highest assignment (1 if none); `open_assignment` matches the last step's unclosed assignment; each closed assignment has its outcome; each completed reviewer step has its verdict. Unread fields (`current_step`, `coders`, providers) take values consistent with that history.
- **Synthetic boundary states** are deliberately constructed states no practical history reaches. Only P9 uses them. Each is built by a separately named helper or variable marked `synthetic`, starts from a ledger projection, and overrides only `next_assignment`, without materialising the preceding history. A synthetic state is never used to show ordinary behaviour.
- The default config is A = 2, F = 3. Tests that need it use another F.

| Test | Positive control | Denial |
|---|---|---|
| P1 lifecycle | `EMPTY` → `Wait(not_started)`; started → `Launch(coder,1)`; after coder `ok` → `Launch(reviewer,2)`; after reviewer `ok`+`GO` → `Done()` | An always-`Wait` or always-`Done` stub fails the exact sequence |
| P2 repair | One CHANGES → `Launch(coder,3)` and `repair_used=1`; a lone coder `semantic_failure` → `Launch(coder, last+1)` | A 2nd CHANGES → `Blocked(repair_exhausted)`; CHANGES plus a coder `semantic_failure`, in either order → the same; a later `GO` still gives `Blocked` |
| P3 attempts | One `timeout` → `Launch(coder,1)`; step 1 with one `timeout` then `ok`, then reviewer `GO` → `Done()`; after step 1 holds one attempt, step 2 has `attempts_in_step=0` and `max_step_attempts=1` | Two `timeout`/`crash` in one step → `Blocked(attempt_exhausted)`, and with A=1 the first does it; step 1 with two timeouts followed by reviewer step 2 `GO` → `Blocked(attempt_exhausted)`, not `Done` |
| P4 failover | `quota` → `Launch(same role, same step)` with `failover_used=1`, repair and attempts unchanged; after 3 failovers, `FailoverGrant(1)` → `Launch`, and the 4th → `Wait(failover_exhausted)`; cumulative `FailoverGrant(1)`, `FailoverGrant(1)` over 4 failovers → `Launch`; with F=5, `FailoverGrant(5)` is valid | 3 failovers with no grant → `Wait(failover_exhausted)`; adding pause then resume doesn't release it |
| P5 pause | `PauseRequested` → `Wait(z0_pause)` for `EMPTY`, started with no steps, outcome pending, `Done`, `Blocked` and failover exhausted; after `Resumed`, each returns its exact unpaused decision | A pause leaves every count unchanged |
| P6 controls | `(PauseRequested(), Resumed(), PauseRequested())` is valid and paused | Each is rejected with `Rejected(reason, index)` from both `evaluate` and `decide`: `(Resumed(),)` → `not_paused, 0`; `(PauseRequested(), PauseRequested())` → `already_paused, 1`; `(FailoverGrant(0),)`, `(FailoverGrant(4),)`, `(FailoverGrant(True),)`, `(FailoverGrant(1.0),)` and a grant whose count is an instance of a test-local `int` subclass → `invalid_grant, 0`; `(object(),)` and an instance of a test-local subclass of `PauseRequested` → `unknown_control, 0`; `(PauseRequested(), Resumed(), Resumed(), object())` → `not_paused, 2`, the first error |
| P7 overlap | Coder step 1 with three `quota` outcomes: with a fourth, open assignment → `Wait(outcome_pending)`; without it and with `FailoverGrant(1)` → `Launch(coder, 1)`. An open assignment after repair exhaustion → `Blocked(repair_exhausted)`. A final reviewer `GO` after three failovers → `Done()`, with and without `FailoverGrant(1)` | Paused over each of these → `Wait(z0_pause)`, and resumed → the same results |
| P8 counts | For each role and outcome (reviewer `ok` split into `GO` and `CHANGES`), from comparable before and after facts in the same step: the exact deltas to `repair_used`, `failover_used` and `attempts_in_step` | No outcome changes two counts. Repair and failover counts survive a step change, a provider change, and pause then resume |
| P9 capacity (synthetic) | A synthetic state with `next_assignment = 2147483647` and a completed coder step → `Launch(reviewer, last+1)` | The same with `next_assignment = 2147483648` → `Blocked(capacity_exhausted)` |
| P10 config | `PolicyConfig(1,1)` and `PolicyConfig(100,100)` are accepted; assigning to a field afterwards raises `dataclasses.FrozenInstanceError` | `0`, `101`, `True`, `2.0` and an instance of a test-local `int` subclass, for either field, raise `ValueError` |
| P11 imports | An AST probe over the non-empty `drafts/assurance/policy/*.py` finds only allowlisted imports, and accepts the fixture `import dataclasses` | It flags `import subprocess`, `import os`, `from drafts.assurance.routing import x`, `import anthropic`, `from theseus import coordinator` and `__import__("os")` |
| P12 determinism | `evaluate` and `decide` each give the same literal result twice; the inputs equal independently built snapshots afterwards; renaming every provider in a history leaves the decision unchanged | Changing one outcome from `ok` to `timeout` changes the decision to the literal retry `Launch` |

## Out of scope

- Provider choice, roster, cooldowns, quarantine and eligibility: these are 009c.
- Time.
- Persistence, the application use case, adapters and the entry point.
- Any ledger change. RO-1 to RO-6 stay with the ledger.

## Review and Done when

**Review materials:** each review gets only:
- this brief;
- the approval record, which names the approved brief commit and quotes verbatim the brief reviews' GOs and Z0's escalation disposition (round 2 craftsmanship GO, Z0's owner-authorised exception, round 3 correctness confirmation), in a section kept separate from the later code-review GOs;
- the baseline;
- the **candidate interval**, from the approved brief commit to the last implementation commit;
- `git log --reverse --name-status` for that interval, which shows the commit order.

**Code review of P1–P12 and the policy:** fresh read-only Codex sessions, one for **correctness** and one for **craftsmanship**. Both are required acceptance dimensions. At most two rounds, with one repair. A second CHANGES escalates to Z0.

**`done` means statically accepted only.** All of these must hold:
1. The tests were committed before the code, as the log shows.
2. The interval touches only `drafts/assurance/policy/` and this brief's front matter.
3. Both code reviews return GO with no blocking finding. Each GO is recorded verbatim in `docs/reviews/`, and any exception is independently approved.
4. The standing rules held throughout.
5. Executable verification and assurance admission are recorded as pending.
