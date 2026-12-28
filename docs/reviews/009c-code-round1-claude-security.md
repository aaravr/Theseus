# 009c code review — Security, round 1 (Claude Goldfish)

Fresh headless Claude session (Read/Grep/Glob only, plan mode, no session persistence, JSON output) in a scratch folder holding only the brief, mandatory addendum A1, approval record, FP-001, baseline (d13eabe), candidate diff cb4a595..bf96cab, commit-order log and the candidate files. Three dimensions in parallel, 2026-12-28T23:10:47Z–23:13:20Z. Cost $0.49; duration 100 s; output tokens 9,383. Evidence: `~/theseus-evidence/codex-logs/goldfish-009c-code-r1/`. Recorded verbatim; the operator did not filter it.

---

# 009c code review, round 1: Security dimension (Claude, fresh read-only Goldfish)

**Scope reviewed:** `brief.md`, `addendum.md` (A1/R12), `approval.md`, `FP-001.md`, `craftsmanship-baseline.md`, `candidate-log.txt`, `candidate.diff`, `files/routing.py`, `files/test_routing.py`. I only read the files and executed nothing. This is a static review result. It is not executable verification or assurance admission, and both remain pending.

**Interval sanity:** the diff touches only `drafts/assurance/routing/routing.py` and `drafts/assurance/routing/tests/test_routing.py`. The log shows tests (`782b8e8`) committed before production code (`bf96cab`).

## Security analysis: fail-open paths checked

**Boundary order and FP-001 / A1**
- `routing.py:265-268` checks `type(role) is not Role`, then `type(coders) is not tuple or type(history) is not tuple`, and raises `TypeError` before any element is read.
- Generators, iterators, lists and tuple subclasses (including hostile `__iter__`/`__contains__`) are refused before iteration. `type()` itself runs no caller code.
- `Role` has members, so it cannot be subclassed. The ledger strings `"reviewer"`/`"coder"` fail the `type` check.
- **Single snapshot:** the same `coders` object is validated (`:147`) and used for exclusion (`:244`). The same `history` object is replayed once (`:214`). Nothing copies them, wraps them, or uses `tuple(x)` or `isinstance` on inputs. The `isinstance` at `:274` applies only to an internally produced value.

**Identity confusion**
- `_valid_id` (`:55-60`) short-circuits on `type(value) is str` before running the regex, so `str` subclasses are rejected and the regex never sees a hostile object.
- With a `str` pattern and no flags, `[a-z]` and `[0-9]` are literal ASCII ranges, so Cyrillic and other non-ASCII letters, uppercase and digit look-alikes are rejected. `fullmatch` closes the trailing-`\n` hole that `$` would leave open.
- The pattern is unambiguous (the `-` separator is mandatory between groups), so it has no catastrophic backtracking.
- `_on_roster` (`:139`) validates the identifier before `in config.roster`. So every `==` reached by tuple membership, at `:139` and `:244`, is `str.__eq__` between exact `str` values. I also checked the reflected-`__eq__` route (a `str` subclass on the right operand of the tuple comparison) and could not reach it from `coders` or `history`.

**Instants**
- `_valid_instant` (`:130-135`) checks `type(value) is datetime` first, then compares `tzinfo` by identity with the `timezone.utc` singleton, then checks the year range. It never calls `utcoffset()`, so a custom `tzinfo` cannot run code.
- Every comparison and subtraction happens after validation, between datetimes that share the same `tzinfo` object. Those are naive field operations, with no tzinfo callbacks and no effect from `fold`.

**Cooldown arithmetic**
- `_active` (`:181-183`) computes elapsed time (`at - start < cooldown`) and never `start + cooldown`, so it cannot overflow at `datetime.max`.
- `start <= at` always holds: `time_regression` keeps history ordered and `future_event` keeps every `at` at or before `now`. Elapsed time is therefore never negative.
- The largest possible difference is about 8,000 years, well within `timedelta`'s range.
- An arbitrarily large exact `timedelta` cooldown is also safe.
- Expiry is inclusive (`<`), as the brief requires.
- Because history is monotonic, a replacement start can only extend a cooldown, never shorten it.

