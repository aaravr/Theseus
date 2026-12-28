---
status: proposed
coder:
reviewer:
round: 1
---
# 009d · Application coordinator: next-step use case (uncredited)

**Authority and roles:**
- **Authority:** Z0, 2026-12-28, item 9: "Once 009c is statically accepted, prepare the smallest possible application coordinator increment that composes the ledger, execution policy and router through their approved contracts."
- **Status:** 009c is statically accepted at `f8d063f`.
- **Brief author:** Claude. Roles follow rotation, since Codex authored 009c.
- **Review and implementation roles:** Z0 assigns them. No review has started.

**Provenance (the approved contracts):**

| Component | Contract | Accepted at |
|---|---|---|
| Ledger | `drafts/assurance/ledger/ledger.py`, as remediated by 009a-R (`222bb3b`) | `0ee95d3` |
| Policy | `drafts/assurance/policy/policy.py` (009b) | `5188be0`, recorded at `670a044` |
| Routing | `drafts/assurance/routing/routing.py` (009c) | `bf96cab`, recorded at `f8d063f` |
| Baseline | `docs/architecture/craftsmanship-baseline.md` §7 (entry point) | `d13eabe` |

**Base: decision D1, for Z0.** This branch starts from 009c, which still contains the **unremediated** ledger (`fb781b7`). Implementation needs one tree holding the remediated ledger, 009b and 009c. `feature/009a-ledger-remediation` and `feature/009c-provider-routing` touch disjoint files, so combining them in a local integration commit on this branch has no conflicts. That is a merge of feature branches; no PR and nothing into `develop` or `main`. **Implementation does not start until Z0 approves D1.** Implementing against the unremediated ledger is not an option: 009d must not depend on M1 or L1.

**Standing rules:**
- No agent executes repository code or tests.
- No agent pushes, opens a PR, publishes or dispatches.
- Nothing claims executable verification, admission, clearance or V-closure.
- The legacy coordinator (`theseus/coordinator.py`) is not imported, extended or resumed.

## Goal

Add one pure application use case. It answers **"what happens next, and exactly which ledger event would record it?"** by composing the three components through their public contracts only.

It performs nothing. It returns an intent and, for a launch, the proposed `Assigned` event. The caller later decides whether to append that event. This is the decision core behind the baseline §7 `AdvanceIncrement` use case. Ports, adapters, persistence and the entry point stay out of scope until a later, separately approved increment.

## Boundaries

- **Ring:** application.
  - No I/O, clock, environment, subprocess, network, LLM or git.
  - Time comes in as `now`.
  - No port exists yet, because nothing here performs I/O (YAGNI, baseline §4).
- **Risk class: standard.** It parses no untrusted bytes and executes nothing. Its output is an intent with no authority. Z0 may raise the class; the brief proposes correctness and craftsmanship, plus security because it is the composition point for reviewer independence.
- **Production imports:** only `__future__`, `dataclasses`, `datetime`, `typing`, `drafts.assurance.ledger.ledger`, `drafts.assurance.policy.policy` and `drafts.assurance.routing.routing`.
- **Test imports:** additionally `pytest`, `ast`, `pathlib` and `drafts.assurance.application.coordinator`.
- **Never import:**
  - `theseus/` (the legacy coordinator);
  - any provider SDK;
  - private names (`_x`) of any component.
- **Location:** `drafts/assurance/application/coordinator.py`, with tests in `drafts/assurance/application/tests/test_coordinator.py`.
- **No component changes.** Ledger, policy and routing are used read-only and unchanged.

## Inputs

`next_step(log, controls, policy_config, routing_history, routing_config, now)`:

| Input | Type | Passed to |
|---|---|---|
| `log` | exact `tuple[ledger.Record, ...]` | `ledger.fold`, which raises `TypeError` on anything else (ledger R1) |
| `controls` | `tuple[object, ...]` | `policy.decide` |
| `policy_config` | exact `policy.PolicyConfig` | `policy.decide` |
| `routing_history` | `tuple[object, ...]` | `routing.choose` |
| `routing_config` | exact `routing.RoutingConfig` | `routing.choose` |
| `now` | `datetime` | `routing.choose`, and the proposed event's `at` |

**Exact config types (RT-3).** `next_step` raises `TypeError` unless `type(policy_config) is PolicyConfig` and `type(routing_config) is RoutingConfig`. A subclass that skips validation is refused. Configs mutated through `object.__setattr__` remain a caller obligation, recorded as residual.

**Six parameters.** This exceeds the §5 maximum of 5. Options:
- **(a)** Request an exception: every input is an independent, explicit dependency (§2), and bundling them adds a wrapper that decides nothing.
- **(b)** Bundle the two configs into a frozen `CoordinatorConfig(policy, routing)`, which brings it to 5 at the maximum.

**The brief recommends (b),** to stay within the limits without needing an exception. The reviewer may confirm or reject that.

## Behaviour

