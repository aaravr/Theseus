---
status: todo
coder: codex
reviewer: claude
round: 1
---
# 009c · Deterministic provider routing (uncredited)

**Authority and roles:**
- **Authority:** Z0's decision of 2026-12-28 to continue towards 009c once 009b is statically accepted. That condition is met.
- **Roles:** Codex authors this brief. Claude reviews it for correctness and craftsmanship in separate fresh read-only sessions. Z0 assigns implementation and code-review roles after brief approval.

**Provenance:**
- The blocked original 009 brief, §§1, 2 and 4, supplies the routing rules only.
- `docs/increments/009a-successor-ledger.md` and `drafts/assurance/ledger/ledger.py` at fb781b7 supply the `coders` contract. `docs/reviews/009a-successor-ledger-obligations.md` on `feature/009a-successor-ledger` supplies L5.
- `docs/increments/009b-execution-policy.md` and `docs/reviews/009b-approval-z0.md` establish the division of responsibilities. The statically accepted policy candidate is 5188be0.
- `docs/architecture/craftsmanship-baseline.md` at 151698d applies throughout.

**Standing rules (baseline §6):**
- No agent executes repository code or tests, including `make check`.
- No agent pushes, opens or updates a PR, or publishes anything. Handoff is by git bundle.
- Nothing claims executable verification, assurance admission, containment clearance, Phase 0 credit or V-closure.

## Goal

Given a requested role, the increment's complete coder history, its routing history, a fixed configuration and an explicit instant, choose the first eligible provider or report why none can be chosen.

009b decides whether a step may launch and supplies its role and step. 009c chooses the provider. A later application use case combines the two.

## Boundaries

- **Ring:** domain. No I/O, wall clock, randomness, environment, git, subprocess, network or LLM. **Risk class: standard** (baseline §§6, 8). Routing operates on typed domain values, parses no untrusted bytes and has no authority to execute or publish.
- **Production imports** may come only from `__future__`, `dataclasses`, `datetime`, `enum`, `re`, `typing` and `collections.abc`.
- **Test imports** may additionally come from `pytest`, `ast`, `pathlib` and `drafts.assurance.routing.routing`.
- **Never import** `drafts/assurance/policy/`. 009b and 009c never import each other. Routing takes the ledger's `coders` tuple directly and needs no ledger import.
- **Location:** `drafts/assurance/routing/routing.py` and `drafts/assurance/routing/tests/test_routing.py`.

## Inputs

All records below are frozen dataclasses. `Role` is a routing-local enum with `coder = "coder"` and `reviewer = "reviewer"`. The caller converts the requested role by value.

**Provider identity (L5).** Every provider identifier must be an exact `str` fully matching the ASCII pattern `[a-z][a-z0-9]*(?:-[a-z0-9]+)*`. Compare by exact equality. Never trim, case-fold, normalise or resolve aliases. Apply the same predicate to roster entries, coders and routing events. The caller must bind each real provider to one stable identifier throughout the increment.

**`RoutingConfig(roster: tuple[str, ...], cooldown: timedelta)`** is fixed for the increment. `__post_init__` raises `ValueError` unless:

- `roster` is an exact, non-empty tuple of distinct valid identifiers;
- `cooldown` is an exact `timedelta` strictly greater than zero.

The standing configuration is `("codex", "gemini", "claude", "qwen-local")` and one hour. The caller supplies it. Roster position alone gives `qwen-local` its final-fallback status. Production logic contains no provider names.

**`coders: tuple[str, ...]`** is the complete `Facts.coders` projection for this increment, including every provider ever assigned as coder, once in first-seen order, across all rounds, switches and outcomes, including open and failed assignments. A malformed or off-roster identity fails closed. Routing never reconstructs coder history from successful outcomes.

**`history: tuple[object, ...]`** is the complete ordered sequence of routing inputs for this increment. The only recognised entries are:

| Exact class | Source and meaning |
|---|---|
| `CooldownStarted(provider: str, at: datetime)` | The caller supplies one for each accepted `quota` or `auth` outcome, for either role, using that outcome's provider and original instant. No other outcome produces one |
| `ProviderReturned(provider: str, at: datetime)` | The caller reports an early return |
| `Quarantined(provider: str, at: datetime, by: str)` | Z0 excludes the provider for the remainder of the increment |

`CooldownStarted` is a routing input derived at outcome ingestion. It adds no ledger event type. The later caller owns completeness, ordering, association with the same increment and authentication of controls. Routing cannot establish these from `Facts`. In particular, `OutcomeFact` has no timestamp. Never substitute `Facts.last_at` for an outcome's instant or call ledger functions. Neither M1 nor L1 is a dependency.

