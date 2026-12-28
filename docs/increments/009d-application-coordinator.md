---
status: done
coder: claude
reviewer: codex
round: 1
---
# 009d · Application coordinator: next-step use case (uncredited)

**Authority and roles:**
- **Authority:** Z0, 2026-12-28, item 9: "Once 009c is statically accepted, prepare the smallest possible application coordinator increment that composes the ledger, execution policy and router through their approved contracts."
- **Status:** 009c is statically accepted at `f8d063f`.
- **Brief author:** Claude. Roles follow rotation, since Codex authored 009c.
- **Roles (Z0):** Claude implements. Codex reviews independently, in fresh read-only Goldfish sessions, for **correctness**, **craftsmanship** and **security**.
- **Budget:** at most two rounds, with one repair. A second CHANGES escalates to Z0.
- **Architectural place (Z0):** 009d belongs to the **deterministic governance kernel**. That kernel will eventually serve the persistent Supervisor Agent and the specialised multi-agent architecture. This increment does **not** implement those agents, and it isn't expanded towards them.

**Provenance (the approved contracts):**

| Component | Contract | Accepted at |
|---|---|---|
| Ledger | `drafts/assurance/ledger/ledger.py`, as remediated by 009a-R (`222bb3b`) | `0ee95d3` |
| Policy | `drafts/assurance/policy/policy.py` (009b) | `5188be0`, recorded at `670a044` |
| Routing | `drafts/assurance/routing/routing.py` (009c) | `bf96cab`, recorded at `f8d063f` |
| Baseline | `docs/architecture/craftsmanship-baseline.md` §7 (entry point) | `d13eabe` |

**Base: D1, approved by Z0.** Integration commit `7009d77` merges `feature/009a-ledger-remediation` at `749e07b` into this branch. It is a feature-branch integration only: nothing goes into `develop` or `main`, and no PR is opened. The component revisions in the implementation base are:

| File | Last changed at | sha256 |
|---|---|---|
| `drafts/assurance/ledger/ledger.py` | `222bb3b` (009a-R) | `6ebd9e6d386a3773a63e4265e43e7872e2b6e87778087cca4f1cabf5b15d0ba0` |
| `drafts/assurance/policy/policy.py` | `5188be0` (009b) | `c83c9a9eceead703ff0c29433e75276f35f8f1ee499e974dbb80138e1eb40c86` |
| `drafts/assurance/routing/routing.py` | `bf96cab` (009c) | `9244dbd300806b15c6e5e4333562b0f04f9571f7ab6eacbdc7d9dd409f6c6177` |

009d uses these unchanged and doesn't depend on M1 or L1, which are closed in `222bb3b`.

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

`next_step(log, controls, routing_history, config, now)`:

| Input | Type | Passed to |
|---|---|---|
| `log` | exact `tuple[ledger.Record, ...]` | `ledger.fold`, which raises `TypeError` on anything else (ledger R1) |
| `controls` | `tuple[object, ...]` | `policy.decide` |
| `routing_history` | `tuple[object, ...]` | `routing.choose` |
| `config` | exact `CoordinatorConfig` | `config.policy` to `policy.decide`, and `config.routing` to `routing.choose` |
| `now` | `datetime` | `routing.choose`, and the proposed event's `at` |

That is five parameters, at the §5 maximum. Each is an independent, explicit dependency (§2), so no exception is needed.

**`CoordinatorConfig(policy: PolicyConfig, routing: RoutingConfig)`** is a frozen dataclass approved by Z0. It is a domain concept, not a parameter-count workaround: it is **the governance configuration of one increment**. That is the operating envelope fixed when the increment starts: budgets, roster and cooldown. Both halves always travel together, and a later increment will bind them as a whole through the ledger's `config_digest`. It holds no logic beyond its boundary check and introduces no defaults.

