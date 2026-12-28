# Minimal craftsmanship baseline for the Theseus core

**Authority:** Z0's decision of 2026-12-28, approved with refinements the same day.

**Objective:** software that is correct, comprehensible, elegant, extensible, and maintainable by experienced human engineers, not simply working code.

**Craftsmanship is a continuous engineering discipline, not a project within the project.** Every increment should:
- move Theseus closer to working software;
- strengthen the architectural foundation.

**Scope.** This baseline applies to every new implementation in the Theseus core, which means the 009 line and its successors.
- It introduces no framework.
- It requires no rewrite.
- The legacy coordinator is out of scope except as a negative example (see `legacy-bootstrap-inventory.md`).

## 1. Hexagonal boundaries

The core is arranged in four rings. Dependencies point **inward only**. There are **zero unauthorised layer dependencies**.

| Ring | Contains | May import | Must not contain |
|---|---|---|---|
| **Domain** | Pure state, rules and decisions: the ledger (009a), execution policy (009b), routing eligibility (009c) | The standard library's pure modules only (each brief's allowlist), and inner domain modules a brief names | I/O, `subprocess`, network, filesystem, environment, wall clock, randomness, logging side effects, provider names in logic |
| **Ports** | `typing.Protocol` interfaces that the application actually needs | Domain types | Implementations |
| **Application** | Use cases that sequence domain decisions and port calls | Domain and ports | Concrete adapters, provider-specific branches, policy rules |
| **Adapters** | Concrete port implementations: git, storage, provider CLIs, gates, notification | Ports, domain types and third-party libraries | Domain policy |

**The entry point** is a thin composition root (§7). It is the only place that knows every concrete adapter.

## 2. Explicit dependencies

- Collaborators are passed in as parameters, typed by their port. Nothing is found through module globals, singletons or environment lookups.
- Time, identity and randomness are inputs.
- There is no mutable module-level state.
- Configuration is a typed, frozen value object, validated once at the edge.

## 3. Typed domain state

- **Strict typing in the domain and application layers.** Every public function, method and field is fully annotated. There is no `Any`, and no untyped `dict` record, crossing a module boundary.
- **State representation:**
  - records are frozen dataclasses;
  - closed vocabularies are enums;
  - collections are tuples.
- Illegal states are unrepresentable where that is cheap. Otherwise one named validation function rejects them, with a typed result.
- Expected outcomes are typed return values. Exceptions are reserved for broken invariants and programming errors. There is no broad `except` outside an adapter boundary.

## 4. Balance: SOLID, DRY, KISS and YAGNI together

These principles are applied **together**. None of them is maximised at another's expense.

- **Don't fragment artificially.** Don't split cohesive logic to satisfy a metric. When a metric and cohesion disagree, cohesion wins, and the reviewer records the exception (§5).
- **No unnecessary interfaces.** A port exists only where a real boundary exists, which means I/O or a second implementation the brief needs. There are no interfaces with a single trivial implementation inside the domain.
- **No excessive indirection.** Don't add layers, factories, registries or wrappers that carry no decision.
- **No speculative abstractions.** Build only what the current brief needs. Generalise when the second real case arrives.
- **Remove repetition** that encodes the same rule twice. Repetition that is incidental, especially in test fixtures where literal clarity matters, can stay.
- **Name things after the domain, and keep each unit to one reason to change.** Comments explain *why*. Public APIs document contracts and limits.

## 5. Complexity limits

| Measure | Target | Maximum |
|---|---|---|
| Function body, in logical lines | 15–25 | 40 |
| Cyclomatic complexity | 5 | 8 |
| Cognitive complexity | 7 | 10 |
| Nesting depth | 2 | 3 |
| Function parameters | 3–4 | 5 |
| Module length (production) | 300 lines | 400 lines **triggers a cohesion assessment**. It is not automatic rejection |

**Metric definitions.** They apply to production code in the domain and application layers. Tests are assessed for readability, not against these limits.

- **Logical lines:** the non-blank, non-comment lines of a function body, excluding its docstring. A statement that is wrapped over several physical lines counts once.
- **Cyclomatic complexity** (McCabe): 1 for the function, plus 1 for each of these:
  - `if`, `elif`, `for`, `while`;
  - each `except` clause;
  - each `case` of a `match`;
  - each boolean operator `and` or `or`;
  - each comprehension's `for` and `if`;
  - each conditional expression.