**`now: datetime`** is supplied by the caller. All instants, including event `at` values, must have `type(value) is datetime`, `value.tzinfo is timezone.utc` and year 2000–9999. Check these before comparison or subtraction. The caller also ensures `now` is no earlier than the latest ledger event, including events that produce no routing input. Routing checks its own history against `now`.

## Decision

```python
def choose(
    role: Role,
    coders: tuple[str, ...],
    history: tuple[object, ...],
    config: RoutingConfig,
    now: datetime,
) -> Chosen | Wait | Rejected:
    ...
```

`choose` is pure and total for a routing `Role`, a validated `RoutingConfig`, exact tuple containers and the supplied values subject to the checks below. Event constructors perform no validation.

The result types are:

- `Chosen(provider: str)`;
- `Wait(reason: WaitReason)`, with the sole enum member `no_eligible_provider`;
- `Rejected(reason: RejectReason, index: int | None)`.

### Validation and replay

Validate `now` first, then coders in tuple order, then history in tuple order. Return the first rejection. `index` is `None` for `now`, otherwise the zero-based position in the offending tuple. `RejectReason` has the members below, listed in check order within each input.

| Reason | When |
|---|---|
| `invalid_now` | `now` fails the instant rule |
| `invalid_coder` | A coder fails the identity rule or is absent from the roster |
| `unknown_control` | The exact class isn't one of the three history classes, including a subclass |
| `invalid_provider` | The event provider fails the identity rule or is absent from the roster |
| `invalid_time` | `at` fails the instant rule |
| `time_regression` | `at` precedes the previous history entry |
| `future_event` | `at > now` |
| `unauthorised` | A quarantine's `by` isn't an exact `str` equal to `"z0"` |
| `stale_return` | At the return's own instant the provider has no active cooldown |

Start with no cooldowns or quarantines. Apply each valid entry before checking the next. Equal instants retain tuple order.

- `CooldownStarted` replaces that provider's previous start instant.
- `ProviderReturned` clears only that provider's active cooldown.
- `Quarantined` adds the provider to the permanent exclusion set. Repetition is idempotent. A valid return while quarantined clears the cooldown and leaves the quarantine intact.

A cooldown beginning at `s` is active at `t` exactly when `t - s < config.cooldown`. **Expiry is inclusive:** at equality the provider is available again and a return is stale. Use elapsed time throughout to avoid overflowing `datetime` near year 9999.

### Selection

After successful replay, scan the roster in order. A provider is eligible if it isn't quarantined and has no active cooldown at `now`.

- **Coder:** choose the first eligible provider. Previous coding is allowed.
- **Reviewer:** choose the first eligible provider absent from `coders`. No current or former coder may review, even after a cooldown expires or a return is accepted.
- **Neither finds a candidate:** return `Wait(WaitReason.no_eligible_provider)`. Never relax reviewer independence.

This draft follows the original 009 interpretation of INV-25. Lack of an eligible reviewer produces a wait here. `OPERATING.md` and its live blocking rule remain unchanged.

## Craftsmanship (baseline §§1–5)

Keep validation, replay and ordered selection explicit. Define identity validity and active cooldown once each. Use strict annotations, no `Any`, immutable public values and no mutable module state. No port, registry, clock abstraction or general event framework is needed.

Apply §5's production limits of 40 logical lines per function, cyclomatic complexity 8, cognitive complexity 10, nesting depth 3 and five parameters. A production module reaching 400 lines requires a cohesion assessment. Reviewers measure by reading, cite `file:line` at or above each target and record any independently approved exception.

## Acceptance tests R1–R11 (written first, static review only)

Use literal coder tuples, histories and expected results. No ledger or policy calls. Default to the standing configuration, empty coders and history, and fixed UTC instants. `T` is `2026-12-28 12:00:00 UTC`, `h` one hour and `μ` one microsecond. Cases are independent unless a sequence is stated. Assert exact result records, including rejection reasons and indices. Provider names in the table denote `Chosen` results.

