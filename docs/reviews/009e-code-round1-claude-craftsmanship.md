# 009e code review, round 1: craftsmanship (Claude Goldfish)

**Candidate:**
- tests `18370d7` and production code `b90b049` (both Codex);
- operator gates `06365ac`.

Every reviewed file is byte-identical to the committed revision.

**Session:** a fresh, stateless, read-only session. The command was `claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`, with stdin closed, run in a scratch input folder. The reviewer had no repository access beyond those copies.

**Exposure:** the reviewer received the operator gate report, the accepted brief and the addendum. It did **not** receive any earlier review of this code; this is round 1.

**Run details:** 2026-12-29 09:20:21Z–09:24:42Z. cost USD 1.5711 (as reported by the CLI); output tokens 28722; cache-read 765584; cache-write 105428; duration 292961 ms. Evidence: `~/theseus-evidence/codex-logs/goldfish-009e-code-r1/`, with an input manifest.

Recorded verbatim; the operator did not filter it.

---

# 009e code review, round 1: craftsmanship (Claude, fresh session, static reading only)

**Scope:** the five candidate files, the pinned components (for signatures), the brief at `df40fd1`, A1 (accepted), FP-001 and the baseline. I measured everything below by reading. My numbers agree with the operator's gate report, but I treated that report as an exposure, not as evidence.

---

## Mandatory obligation (A): A1.3 structural requirement in `load_config`

```python
74 def load_config(raw: object) -> ConfigSnapshot | ConfigError:
75     """Accept only the exact external schema and validate its snapshot."""
76     if type(raw) is dict:
77         snapshot = _load_fields(raw)
78     else:
79         return ConfigError("raw")
80     if type(snapshot) is ConfigError:
```

- **The check comes first.** `raw` has no default, and the docstring does nothing. `type(raw)` at `config.py:76` is therefore the first operation involving `raw` after argument binding. `type()` reads the object's type slot directly. It calls no `__class__`, `__getattribute__` or other hook on `raw`.
- **Rejection is immediate and touches nothing.** For any other type, control goes straight to `config.py:78–79`, `return ConfigError("raw")`. That path does not reference `raw` at all. There is no `dict(raw)`, `isinstance`/`Mapping` dispatch, unpacking, `len`, `in`, truthiness, indexing or attribute access.
- **Mapping processing happens only after the check succeeds.**
  - `raw` is processed only in `_load_fields(raw)` (`config.py:77`), which is reachable only in the success branch.
  - That covers the key iteration `any(type(key) is not str for key in raw)` (`:58`), `raw.keys() != _FIELDS` (`:60`) and the field indexing (`:63`, `:67`).

**Satisfied.** NIT N1 below covers the layout.

## Mandatory obligation (B): A1.5 datetime and timedelta inventory

| File:line | Expression | Value | `+`/`-` involved? |
|---|---|---|---|
| `ports.py:8` | `from datetime import datetime` | the type | — |
| `ports.py:91` | `Clock.now() -> datetime` (annotation; body `...`) | datetime (declared) | none |
| `ports.py:85` | `run(event: Assigned)`: the event holds `.at` | contains datetime, never accessed | none |
| `config.py:10` | `from datetime import timedelta` | the type | — |
| `config.py:121` | `timedelta(seconds=seconds)`, passed straight to `RoutingConfig` | **timedelta** | none |
| `config.py:121–122` | `routing`, `CoordinatorConfig(policy, routing)` | contain the timedelta | none |
| `config.py:129` | `duration = config.routing.cooldown` | **timedelta** | none |
| `config.py:131–132` | `duration.days`, `.seconds`, `.microseconds` | int | `+` at `:131` and `:132` are **int + int** |
| `cycle.py:9` | `from datetime import datetime, timezone` | types | — |
| `cycle.py:179–183` | `value` in `_valid_now`; `value.tzinfo` (a tzinfo); `value.year` (an int) | possibly datetime | none (the chained `<=` is an int comparison) |
| `cycle.py:189–194` | `now = clock.now()`; `facts.last_at`; `now < facts.last_at`; `return now` | datetime / datetime \| None | none (comparison only) |
| `cycle.py:213–216` | `now = clock.now()`; `_ledger.Started(now, …)` | datetime | none |
| `cycle.py:244, 252` | `now` parameter; `_ledger.Outcome(now, …)` | datetime | none |
| `cycle.py:264–266` | decoded `event.at`; `CooldownStarted(event.provider, event.at)` | datetime | none |
| `cycle.py:278` | `entry.at` | possibly datetime | none |
| `cycle.py:294` | `derived[index].at <= entry.at` | datetime | none (comparison only) |
| `cycle.py:335–343` | `now = _read_time(…)` → `_recover`, `next_step` | datetime \| Halted | none |
| `cycle.py:346` | `step.event` (an `Assigned` holding `.at`, never accessed) | contains datetime | none |
| `cycle.py:375–379` | `at = _read_time(…)`; `_ledger.Outcome(at, …)` | datetime \| Halted | none |
| `fakes.py:8, 145, 148, 151` | `tuple[datetime, ...]`; `iter(times)`; `next(self._times)` | datetime (scripted, passed through unchanged) | none |
| `fakes.py:127, 135` | recorded `Assigned` events (`.at` never accessed) | contain datetime | none |

