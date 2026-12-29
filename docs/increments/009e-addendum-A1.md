---
status: proposed
amends: docs/increments/009e-runtime-cycle.md at df40fd1c3823ccaa9149c02f655c77fe4a9dbb5b (acceptance recorded at 7b7d63f2c9734bfda93634026cb3545d4d779b68)
---
# 009e Addendum A1 · Pre-implementation clarifications (mandatory)

**Authority:** Z0, 2026-12-29: "one narrowly scoped addendum to the accepted brief … Address the following: BN-1 … BN-2 … BN-3 … Confirm that the cooldown upper bound is safe across conversion, timestamp arithmetic and downstream operations. Representability of a duration alone is insufficient. Do not reopen unrelated architectural decisions or expand the increment."

**Precedence:** this addendum is part of the 009e acceptance criteria. Where it differs from the brief, the addendum wins. Everything else in the brief stands unchanged.

## A1.1 · BN-1: production lease expiry versus the fake

The brief's persistence contract, item 2, says: "Every lease expires within a finite, store-defined duration". It is split as follows.

- **Production store (a contract requirement on a future real adapter, not implemented in 009e):**
  - A real `LedgerStore` must expire every lease within a finite duration that the store defines.
  - The store measures that duration on its own clock, independently of the application's `Clock` port.
  - The real-adapter increment must show this before admission.
  - The brief's statements that a failed release "ends by expiry" and that a stranded lease is bounded hold **only** for a conforming production store.
- **Fake store (`InMemoryLedgerStore`):**
  - It has **no time and no automatic expiry**.
  - A lease stays valid until it is released or until a test calls `expire(lease)`. That hook is the fake's only expiry mechanism, and it is used only in tests.
  - The fake therefore does **not** demonstrate the finite-expiry guarantee. No 009e test claims that it does.
  - Every other contract item is honoured by the fake as specified: fresh epochs, the atomic fenced commit, owner-conditional release, and faithful read.
- **Consequence for E9 (g),** where a raising `release` propagates: a test may show that the exception propagates and that the lease is left in whatever state the fake's `release` left it. It may not assert that the lease later expires on its own.

## A1.2 · BN-2: FP-001 rejection coverage (mandatory acceptance criteria)

These tests are added as **E11** and **E12**.

| Test | Boundary | Positive control | Denials (each one mandatory) |
|---|---|---|---|
| **E11 store reads** | The `read` result in `start` **and** in `run_once` | An exact `tuple` of `Record`s proceeds | `read` returns, in turn: (a) a generator, (b) an iterator, (c) a `list` of the same records, (d) an instrumented `tuple` subclass that counts `__iter__`, `__len__`, `__getitem__` and `__bool__`. For each: `TypeError` is raised; the generator and iterator are shown unconsumed; the subclass is shown with zero instrumented calls; nothing is appended; the runner isn't called; the lease release attempt is recorded. Then (e) an exact tuple holding a `Record` subclass instance → `Halted(integrity)` in `run_once` and `StartHalted(...)` is never `StartOk`; nothing is appended. |
| **E12 configuration mapping** | `load_config` | The literal dict gives a `ConfigSnapshot` | (a) `raw` an instrumented `dict` subclass that counts `__getitem__`, `keys`, `__iter__`, `__len__`, `__contains__`, `get` and `items` → `ConfigError`, with zero instrumented calls. (b) `raw` a non-dict `Mapping` → `ConfigError`. (c) `roster` as, in turn: a generator, an iterator, a `tuple`, and an instrumented `list` subclass → `ConfigError("roster")`, with the generator and iterator unconsumed and the subclass unread. (d) a `roster` item that is a `str` subclass → `ConfigError("roster")`. (e) a bound or `cooldown_seconds` that is a `bool` or an `int` subclass → `ConfigError(field)`. (f) the caller's `roster` list mutated after `load_config` → the snapshot is unchanged. |

"Shown unread" means the instrumented counter is zero after the call. "Unconsumed" means a subsequent `next()` returns the first element.

## A1.3 · BN-3: wording and inventory corrections

1. **Idempotency.** The brief's sentence "Any later cycle reads no candidate, so there is exactly one charge" is replaced by:
   - "A committed crash closes **that** assignment. No later cycle can submit another outcome for it, and the ledger would reject one, so it is charged exactly once."
   - "A later cycle may legitimately find a *different*, later assignment as a candidate, for example a retry that was itself interrupted. It treats that one independently."
   - Nothing stronger is claimed.