**Routing configuration validation boundary (RT-3):**
- **What is validated, and where:** the roster's identities, distinctness and container type, and the cooldown's type and sign, are validated **once**, by `RoutingConfig.__post_init__` (009c). 009d never revalidates them, which avoids duplicating eligibility or identity rules.
- **What 009d adds:** `CoordinatorConfig.__post_init__` raises `TypeError` unless `type(policy) is PolicyConfig` and `type(routing) is RoutingConfig`. A subclass whose `__post_init__` could skip validation is refused at that point. `next_step` raises `TypeError` unless `type(config) is CoordinatorConfig`.
- **Residual (RT-3 stays open):** a config mutated after construction through `object.__setattr__` defeats any frozen value object. The composition root that builds configs from external data (a later increment) must build them only through the constructors and never mutate them. 009d documents this in `CoordinatorConfig`'s docstring and doesn't claim to close it.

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
| C5 boundary types | Exact tuples and an exact `CoordinatorConfig` are accepted, and the config is frozen (`FrozenInstanceError`) | A list or generator `log` → `TypeError` (from the ledger). `CoordinatorConfig` built with a `PolicyConfig` or `RoutingConfig` subclass → `TypeError`. A `CoordinatorConfig` subclass, or a bare `PolicyConfig`, passed as `config` → `TypeError`. An integrity-broken log → `IntegrityError`, never a decision |
| C6 cooldown | `alpha` cooling at `T` → coder `beta` at `T` and `alpha` at `T + cooldown` | Quarantined `alpha` → `beta` at any instant |
| C7 imports | An AST probe over the non-empty `drafts/assurance/application/*.py` finds only allowlisted imports | It flags `from theseus import coordinator`, `import subprocess`, `import os`, an SDK import, and any `from drafts.assurance.<x> import _private` |
| C8 determinism | The same inputs give the same literal result twice, and the inputs equal independently built snapshots afterwards | Changing one outcome (`ok` → `timeout`) changes the literal result to the retry proposal |

## Out of scope

- Ports, adapters, persistence, provider execution, the entry point and dispatch.
- Appending the event.
- `config_digest` binding.
- Mapping ledger `Outcome` instants into routing `CooldownStarted`. That belongs to ingestion in a later increment.
- Any change to the ledger, policy or routing.
- Supervisor Agent, multi-agent roles and any agent behaviour.

## Preserved obligations (not waived)

| ID | Component | Obligation | 009d's position |
|---|---|---|---|
| CO-3 | Ledger | Strict typing fails in `_valid`, `apply` and `_EVENTS` | Not waived. 009d never weakens exact-type checks. 009d's own code must be strictly typed. |
| RT-1 | Routing | Two check-order pairs have no regression test | Not waived. C3 doesn't stand in for those tests. |
| RT-2 | Routing | Public contract docstrings are missing | Not waived |
| RT-3 | Routing | `RoutingConfig` is trusted as validated | Validation boundary documented above. The residual stays open. |
| PO-1 | Policy | `evaluate`/`decide` don't check `controls` is an exact tuple (FP-001; 009d security round 1, B1) | Guarded at 009d's boundary (`next_step` raises `TypeError`). The component gap stays open until a separately approved policy repair. |

These stay open until a separately approved repair closes each one, with its own regression verification.

## Review and Done when

**Review:**
- Fresh read-only Codex Goldfish sessions, one each for correctness, craftsmanship and security, all required.
- Craftsmanship is a required acceptance dimension.
- At most two rounds, with one repair. A second CHANGES escalates to Z0.

**`done` means statically accepted only.** All of these must hold:
1. D1 is recorded (`7009d77`), and the base contains the component revisions listed above.
2. The tests were committed before the code.
3. The implementation interval touches only `drafts/assurance/application/`.
4. Every required review returned GO, recorded verbatim.
5. The standing rules held throughout.
6. Executable verification and assurance admission are recorded as pending. No component in this chain receives trusted admission before it has been executably verified.