These are every `+`/`-` in the four files:
- `config.py:131` and `:132`: int + int.
- `cycle.py:296`: `index += 1`, an int.
- `cycle.py:143`: `updated[-1]`, a unary minus on an int literal.
- `fakes.py:50`: `self._epoch += 1`, an int.
- `fakes.py:66`: `self._records[-1]`, a unary minus on an int literal.

**None of them adds a duration to an instant or subtracts one from an instant.** The only timedelta values are `config.py:121` and `:129`. `cycle.py` contains no timedelta expression. Instants are only validated, compared or stored.

---

## §5 metrics: every value at or above target, measured by reading

| Unit | Logical lines | Cyclomatic | Cognitive | Nesting | Params |
|---|---|---|---|---|---|
| `config.py:41` `_numbers` | 9 | **5** | 4 | 1 | **3** |
| `config.py:56` `_load_fields` | 12 | **6** | 4 | 1 | 1 |
| `config.py:101` `build` | **20** | **8 (= max)** | 6 | 1 | 1 |
| `cycle.py:131` `_persist` | 8 | 3 | 2 | 1 | **5 (= max)** |
| `cycle.py:200` `_start_empty` | **17** | **6** | 6 | **2** | **5 (= max)** |
| `cycle.py:226` `start` | 8 | 2 | 1 | 1 | **4** |
| `cycle.py:243` `_recover` | 9 | 3 | 2 | 1 | **4** |
| `cycle.py:260` `_derived` | 6 | 4 | 4 | **2** | 1 |
| `cycle.py:281` `_history` | 13 | **5** | 6 | **2** | 2 |
| `cycle.py:322` `run_once` | **25** | **7** | 6 | **2** (if inside try) | 0 |
| `cycle.py:350` `_dispatch` | 6 | 2 | 1 | 1 | **4** |
| `cycle.py:365` `_complete` | 9 | 3 | 2 | 1 | **5 (= max)** |
| `fakes.py:63` `_extends` (adapter; §5 doesn't bind it) | 3 | **5** | 2 | 0 | 2 |
| `fakes.py:74` `append` (adapter) | 9 | **5** | 4 | 1 | **3** |

- **Cognitive complexity:** no unit reaches 7.
- **Maxima:** no unit is above a maximum, so no exception is needed. Four units sit exactly on one: `build` (cyclomatic 8), and `_persist`, `_start_empty` and `_complete` (5 parameters).
- **Module lengths:**
  - `cycle.py` has 385 lines, which is at or above the 300 target.
  - `config.py` has 143, `ports.py` 105 and `fakes.py` 165.

**Cohesion assessment of `cycle.py` (385 lines):** cohesive, no action needed. The module has six labelled sections:
1. results, about 60 lines, mostly type declarations;
2. storage (`_read`, `_load`, `_persist`);
3. inputs (`_snapshot_controls`, `_check_binding` and the clock rule);
4. `start`;
5. recovery and history;
6. the cycle.

All of it serves the brief's one "start / advance once" use case. The two public operations share the write procedure, the FP-001 read and the clock rule, so a split would scatter one rule across files. The brief's file inventory also fixes this file. The most separable concern is the history merge (`_derived`, `_timed_control` and `_history`, about 40 lines). It's the natural thing to extract if the module grows past 400. Not a finding.

## Ring discipline

Ring discipline passes. The imports match the brief's allowlist.
- **`ports.py`** contains only frozen value markers and `Protocol`s whose bodies are `...`. It holds no logic and imports only the ledger.
- **The application files** (`config.py`, `cycle.py`) import only components, `ports` and `config`, and no adapter.
- **`fakes.py`** imports only `ports` and the ledger.

One observation, not a finding: `cycle.py:265` (`quota`/`auth` → cooldown) is a routing rule living in the application ring. Step 7 of the brief mandates it.

## Immutability, `Any`, casts and dead code

- **Immutability:** every production record is `@dataclass(frozen=True)`, including `AdvanceIncrement` and `StaticControls`. The only module-level constant, `_FIELDS`, is a `frozenset`.
- **`Any` and casts:** there is no `Any`. The single `cast` (`fakes.py:60`) is justified by its comment.
- **Dead code:** there is no dead code apart from the unreachable `TypeError` arm noted in N2.

---

## Findings

There are no BLOCKING findings.

### SHOULD-FIX

**S1. The exact-type narrowing idiom doesn't type-check the "else" path, so typing precision is weaker than it looks.**
- **Where:** `cycle.py:121`, `142`, `146`, `176`, `223`, `235`, `332`, `335`, `341`, `346` and `config.py:70`, `80–85`, `115`.
- **Problem:** the code narrows unions with `type(x) is C`, then returns early.
  - As I understand mypy and pyright, they narrow the negative branch of `type(x) is C` only when `C` is `@final`.
  - None of these classes is final: `Halted`, `Busy`, `StoreConflict`, `ConfigError`, and the components' `IntegrityError`, `Rejected` and `Hold`.
- **Failure scenario:** a strict checker run at 0A.R would reject these lines, or force `cast`s:
  - `integrity.length` at `:121`, on `IntegrityOk | IntegrityError`;
  - `updated, facts = extended` at `:142`, on `tuple | Rejected`;
  - `_start_empty(store, lease, …)` at `:235`, passing `Lease | Busy` to a `Lease` parameter;
  - `step.event` at `:346`, on `Hold | Proposed`.

  I can't confirm this without execution.
- **Fix:**
  - Mark the application-owned result and marker classes `@typing.final`. `typing` is already allowlisted.
  - For the component result types, use `isinstance` on these trusted typed results, as `coordinator.py:102,117` and `ledger.py:594,611` already do. FP-001's ban on `isinstance` concerns collections, not result types.

**S2. `_State` is an anonymous 3-tuple read by position, which hides the sequence `run_once` is meant to show.**
- **Where:** `cycle.py:96` (the definition); positional reads at `cycle.py:332` and `335` (`state[2]`), `342–343` (`current[0]`) and `223` (`stored[1]`).
- **Problem:** §3 says "records are frozen dataclasses". The brief also requires `run_once` to keep the high-level sequence visible.
- **Failure scenario:** a reader of `run_once:332` has to look up the alias at `:96` to learn that `state[2]` is `Facts`. If a field is ever added, every positional read is a silent re-indexing hazard.
- **Fix:** a frozen `_State(log, anchor, facts)` dataclass, read by name (`state.facts`, `current.log`, `stored.anchor`).

**S3. `StartReason` is a `Literal` of strings while `HaltReason` is an `Enum`, so the two closed vocabularies are inconsistent.**
- **Where:** `cycle.py:42–45` versus `cycle.py:56–64`.
- **Problem:** §3 says "closed vocabularies are enums".
- **Failure scenario:** callers match one result family by enum member and the other by bare string, and a typo is caught only by a type checker.
- **Fix:** `class StartReason(str, Enum)`. Dataclass equality still holds against the tests' `StartHalted("busy")`, because `StartReason.busy == "busy"` is true for a `str` enum, so no test needs to change.

**S4. `_policy_error` depends on a policy rule and no test exercises it.**
- **Where:** `config.py:88–98`, reached from `:119`.
- **Problem:** it works out which bound failed by re-constructing `PolicyConfig(attempt, attempt)`. That relies on a fact about another component, "both bounds share a domain" (`policy.py:63–71`), which the application ring shouldn't encode. No test passes an out-of-range bound. The only bound tests are `bool` and `int` subclasses (`test_cycle.py:1720–1725`), which `_numbers` rejects first.
- **Failure scenario:** suppose policy later narrows `failover_bound` to 1–10. Then `{attempt_bound: 50, failover_bound: 50}` returns `ConfigError("attempt_bound")`, the wrong field, and nothing catches it.
- **Fix:**
  - Add literal tests: `attempt_bound=0` → `ConfigError("attempt_bound")` and `failover_bound=101` → `ConfigError("failover_bound")`.
  - Alternatively, drop the oracle and report a single documented policy field.

### NIT

**N1. `load_config`'s layout** (`config.py:76–79`). An `if`/`else` that binds `snapshot` only in one branch is harder to read than a guard clause.
- `if type(raw) is not dict: return ConfigError("raw")` is equally compliant with A1.3, because `type(raw)` is still the first operation.
- The non-string-key check at `:58` exists because a hostile key whose equality and hash mimic `"roster"` could otherwise pass the `keys()` comparison at `:60`. It deserves a "why" comment.

**N2. `build` sits at the cyclomatic maximum of 8** (`config.py:101`), so any future branch breaches it.
- Extracting the roster checks (`:110–114`) into `_roster(value)` would restore headroom.
- `CoordinatorConfig(...)` sits inside the `try` whose handler reports `"roster"` (`:120–124`). Its `TypeError` is unreachable but would be mislabelled. Move it after the `try`.

**N3. `recovered` is threaded through two methods it doesn't use, and the run step is hidden from `run_once`** (`cycle.py:350–385`).
- `recovered` passes through `_dispatch` and `_complete` only to build `Ran`, which also puts `_complete` at the 5-parameter maximum.
- The run step (10) is one level below `run_once`, inside `_dispatch`.
- One fix: have `_dispatch` return the stored assigned/outcome pair or `Halted`, and build `Ran` in `run_once`.

**N4. Two rules lack a stated reason.**
- `_valid_now` (`cycle.py:179`) has no docstring saying it must stay identical to `routing.py:155–160`. The brief mandates the duplication, so a "why" note is the right remedy.
- The literal `("quota", "auth")` at `cycle.py:265` is a rule and deserves a name.

**N5. `_check_binding` also builds and returns the config** (`cycle.py:168`). Its name understates what it does; `_bound_config` would say it.

**N6. `ports.py` tidiness.**
- `ports.py:30` has a redundant `pass` after the docstring.
- `Busy`, `Released`, `NotHeld` and `Clock` have no contract docstrings, while their siblings do.

**N7. Two non-obvious choices in `fakes.py`.**
- The one-element-tuple sentinel for a scripted read (`fakes.py:36` and `56–58`) exists so that `()` or `None` can be scripted, but nothing says so.
- Leases, which are value objects, are compared by identity (`is`) at `:81`, `:94` and `:101`. Equality would be the natural semantics for frozen values, since epochs are unique.

**N8. Test readability.**
- `test_cycle.py:543–547` asserts `type(...) is ConfigError` rather than the literal `ConfigError("raw")`.
- `:451–473` and `:498–515` each bundle several behaviours: loading, mutation, frozenness, build freshness and digest in the first; `run_once` and `start` in the second.
- `assert_released` (`:189–192`) checks the *last* release result, not the result for `lease`.
- Otherwise the tests are clear:
  - Fixtures are literal events turned into records through `ledger.append`, as the module docstring states.
  - No test touches private fake state; I grepped for `_records`, `_current` and the other private attributes.
  - The instrumented fixtures count their calls externally, as A1 specifies.

---

Both mandatory obligations are satisfied by source reading. No unit exceeds a §5 maximum, `cycle.py`'s cohesion is acceptable, and there are no BLOCKING findings.

VERDICT: GO