2. **Release failure.** "The lease then ends by expiry (contract item 2)" is replaced by:
   - "The lease has ended either because the failing `release` already invalidated it before raising, or, for a conforming production store, by expiry at the latest (A1.1)."
3. **File inventory.**
   - `ports.py` also holds `Released` and `NotHeld`.
   - `config.py` also holds `ConfigSnapshot`, `build`, `COOLDOWN_SECONDS_MIN` and `COOLDOWN_SECONDS_MAX`.
4. **Step 6 wording.** "On success, and set `recovered` to it." is replaced by "On success, set `recovered` to the stored crash `Outcome`."

## A1.4 · Cooldown upper bound: safety beyond representability

**The new bound replaces the brief's.** In the brief's numeric domain, `COOLDOWN_SECONDS_MIN` / `COOLDOWN_SECONDS_MAX` are replaced by:

- `COOLDOWN_SECONDS_MAX = 252_455_616_000`
- The supported domain is `1 ≤ cooldown_seconds ≤ 252_455_616_000`.
- A value outside it gives `ConfigError("cooldown_seconds")` **before** conversion. That covers 0 and negatives; the brief's mapping of 0 and -1 from `RoutingConfig` still applies when the value is inside the representable range, and is unchanged in effect.
- `COOLDOWN_SECONDS_MIN` is removed, because the lower bound is now 1. `RoutingConfig` still enforces positivity independently.

**Derivation.**
- Valid instants (`_valid_now`, and the ledger's `_valid_at`) lie in `[2000-01-01T00:00:00Z, 9999-12-31T23:59:59.999999Z]`.
- The largest possible difference between two valid instants is `D = 2_921_939 days 23:59:59.999999`, which is 252_455_615_999.999999 s.
- `MAX` is the smallest whole number of seconds strictly greater than `D`. So a cooldown at the bound never expires within the valid time range, and no larger value can mean anything different.
- The operator computed these values with the standard library, outside the repository. Only executable verification confirms them.

**Each operation, checked:**

| Operation | Where | Why it is safe |
|---|---|---|
| Conversion | `build`: `timedelta(seconds=n)` with `1 ≤ n ≤ MAX` | `MAX` is about 2.92 × 10⁶ days, far below `timedelta`'s 999_999_999-day limit, so it cannot raise. |
| Digest encoding | `C = (days*86400 + seconds) * 10⁶ + µs` ≤ 252_455_616_000_000_000 | This is below 2⁶³ − 1 = 9_223_372_036_854_775_807, so it is exact in Python, in JSON and in any signed 64-bit consumer. The brief's previous bound of 86_399_999_999_999 s would have given 8.64 × 10¹⁹, which **exceeds** int64. That is the defect this addendum closes. |
| Cooldown test | `routing._active`: `at - start < cooldown` (`routing.py:206–208`) | It subtracts two valid instants (at most `D`, which cannot overflow) and compares two `timedelta`s, which cannot overflow. The 009c test R3 already covers `datetime.max` as an instant. |
| Timestamp addition | No 009e code computes `instant + cooldown` | **Requirement:** `cycle.py`, `config.py` and `fakes.py` must not add a cooldown to an instant. E8's gate is extended to flag any `+` whose operand is a name or attribute containing `cooldown`. Any future component that needs an expiry instant must compare by subtraction, as routing does, or must saturate at `datetime.max`. This is recorded as a downstream constraint, not implemented here. |
| Policy, ledger, coordinator | None use the cooldown | Not applicable |

**Tests: E6's boundary cases are replaced by:**
- **Accepted:** `cooldown_seconds` = 1, = 3600, and = `252_455_616_000`. For the last, the built config's digest-encoded `C` = `252455616000000000`.
- **Refused:** `252_455_616_001`, `10**30`, 0 and -1 → `ConfigError("cooldown_seconds")`, with no `OverflowError`.
- **Routing at the bound:** with a cooldown at `MAX`, a `quota` at `2000-01-01T00:00:00Z` keeps that provider in cooldown at `9999-12-31T23:59:59.999999Z`.

## Scope

This addendum changes acceptance criteria and wording only: A1.2, A1.4, E6, E8, E11 and E12, plus the corrections above. It adds no port, file or architectural decision.