| Test | Positive control | Denial |
|---|---|---|
| R1 order | Coder → `codex`. Roster `("bravo", "alpha")` → `bravo`. Quarantine the first three standing providers → `qwen-local` | With only the first two quarantined → `claude`. No absent provider is selected |
| R2 independence | Reviewer with `coders=("codex",)` → `gemini`. With `("codex", "gemini")` → `claude`. The same tuple for coder → `codex` | Include a failed first coder and a later successful coder in that tuple. With `claude` quarantined → `qwen-local`. With both remaining providers quarantined → `Wait(no_eligible_provider)` |
| R3 cooldown | Codex cooldown at `T` → `codex` at `T+h` and `T+h+μ`. With a two-hour cooldown → `codex` at `T+2h` | At `T+h-μ` → `gemini`. With two hours configured, at `T+h` → `gemini`. A start at the maximum UTC datetime with `now` equal to it → `gemini` without overflow |
| R4 replacement | Starts for Codex at `T` and `T+30min` → `codex` at `T+90min` | At `T+h` → `gemini`. A Gemini start at `T+45min` as well → `claude` at `T+h` |
| R5 return | Codex start then return at `T`, in that order → `codex` at `T`. With Codex in `coders`, reviewer → `gemini` | Reverse the two entries → `stale_return,0`. Return at expiry → `stale_return,1`. A second immediate return after a valid one → `stale_return,2` |
| R6 quarantine | Repeated Z0 quarantine of Codex → `gemini` for coder. With Gemini in `coders` → `claude` for reviewer | Codex start, quarantine and valid return at `T` → `gemini` at `T` and after expiry. A quarantine by `"other"` or a `str` subclass holding `"z0"` → `unauthorised,0` |
| R7 waiting | Two-provider roster `("alpha", "beta")`, Alpha coded, Beta cooling from `T` → reviewer `beta` at expiry or after an early return | Before expiry → reviewer `Wait(no_eligible_provider)` despite Alpha being available. Both cooling → coder `Wait(no_eligible_provider)`. Both quarantined → the same wait at any later instant |
| R8 identity and config | Accept `("a", "b2", "c-3-d")` and cooldown `μ`. Field assignment raises `FrozenInstanceError` | `ValueError` for empty, duplicate, list or tuple-subclass roster, zero, negative or subclass duration, and roster entries `""`, `"Codex"`, `" codex"`, `"codex\n"`, `"cоdex"` (Cyrillic U+043E), `"a--b"`, `"a-"`, `"1a"`, a non-string or a `str` subclass. Each bad identifier and valid off-roster `"other"` also gives `invalid_coder,0` and `invalid_provider,0` in the respective inputs |
| R9 instants | Equal history times and `now` are accepted. A start at UTC year 2000 with `now` equal → `gemini` for Codex's cooldown | Naive, non-UTC, custom zero-offset `tzinfo`, `datetime` subclass and year 1999 → `invalid_now,None` or `invalid_time,0` respectively. A descending second timestamp → `time_regression,1`. A first entry after `now` → `future_event,0` |
| R10 validation and replay | Replay the same mixed cooldown, return and quarantine history twice with identical literal choices. Inputs equal independently constructed snapshots afterwards | `object()` and a history-class subclass → `unknown_control,0`. Valid quarantine, stale return for a different provider, then unknown object → `stale_return,1`. Bad coder before that history → `invalid_coder,0`. Invalid `now` before both → `invalid_now,None` |
| R11 imports | An AST probe over non-empty `drafts/assurance/routing/*.py` accepts the production imports and fixture `import datetime` | Flag `import os`, `import subprocess`, `import anthropic`, `from theseus import coordinator`, imports from the policy or ledger, and `__import__("os")` |

## Out of scope

- Ledger schema, codec, integrity checks, remediation and reconstruction of routing history.
- Execution policy, step transitions, counters, pauses, grants and terminal decisions.
- Authentication, provider registration, outcome ingestion, persistence, scheduling, composition, adapters and execution.
- Changes to 009a, 009b, the legacy coordinator, operating rules, contracts or invariants.

## Review and Done when

**Brief approval** requires both correctness and craftsmanship GO before implementation. The operator records the approved revision, both reports verbatim, Z0's role assignments and any authorised exceptions. Review rounds and repairs stay within Z0's approved budget.

**Code review** requires separate fresh read-only sessions for correctness (including readiness against Done when) and craftsmanship against baseline §§1–5. No provider reviews its own work or an increment it coded in any round.

Review materials are this brief, the approval record, the baseline, the candidate diff and its `git log --reverse --name-status`. The candidate interval starts immediately after the commit recording brief approval and ends at the last implementation commit.

**`done` means statically accepted only.** All of these must hold:

1. The log shows R1–R11 committed before production code.
2. The candidate interval touches only `drafts/assurance/routing/` and this brief's front matter.
3. Both required code reviews return GO with no blocking finding. The operator records the reports verbatim in `docs/reviews/`. Every exception has independent approval.
4. The standing rules held throughout.
5. Executable verification and assurance admission are explicitly recorded as pending.
