# Minimal craftsmanship baseline for the Theseus core

**Authority:** Z0's decision of 2026-12-28.
- The objective is software that is correct, comprehensible, elegant, extensible, and maintainable by experienced human engineers, not simply working code.
- This baseline applies to **every new implementation** in the Theseus core: the 009 line (009a-successor, 009b, 009c) and its successors.
- It introduces no framework and requires no rewrite of the repository.
- The numeric limits in §5 are **proposed values for Z0 to confirm**.

The legacy coordinator is out of scope except as a negative example (see `legacy-bootstrap-inventory.md`).

## 1. Hexagonal boundaries

The core is arranged in four rings. Dependencies point **inward only**.

| Ring | Contains | May import | Must not contain |
|---|---|---|---|
| **Domain** | Pure state, rules and decisions: the ledger (009a), retry and pause policy (009b), routing eligibility (009c) | The standard library's pure modules only (each brief's allowlist), and inner domain modules | I/O, `subprocess`, network, filesystem, environment, wall clock, randomness, logging side effects, provider names in logic |
| **Ports** | `typing.Protocol` interfaces the application needs, for example `Clock`, `LedgerStore`, `ProviderRunner`, `GateRunner`, `Notifier` | Domain types | Implementations |
| **Application** | Use cases that sequence domain decisions and port calls (for example "advance one increment by one step") | Domain and ports | Concrete adapters, provider-specific branches, policy rules (these belong to the domain) |
| **Adapters** | Concrete port implementations: git, SQLite or files, provider CLIs, gate execution, notification | Ports, domain types and third-party libraries | Domain policy, or decisions about what happens next |

**The entry point** is a thin composition root (§7). It is the only place that knows every concrete adapter.

## 2. Explicit dependencies

- Every collaborator is passed in as a constructor or function parameter, typed by its port. Nothing is found through module globals, singletons, environment lookups, or imports of concrete adapters from inside the domain or application.
- Time, identity and randomness are inputs. Example: `now` is a parameter, as in the 009a-successor ledger and the 009 briefs.
- There is no mutable module-level state. Constants are immutable.
- Configuration is a typed, frozen value object, validated once at the edge and passed inward.

## 3. Typed domain state

- Domain records are frozen dataclasses. Closed vocabularies are `enum.Enum` members. Collections are tuples, so state is immutable once returned.
- No dict-shaped records, and no stringly-typed status or result codes, cross a module boundary. The legacy front-matter dicts and `"ok"`/`"quota"` strings are the counter-example.
- Every public function, method and dataclass field is fully annotated.
- Illegal states are unrepresentable where that is cheap. Otherwise they are rejected by one named validation function with a typed result.
- Expected outcomes are typed return values, for example `Accepted | Rejected(reason)`. Exceptions are reserved for broken invariants and programming errors. Bare `except:`, and broad `except Exception` outside an adapter boundary, are not allowed.

## 4. Small, cohesive units

- One module has one reason to change. One function does one thing at one level of abstraction.
- Names are domain terms. Nothing is named `util`, `helper`, `manager` or `misc`.
- Public APIs have docstrings that state contracts and limits. Comments explain *why*, not *what*. There is no dead or commented-out code.

## 5. Complexity limits (proposed; Z0 to confirm)

| Measure | Guide | Hard limit, beyond which a reviewer marks it BLOCKING unless the brief grants a named exception |
|---|---|---|
| Function body, in logical lines | ≤ 25 | 40 |
| Cyclomatic complexity per function | ≤ 7 | 10 |
| Nesting depth | ≤ 3 | 4 |
| Parameters per function (excluding `self`) | ≤ 4 | 6 (beyond that, introduce a value object) |
| Module length (production) | ≤ 300 lines | 400 lines (beyond that, split by responsibility) |
| Public names per module | Cohesive set | A reviewer justifies anything above about 25 |

**How the limits are checked:**
- **Until 0A.R permits agent execution,** the limits are checked **statically, by reading**. A reviewer counts and cites `file:line`.
- **Later automation:** once execution is authorised, the same limits can be enforced with checks already available in the existing `ruff` dependency: `C901` max-complexity, `PLR0913` arguments, `PLR0915` statements and `PLR1702` nesting. That would need a separately approved change to `pyproject.toml`. Nothing is changed now.