**Return and quarantine**
- A `ProviderReturned` with no active cooldown at its own `at` is rejected as `stale_return` (`:197-198`). A valid one clears only that provider's start (`:199`).
- Nothing removes entries from `quarantined`. The final exclusion is `cooling ∪ quarantined` (`:225-229`).
- An unauthorised or off-roster quarantine rejects the whole decision rather than being silently skipped. That fails closed.
- `by` is checked as an exact `str` before comparison (`:201`).
- The check order is identity → time → regression → future → unauthorised/stale, which matches the brief's table.

**Role confusion in selection**
- `role is Role.coder or provider not in coders` (`:244`) is a two-valued switch on an exact enum. Every reviewer path applies author exclusion.
- An empty candidate set returns `Wait` and never relaxes independence.

**Totality / fail-closed**
- The code has no `except` anywhere, so unexpected errors propagate instead of producing a `Chosen`.
- There is no mutable module state. Replay state is local (`:211-212`).

**Independence**
- Imports are only `__future__`, `re`, `dataclasses`, `datetime`, `enum` and `typing` (`:11-17`). There are no policy or ledger imports and no I/O, clock or environment access.
- No provider names appear in production code. `"z0"` is the control authority, not a provider.
- R11 (`test_routing.py:485-544`) enforces the allowlist over the routing package.

**R12 coverage**
- `test_routing.py:550-647` covers every denial A1/R12 lists, plus the positive control.
- Both hostile subclasses record calls to `__iter__`/`__contains__`, and the tests assert those calls never happened (`:607-608`, `:631-632`).
- Generators and iterators are shown to be unconsumed (`:586`, `:591`, `:619`, `:624`).

## Findings

**BLOCKING:** none.

**SHOULD-FIX:** none.

**NIT**

- **N1. `config` is trusted without a type check.** `routing.py:249-276` never checks `type(config) is RoutingConfig`; it relies on the brief's precondition of "a validated `RoutingConfig`" (`brief.md:78`).
  - **Failure scenario:** a caller passes a `RoutingConfig` subclass whose `__post_init__` does nothing, or rewrites `roster` with `object.__setattr__`. That makes `roster` a hostile tuple subclass or a list of `str` subclasses with `__eq__` overridden. At `:244` the reflected `__eq__` could then make `provider not in coders` true for a former coder, which is self-review.
  - **Why it is only a nit:** this needs caller code that already defeats a frozen, validated value object. That is outside A1's stated scope (role, coders, history) and inside the "validated once at the edge" contract (baseline §2).
  - **Suggestion:** no change is required for this increment. Record it as a residual obligation for the later application use case, which must build its `RoutingConfig` only through the normal constructor. A `type(config) is RoutingConfig` guard would be cheap, but it would not stop `object.__setattr__`, so it is optional.

- **N2. The "custom zero-offset tzinfo" case does not use a hostile `tzinfo`.** `test_routing.py:382` uses `timezone(timedelta(0), "UTC")`, which is a stdlib `timezone` instance and not a user-defined `tzinfo` subclass.
  - The implementation is safe either way, because it compares by identity and never calls `utcoffset()`.
  - A `tzinfo` subclass that records `utcoffset` calls would show directly that no caller code runs during instant validation. This strengthens the test only and is optional.

All of these hold by static reading:
- Author exclusion cannot be bypassed through `coders`, `history` or `role`.
- Identity comparison is exact ASCII `str` equality.
- No caller-supplied method runs before validation on any A1-governed input.
- The cooldown arithmetic cannot overflow or be bypassed.
- Quarantine is permanent.
- Stale returns are rejected.
- The module is independent of policy, infrastructure and provider details.

VERDICT: GO