1. **Facts.** `facts = ledger.fold(log)`. Its exceptions (`IntegrityError`, `LedgerRejection`, `TypeError`) propagate unchanged. A corrupt log is never turned into a decision.
2. **Policy.** `decision = policy.decide(facts, controls, config.policy)`. `Wait`, `Blocked`, `Done` and policy `Rejected` return unchanged, wrapped as `Hold(decision)`. Routing is not consulted.
3. **Route.** For `policy.Launch(role, step)`: `route = routing.choose(routing.Role(role.value), facts.coders, routing_history, config.routing, now)`.
   - The role is converted **by value**, and this is the one place that happens.
   - `facts.coders` is passed as the exact tuple the ledger produces.
   - A routing `Wait` or `Rejected` returns as `Hold(route)`.
4. **Propose.** For `routing.Chosen(provider)`, return `Proposed(event=ledger.Assigned(now, facts.next_assignment, step, role.value, provider))`.

**Total by construction.** No other branch exists, and each step consumes only the previous step's typed result.

**Result types (frozen):** `Hold(reason: <one of the component results above>)` and `Proposed(event: ledger.Assigned)`. They are named and narrow. There is no generic `Result` or registry.

**Invariant.** A `Proposed` event satisfies `ledger.apply(facts, event)` being `Accepted`, given that `now` is no earlier than `facts.last_at`. The policy guarantees legal role, step and capacity (009b rows 9–13). Routing guarantees a valid, eligible provider that is not a coder when the role is reviewer. `now` ordering is a caller precondition, because `facts.last_at` is ledger state, not routing input. The tests show the invariant statically through literal expectations; nothing calls `apply` at runtime.

## Acceptance tests C1–C8 (written first; static review only; no agent runs them)

**Fixtures:**
- Logs are built in the tests from literal events, using the ledger's digest rule, the way the ledger tests do.
- The routing roster is `("alpha", "beta", "gamma")`, configuration data only.
- `T` is `datetime(2026, 12, 28, 12, tzinfo=timezone.utc)`.

| Test | Positive control | Denial |
|---|---|---|
| C1 lifecycle | Empty log → `Hold(policy.Wait(not_started))`. Started → `Proposed(Assigned(T, 1, 1, "coder", "alpha"))`. After coder `ok` → `Proposed(Assigned(T, 2, 2, "reviewer", "beta"))`. After reviewer `GO` → `Hold(policy.Done())` | A stub that always proposes, or always holds, fails the exact sequence |
| C2 author exclusion end to end | Coder `alpha` fails with `quota`, then `beta` codes `ok`. Reviewer → `gamma`, because both former coders are excluded through `facts.coders` | With every roster member in `facts.coders` → `Hold(routing.Wait(no_eligible_provider))`, never a self-review |
| C3 holds pass through | Each policy `Wait`, `Blocked`, `Done` and `Rejected` from 009b returns as `Hold` of that exact value, and routing isn't consulted: a `routing_history` that would be rejected is ignored | A routing rejection (for example, an invalid `routing_history` entry) under a policy `Launch` → `Hold(routing.Rejected(...))` with the exact reason and index |
| C4 role conversion | A policy `Launch(reviewer, n)` routes as `routing.Role.reviewer`, and the proposal carries `"reviewer"` | The source contains exactly one role conversion; an AST check finds no other `Role(` call |
| C5 boundary types | Exact tuples and configs are accepted | A list or generator `log` → `TypeError` (from the ledger). A `PolicyConfig` or `RoutingConfig` subclass → `TypeError`. An integrity-broken log → `IntegrityError`, never a decision |
| C6 cooldown | `alpha` cooling at `T` → coder `beta` at `T` and `alpha` at `T + cooldown` | Quarantined `alpha` → `beta` at any instant |
| C7 imports | An AST probe over the non-empty `drafts/assurance/application/*.py` finds only allowlisted imports | It flags `from theseus import coordinator`, `import subprocess`, `import os`, an SDK import, and any `from drafts.assurance.<x> import _private` |
| C8 determinism | The same inputs give the same literal result twice, and the inputs equal independently built snapshots afterwards | Changing one outcome (`ok` → `timeout`) changes the literal result to the retry proposal |

## Out of scope

- Ports, adapters, persistence, provider execution, the entry point and dispatch.
- Appending the event.
- `config_digest` binding.
- Mapping ledger `Outcome` instants into routing `CooldownStarted`. That belongs to ingestion in a later increment.
- Any change to the ledger, policy or routing.
- Open obligations CO-3, RT-1 and RT-2 stay with their components.

## Review and Done when

**Review:**
- Fresh read-only Goldfish sessions from the provider that didn't code it: correctness, craftsmanship, and security if Z0 keeps it.
- Craftsmanship is a required acceptance dimension.
- At most two rounds, with one repair. A second CHANGES escalates to Z0.

**`done` means statically accepted only.** All of these must hold:
1. D1 was approved and recorded, and the base contains the remediated ledger.
2. The tests were committed before the code.
3. The implementation interval touches only `drafts/assurance/application/`.
4. Every required review returned GO, recorded verbatim.
5. The standing rules held throughout.
6. Executable verification and assurance admission are recorded as pending. No component in this chain receives trusted admission before it has been executably verified.