## 6. Review triad for every new implementation

Each implementation round is assessed by **fresh-context Goldfish** sessions under the Elephant–Goldfish model:
- each Goldfish is stateless and read-only;
- each is given only the approved brief, the approval record, the candidate diff and this baseline;
- each executes nothing.

| Assessment | Goldfish | Question |
|---|---|---|
| Comprehension | 1 | Can a fresh reader explain what the code does, and does it match the brief? |
| **Correctness** | 2 (antagonistic) | Does the code implement every rule? Are the tests non-vacuous? |
| **Security** | 1 | Are input validation, parsing and canonicalisation sound? Is there any path to execution, network, filesystem or secrets? Could the import or dependency boundary be bypassed? Is there any route to a privilege or containment violation? |
| **Craftsmanship** | 1 | Does the code meet this baseline? Specifically: ring placement and dependency direction, explicit dependencies, typed state, cohesion, naming, the §5 limits with `file:line` counts, and readability for an experienced engineer |
| Readiness | 1 | Strict go or no-go on the brief's statically checkable "Done when" items |

**Combination rule:**
- **GO** needs all of these:
  - the comprehension matches;
  - no Goldfish raises a BLOCKING finding;
  - correctness, security and craftsmanship each return GO.
- The Elephant (the operator session) records every report verbatim. It drops, downgrades or overrides nothing.
- Review rounds, and any repair between them, happen only within the limits Z0 has approved for that increment.

**Acceptance is kept separate from verification.** Every review record states two things:
- **static review acceptance**, which is the triad's outcome on reading;
- **executable verification**, which stays "none" until Z0 runs the tests personally, or until 0A.R permits agent execution.

A static GO is never reported as a test pass, an assurance credit, containment clearance or the closing of a V obligation.

## 7. The eventual entry point

The production entry point, which will replace legacy E1 through a separately approved increment, is a **thin composition and delegation layer**:

```
main(argv) -> exit_code:
    config  = parse_and_validate(argv, environment)      # edge validation only
    adapters = build_adapters(config)                    # the only place naming concrete adapters
    use_case = AdvanceIncrement(ledger_store=..., clock=..., runner=..., gates=..., notifier=...)
    outcome  = use_case.run(config.request)              # all policy lives behind this call
    return exit_code_for(outcome)                        # a total mapping, no decisions
```

- It contains **no domain policy** and **no provider-specific logic**.
  - Providers are chosen by the 009c domain routing, over a roster that is configuration data.
  - Provider adapters are registered by name in the composition root and selected through the `ProviderRunner` port.
- It holds no state, retries nothing and catches nothing except at the outermost boundary, where an unexpected failure is mapped to an exit code.

## 8. How the 009 line fits

| Increment | Ring | Depends on | Independently testable by |
|---|---|---|---|
| 009a-successor: ledger | Domain | Standard library only | Value-level tests: no fakes, I/O or clock |
| 009b: retry and pause policy | Domain | 009a's `Facts` and events (read-only types), plus its own frozen config | Value-level tests over literal `Facts` |
| 009c: provider routing | Domain | Its own types (roster, cooldowns, quarantine), plus 009a's `coders` facts at most | Value-level tests, with `now` passed in |
| Later: application use case | Application | 009a–c, plus ports | Fake port implementations |
| Later: adapters and entry point | Adapters and composition | Ports, plus concrete libraries | Adapter contract tests, once execution is authorised |

**Rules for the 009 line:**
- No 009 domain component imports another ring.
- 009b and 009c never import each other.
- 009b and 009c briefs must cite this baseline, include a §5 limits table and require the §6 triad.
- 009a-successor was approved before this baseline existed. It has not yet had the security and craftsmanship assessments. Its 426-line module is above the proposed 400-line hard limit. That assessment is pending Z0's approval of a review cycle, and nothing here reopens or changes 009a-successor.