- **Cognitive complexity** (Campbell's definition): +1 for each break in linear flow, plus a nesting increment, counted as follows:
  - each `if`, `elif`, `else`, `for`, `while`, `except`, `match`, conditional expression or recursion call adds +1;
  - each of those nested inside another adds a further +1 for each enclosing level;
  - each run of the same boolean operator adds +1, and each change of operator adds +1;
  - `try` and `finally` add nothing.
- **Nesting depth:** the deepest level of `if`, `for`, `while`, `with`, `try` or `match` blocks inside a function body. The function body itself is level 0.
- **Function parameters:** declared parameters, excluding `self` and `cls`. Keyword-only parameters count. `*args` and `**kwargs` count as one each and need justification.
- **Module length:** physical lines of the file.

**Measurement.**
- Until agent execution is authorised (0A.R), reviewers measure **by reading** and cite `file:line` for every value at or above its target.
- After 0A.R, the limits may be automated with the existing `ruff` (C901, PLR0913, PLR0915, PLR1702). There is no cognitive-complexity rule in ruff today. Automating it would need a separately approved change, and nothing is changed now.

**Exceptions.** A unit may exceed a maximum only under a named exception. The exception states the unit, the metric, its value and the reason. It is **approved independently**: by Z0, or by a reviewer from a provider other than the author, recorded in the review. An exception is never self-approved by the author.

## 6. Risk-proportional review

Reviews are proportionate to risk, but these always hold:
- **Cross-provider independence:** no provider reviews its own work.
- **Fresh contexts:** each review session is stateless and read-only, given only the brief, the approval record, the diff and this baseline.
- **Bounded budgets:** rounds and repairs only within what Z0 approved.
- **Deterministic admission requirements:** a static GO is never admission. Admission still needs the approved assurance path.

| Risk class | Typical changes | Required reviews |
|---|---|---|
| **Standard** | Pure domain or application logic with no I/O, no parsing of untrusted input and no authority over execution or publication (for example 009b and 009c) | **Correctness** (one fresh session, which also covers readiness against "Done when") and **craftsmanship** (one fresh session) |
| **Elevated** | Parses or canonicalises untrusted bytes, holds integrity or hash logic, or defines an import or dependency boundary (for example the 009a ledger) | Standard, plus **security** |
| **High** | Adapters that execute processes, touch the filesystem, network, credentials, git publication, or containment and sandbox boundaries | Elevated, plus a **second antagonistic correctness** session, preferably from another provider |

- The brief states its risk class and the reason. The brief reviewer may raise the class, but not lower it.
- Comprehension checks are optional and used when a brief is new or unusual.

**Craftsmanship is a required acceptance dimension (Z0, 2026-12-28).** For every implementation increment, craftsmanship compliance against §§1–5 is part of acceptance, reviewed in its own fresh session, and not an optional assessment after acceptance. Each review is instructed against this baseline explicitly. Evidence: in 009a-successor, four general Goldfish reviews passed code that a later targeted craftsmanship review found above the complexity maxima (`docs/experiments/egm-001-009a-successor.md`).

**Combination rule:**
- GO needs every required review to return GO with no blocking finding.
- The operator session records reports verbatim. It drops, downgrades or overrides nothing.

**Acceptance is not verification.** Every record states static review acceptance and executable verification separately. A static GO is never reported as a test pass, an assurance credit, containment clearance or the closing of a V obligation.

## 7. The eventual entry point

The production entry point is a **thin composition and delegation layer**. It replaces legacy E1 only through a separately approved increment.

```
main(argv) -> exit_code:
    config   = parse_and_validate(argv, environment)     # edge validation only
    adapters = build_adapters(config)                    # the only place naming concrete adapters
    use_case = AdvanceIncrement(...ports from adapters...)
    outcome  = use_case.run(config.request)              # all policy lives behind this call
    return exit_code_for(outcome)                        # total mapping, no decisions
```

- It contains no domain policy and no provider-specific logic.
- Providers are chosen by the 009c routing, over a roster held as configuration data.
- Provider adapters are registered by name in the composition root.

## 8. How the 009 line fits

| Increment | Ring | Depends on | Risk class |
|---|---|---|---|
| 009a-successor: ledger | Domain | Standard library only | Elevated (it parses untrusted bytes and holds the hash chain) |
| 009b: execution policy | Domain | 009a's public types, read-only | Standard |
| 009c: provider routing | Domain | Its own types, plus at most 009a's `coders` facts | Standard |
| Later: application use case | Application | 009a–c, plus ports | Standard |
| Later: adapters and entry point | Adapters and composition | Ports, plus libraries | High |

009b and 009c never import each other.
