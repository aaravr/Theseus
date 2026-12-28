---
status: proposed
coder:
reviewer:
round: 1
---
# 009b · Deterministic execution policy (uncredited)

**Authority:** Z0's decisions of 2026-12-28. Z0 asked for this policy to be drafted against the exact approved ledger contract and the architecture baseline, and to stay independent of 009c.

**Roles** follow the rotation:
- **Claude** writes this brief and the implementation.
- **Codex** reviews both, independently, in fresh read-only sessions.

**Provenance:**
- **Branch:** `feature/009b-execution-policy`, created from the approved ledger at fb781b7 on `feature/009a-successor-ledger`.
- **Ledger contract:** `docs/increments/009a-successor-ledger.md` and `drafts/assurance/ledger/ledger.py` at fb781b7, used read-only.
- **Baseline:** `docs/architecture/craftsmanship-baseline.md` at 151698d on `feature/architecture-baseline`.

The increment is **uncredited**:
- No agent executes repository code or tests, and no provider is run by the code.
- No agent pushes, opens or updates a PR, or publishes a check or status. Agents hand work over as git bundles.
- It claims no invariant, admission, containment clearance or V-obligation closure.
- Static review acceptance and executable verification are recorded separately. Executable verification stays pending until Z0 runs the tests personally, or until 0A.R permits agent execution.

## Goal

Given the ledger's `Facts` and a short stream of Z0 control events, the policy answers **what kind of step should happen next**, or why nothing should. The answer is a pure, total function.

The policy is the home for:
- the repair, attempt and failover budgets;
- the manual pause;
- the terminal outcomes.

It **does not choose a provider.** That belongs to 009c.

## Boundaries

- **Ring:** domain (baseline §1). It contains no I/O, `subprocess`, filesystem, network, environment, wall clock, randomness, git or LLM invocation.
- **Imports:**
  - the production module may import only `__future__`, `dataclasses`, `enum`, `typing`, `collections.abc`, and `drafts.assurance.ledger.ledger` (read-only use of its public names);
  - the tests may also import `pytest`, `ast` and `pathlib`.
- **Forbidden dependency:** nothing under `drafts/assurance/routing/` (009c), now or later. 009b and 009c never import each other.
- **No time input.** Cooldowns are routing (009c). This policy is a function of facts, controls and config only.
- **Location:** `drafts/assurance/policy/policy.py`, with tests in `drafts/assurance/policy/tests/test_policy.py`.
- **Risk class:** **standard** (baseline §6). It is pure logic: it parses no untrusted bytes and holds no authority over execution or publication.

## Inputs

1. **`facts: ledger.Facts`.** This is the exact type from fb781b7. Its `role`, `exit_class` and `verdict` fields are the ledger's strings.

   The policy reads only these fields:
   - `started`;
   - `open_assignment`;
   - `steps`;
   - `outcomes`;
   - `verdicts`.

   It assumes the `Facts` came from `ledger.fold` or `ledger.apply`. It does not re-validate the ledger's structural rules.

2. **`controls: tuple[Control, ...]`**, in the order Z0 issued them. `Control` is one of three frozen dataclasses:
   - `PauseRequested()`;
   - `Resumed()`;
   - `FailoverGrant(count: int)`.

   The controls are Z0's by construction. Authenticating their source is an application or adapter concern, out of scope here.

3. **`config: PolicyConfig`**, a frozen dataclass with:
   - `attempt_bound: int`, written **A**;
   - `failover_bound: int`, written **F**.

   Each must be an `int` (not a `bool`) in 1–100. `PolicyConfig.__post_init__` raises `ValueError` otherwise, which is edge validation (baseline §2).

   The **repair limit is the constant `REPAIR_LIMIT = 2`** (OPERATING.md). It isn't configurable.

## Derived counts (`evaluate`)

`evaluate(facts, controls, config) -> Evaluation | InvalidControls` is pure. It returns:
- `InvalidControls(reason, index)` for the **first** invalid control;
- otherwise `Evaluation`, a frozen dataclass with the fields below.

**`InvalidControls` reasons:**

| Reason | When |
|---|---|
| `already_paused` | A `PauseRequested` while paused |
| `not_paused` | A `Resumed` while not paused |
| `invalid_grant` | A `FailoverGrant.count` that isn't an `int` (and not a `bool`) in 1–F |
| `unknown_control` | Any object that isn't one of the three control types |

**`Evaluation` fields:**

| Field | Definition, given that an assignment's **role** is the `role` of the `StepFact` whose `assignments` contains it |
|---|---|
| `repair_used` | The number of `verdicts` with `verdict == "CHANGES"`, plus the number of `outcomes` with role `coder` and `exit_class == "semantic_failure"` |
| `failover_used` | The number of `outcomes` with `exit_class` in {`quota`, `auth`} |
| `failover_limit` | F plus the sum of `FailoverGrant.count` |
| `attempts_in_step` | For the last `StepFact` (0 if there are no steps): its outcomes with `exit_class` in {`timeout`, `crash`}, or with role `reviewer` and `exit_class == "semantic_failure"` |
| `paused` | True when the last of the `PauseRequested` and `Resumed` controls is a `PauseRequested` |

**One outcome, one counter.** Every exit class charges at most one count:

| `exit_class` | Coder outcome | Reviewer outcome |
|---|---|---|
| `ok` | none | none (a CHANGES verdict charges repair through `verdicts`) |
| `semantic_failure` | repair | attempt |
| `quota`, `auth` | failover | failover |
| `timeout`, `crash` | attempt | attempt |

**Lifetimes:**
- Repair and failover counts last for the whole increment.
- The attempt count is per step: a new step starts at 0.
- No provider switch, pause or resume changes any count. That holds by construction, because the counts are derived from the facts.

## Decision (`decide`)

`decide(facts, controls, config) -> Decision` is pure and total. On `InvalidControls`, it returns `Rejected(reason, index)`. Otherwise it applies the **first** matching row:

| # | Condition | Decision |
|---|---|---|
| 1 | `not facts.started` | `Wait(not_started)` |
| 2 | `paused` | `Wait(z0_pause)`. This applies in **every** state, including terminal and in-flight ones. Only a later `Resumed` releases it |
| 3 | `repair_used >= REPAIR_LIMIT` | `Blocked(repair_exhausted)` |
| 4 | `attempts_in_step >= A` | `Blocked(attempt_exhausted)` |
| 5 | The last step's role is `reviewer` and it carries a `GO` verdict | `Done` |
| 6 | `open_assignment` is set | `Wait(outcome_pending)` |
| 7 | `failover_used >= failover_limit` | `Wait(failover_exhausted)`. Only a `FailoverGrant` releases it |
| 8 | There are no steps | `Launch(coder, step=1)` |
| 9 | The last step is completed, with role `coder` | `Launch(reviewer, step=last+1)` |
| 10 | The last step is completed, with role `reviewer` (so its verdict is CHANGES) | `Launch(coder, step=last+1)` (a repair round) |
| 11 | The last step is incomplete, and its last outcome is a coder `semantic_failure` | `Launch(coder, step=last+1)` (a repair round) |
| 12 | The last step is incomplete, any other case | `Launch(same role, step=last)` (a retry or failover of the same step) |

**Why the order is what it is:**
- Rows 3 and 4 come before row 5, so the policy **fails closed**. A history that reached a block can't report `Done` afterwards.
- Row 2 comes first among the active conditions, so a manual pause hides every other outcome until Z0 resumes. Codex's 009 round 2 B2 asked for exactly this.
- `Launch` names a **role and a step, never a provider**. Its step agrees with the ledger's structural rules 7–9: either the same incomplete step, or `current_step + 1`.

**The output types:**
- `Wait(reason: WaitReason)`, where `WaitReason` has the members `not_started`, `z0_pause`, `outcome_pending` and `failover_exhausted`;
- `Blocked(reason: BlockReason)`, where `BlockReason` has the members `repair_exhausted` and `attempt_exhausted`;
- `Done()`;
- `Launch(role: Role, step: int)`, where `Role` has the members `coder` and `reviewer`;
- `Rejected(reason, index)`.

All are frozen dataclasses. All three vocabularies are enums.

## Craftsmanship requirements (baseline, applied)

- Meet the baseline §5 limits:
  - functions: target 15–25 lines, maximum 40;
  - cyclomatic complexity: target 5, maximum 8;
  - cognitive complexity: target 7, maximum 10;
  - nesting: target 2, maximum 3;
  - parameters: target 3–4, maximum 5.

  The expected size is **about 150–200 production lines in one module**. That is one cohesive responsibility, so no split is needed.
- Strict typing. No `Any`, and no untyped dict records.
- Each derived count is one small, named function. `decide` reads as the table above, one condition per guard.
- Write no abstraction the table doesn't need:
  - no strategy classes;
  - no registries;
  - no ports, since there is no I/O.

## Acceptance tests (written first; static review only; no agent runs them)

**Fixtures.** The tests build `ledger.Facts` values directly, as literals. A helper may assemble `StepFact`, `OutcomeFact` and `VerdictFact` tuples from short literal histories. Every expected decision is a literal.

**Default config.** `A = 2`, `F = 3`. "Step" means the ledger's step number.

| Test | Positive control | Denial |
|---|---|---|
| P1 lifecycle | `EMPTY` → `Wait(not_started)`; started → `Launch(coder,1)`; coder `ok` → `Launch(reviewer,2)`; reviewer `ok`+`GO` → `Done` | An always-`Wait` or always-`Done` stub fails this exact sequence |
| P2 repair | One CHANGES → `Launch(coder,3)` with `repair_used=1`; a coder `semantic_failure` alone → `Launch(coder, last+1)` | A second CHANGES → `Blocked(repair_exhausted)`; CHANGES plus a coder `semantic_failure`, in either order → `Blocked(repair_exhausted)`; a GO recorded after exhaustion still gives `Blocked` (fail closed) |
| P3 attempts | One `timeout` in step 1 → `Launch(coder,1)` (a retry); a reviewer `semantic_failure` charges attempt, not repair; the first step after a completed one starts at `attempts_in_step=0` | The second `timeout`/`crash` in the same step → `Blocked(attempt_exhausted)`; with `A=1`, the first does |
| P4 failover | `quota` → `Launch(same role, same step)` with `failover_used=1`, repair and attempts unchanged; after the 3rd `quota`/`auth`, `FailoverGrant(1)` → `Launch`, then the 4th → `Wait(failover_exhausted)` again | The 3rd `quota`/`auth` with no grant → `Wait(failover_exhausted)`; a `Resumed` doesn't release it (and is `Rejected(not_paused, i)` if not paused); `FailoverGrant(0)`, `FailoverGrant(4)` and `FailoverGrant(True)` → `Rejected(invalid_grant, i)` |
| P5 pause | `PauseRequested` → `Wait(z0_pause)` from each of: the start, outcome pending, `Done`, `Blocked`, failover exhausted. After `Resumed`, each returns to its unpaused decision exactly | A second `PauseRequested` → `Rejected(already_paused, 1)`; `Resumed` first → `Rejected(not_paused, 0)`; an unknown object → `Rejected(unknown_control, i)` |
| P6 in flight | An open assignment → `Wait(outcome_pending)` | Never a `Launch` while an assignment is open |
| P7 one counter | For each `exit_class` × role, the exact count deltas in the counter table | No outcome changes two counts |
| P8 config | `PolicyConfig(1,1)` and `PolicyConfig(100,100)` are accepted | `0`, `101`, `True` and `2.0` for either field raise `ValueError` |
| P9 imports | An AST probe over `drafts/assurance/policy/*.py` (non-empty) finds only allowlisted imports | It flags the fixture sources `import subprocess`, `import os`, `from drafts.assurance.routing import x`, `import anthropic` and `from theseus import coordinator` |
| P10 determinism | The same inputs, twice, give equal results; the inputs are unchanged afterwards | — |

## Out of scope

- Provider choice, roster, cooldowns, quarantine and eligibility: these are 009c.
- Time.
- Persistence, the application use case, adapters and the entry point.
- Any change to the ledger. The ledger's regression obligations RO-1 to RO-6 **stay with the ledger** and are not absorbed here.

## Review and budget

**Brief review:** fresh read-only Codex sessions, one for **correctness** and one for **craftsmanship** (the standard class).

**Code review:**
- The same pair, fresh, given only this brief, the approval record, the diff and the baseline.
- At most **two review rounds, with one repair between them**, for each of the brief and the code. A second CHANGES escalates to Z0.
- Nothing is reviewed by its author's provider.

## Done when

`done` means **statically accepted, with execution deferred**. All of these hold:
1. The tests were committed before the code.
2. The candidate diff touches only `drafts/assurance/policy/` and this brief's front matter.
3. Correctness and craftsmanship each return GO, from fresh Codex sessions, with no blocking finding and any exceptions independently approved.
4. No agent pushed, opened a PR or published anything.
5. Executable verification and assurance admission are recorded as pending.
