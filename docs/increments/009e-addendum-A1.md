---
status: accepted-owner-disposition (reviewer verdict CHANGES, 0 blocking; not a reviewer GO)
amends: docs/increments/009e-runtime-cycle.md at df40fd1c3823ccaa9149c02f655c77fe4a9dbb5b (acceptance recorded at 7b7d63f2c9734bfda93634026cb3545d4d779b68)
supersedes: A1 at 18dcc23 (confirmation CHANGES at 7f30b51, preserved)
---
# 009e Addendum A1 · Pre-implementation clarifications (mandatory) · Repair 1

**Authority:**
- Z0, 2026-12-29: "one narrowly scoped addendum to the accepted brief … Address the following: BN-1 … BN-2 … BN-3 … Confirm that the cooldown upper bound is safe across conversion, timestamp arithmetic and downstream operations. Representability of a duration alone is insufficient. Do not reopen unrelated architectural decisions or expand the increment."
- Z0, 2026-12-29 (repair): "one bounded repair of A1 (18dcc23), followed by one fresh independent Codex confirmation … Address all six outstanding findings … Preserve the confirmed cooldown bound of 252,455,616,000 seconds and all previously accepted architectural decisions." Both are quoted in `docs/reviews/009e-approval-z0.md`. This repair is an explicit owner-authorised budget extension. The counters are not reset, and a CHANGES stops the work.

**Precedence:** this addendum is part of the 009e acceptance criteria. Where it differs from the brief, the addendum wins. Everything else in the brief stands unchanged.

**STATUS: ACCEPTED BY OWNER DISPOSITION at `7c55c8a`** (Z0, 2026-12-29; `docs/reviews/009e-approval-z0.md`, § A1 editorial correction and owner disposition).
- The original reviewer verdict **remains CHANGES, with zero blocking findings** (`docs/reviews/009e-addendum-A1-b1s1-confirmation-codex.md`).
- The two non-blocking findings, the E12 overclaim (SHOULD-FIX) and the duplicate status condition (NIT), were **dispositioned by the owner** through editorial corrections. A bounded diff confirmation verified them as applied, with no substantive requirement changed (`docs/reviews/009e-addendum-A1-editorial-diff-confirmation-codex.md`).
- This is **not** a retrospective reviewer GO, a security waiver or a containment exception.
- With this acceptance, the addendum is part of the 009e acceptance criteria.

Record of the blocking history follows. The fourth confirmation (`docs/reviews/009e-addendum-A1-b1s1-confirmation-codex.md`, reviewed at `aea8413`) returned CHANGES with no blocking findings. It confirmed the B1 structural requirement and the S1 resolution. It raised one SHOULD-FIX: E12's sentence "for the instrumented inputs, a rejection that happens only after consumption fails the test" overstates the evidence, because `list.__iter__(raw)` bypasses subclass hooks. It also raised a NIT for a duplicate status condition. The text below is preserved as reviewed. Prior status: The third confirmation returned CHANGES (`docs/reviews/009e-addendum-A1-experiment-confirmation-codex.md`, reviewed at `80de533`). Z0 then resolved B1 by an assurance-strategy clarification and directed the S1 correction (§ Owner resolution). This addendum is not part of the 009e acceptance criteria unless the fresh confirmation returns GO. Earlier history: Repair 1 (`94aecb5`) received CHANGES (`docs/reviews/009e-addendum-A1-repair1-confirmation-codex.md`): B1, B2, S1, N1. Under Z0's reviewer-proposed remediation experiment, a read-only Codex advisory session proposed exact replacement text for those four findings. The operator evaluated the proposals and applied them mechanically (§ Remediation experiment).

**History:** the first version (`8cefdeb`, with wording fixes at `18dcc23`) received CHANGES (`docs/reviews/009e-addendum-A1-confirmation-codex.md`). § Repair map lists where each of its six findings is addressed.

## A1.1 · BN-1: production lease expiry versus the fake

The brief's persistence contract, item 2, says: "Every lease expires within a finite, store-defined duration … A failed release therefore cannot block the store forever." It is split as follows.

- **Production store (a contract requirement on a future real adapter, not implemented in 009e):**
  - A real `LedgerStore` must expire every lease within a finite duration that the store defines.
  - The store measures that duration on its own clock, independently of the application's `Clock` port.
  - The real-adapter increment must show this before admission.
  - The brief's statements that a failed release cannot block the store forever, and that a stranded lease is bounded, hold **only** for a conforming production store. Even there, the lease may stay valid **until** that deadline.
- **Fake store (`InMemoryLedgerStore`):**
  - It has **no time and no automatic expiry**.
  - A lease stays valid until a `release` invalidates it or until a test calls `expire(lease)`. That hook is the fake's only expiry mechanism, and it is used only in tests.
  - The fake therefore does **not** demonstrate the finite-expiry guarantee. No 009e test claims that it does.
  - Every other contract item is honoured by the fake as specified: fresh epochs, exclusivity, irrevocable invalidation, the atomic fenced commit, owner-conditional release, and faithful read.

## A1.2 · Release failure (replaces A1.3 item 2 of `18dcc23`)

The brief's § Lease lifecycle sentence "The lease then ends by expiry (contract item 2)" is replaced by:

- "A raising `release` establishes **nothing** about the lease. The application does not know whether the lease is still valid, and it neither assumes nor reports that the lease has ended.
  - With the fake, a `release` scripted to raise does so **before** changing any lease state, so the lease stays valid until a test calls `expire(lease)`. Meanwhile every `acquire` returns `Busy`.
  - With a conforming production store, the lease ends no later than the store-defined deadline (A1.1). Until then, `acquire` may return `Busy`.
- The other release-failure rules stand: the exception propagates, chaining keeps an earlier in-flight exception as its context, and nothing is suppressed."

**E9 (g) is replaced by:** "The fake's `release`, scripted to raise, is called on an exit path where an exception is already in flight (from the runner). The test asserts:
1. the release exception propagates, with the runner's exception as `__context__`;
2. a subsequent `acquire()` returns `Busy`, so the lease is still valid;
3. after `expire(lease)`, `acquire()` returns a `Lease` whose epoch is greater.

No test asserts that the lease ends without `expire`."

## A1.3 · BN-2: FP-001 rejection coverage (mandatory acceptance criteria)

**Structural requirement for the outer `raw` boundary (mandatory; Z0 decision, `docs/reviews/009e-approval-z0.md`).**
- The exact-type check `type(raw) is dict` is the first operation involving `raw` in `load_config`, apart from argument binding.
- An unsupported type returns `ConfigError("raw")` immediately.
- No inspection, iteration, conversion, copying or consumption of `raw` occurs before or within that rejection path. That includes `dict(raw)`, `Mapping`/`isinstance` dispatch, unpacking, `len`, `in`, truthiness, indexing, and attribute or method access.
- Mapping processing (the key set and the field values) occurs only after the exact-type check succeeds.

These tests are added as **E11** and **E12**.

| Test | Boundary | Positive control | Denials (each one mandatory) |
|---|---|---|---|
| **E11 store reads** | The `read` result in `start` **and** in `run_once` | An exact `tuple` of `Record`s proceeds | `read` returns, in turn: (a) a generator, (b) an iterator, (c) a `list` of the same records, (d) an instrumented `tuple` subclass that counts `__iter__`, `__len__`, `__getitem__` and `__bool__`. For each: `TypeError` is raised; the generator and iterator are shown unconsumed; the subclass is shown with zero instrumented calls; nothing is appended; the runner isn't called; the lease release attempt is recorded. Then (e) an exact tuple holding a `Record` subclass instance → `Halted(integrity)` in `run_once`, and `StartHalted(not_empty)` in `start` (which refuses any non-empty exact tuple before inspecting records); nothing is appended in either case. |
| **E12 configuration mapping** | `load_config` | The literal dict gives a `ConfigSnapshot` | **Outer `raw`**, each → `ConfigError("raw")` with attempted consumption detected as follows: (a) an instrumented `dict` subclass counting `__getitem__`, `__iter__`, `__len__`, `__contains__`, `__bool__`, `keys`, `items`, `values` and `get` → zero calls. (b) An instrumented non-dict `Mapping` counting the same methods → zero calls. (c) A generator of `(key, value)` pairs, and (d) an iterator over such pairs → each unconsumed. (e) An exact `list`, and (f) an exact `tuple`, whose elements are instrumented pair objects (a `tuple` subclass counting `__iter__`, `__len__` and `__getitem__`) holding the literal config's keys and values → zero calls on every element. Repeat (e) and (f) with an instrumented outer `list` subclass and `tuple` subclass respectively, each holding the same pairs and counting `__iter__`, `__len__`, `__getitem__`, `__contains__`, `__bool__`, `__reversed__` and `__getattribute__` on entry using external counters → zero calls on each outer container and every element during `load_config`. The overrides preserve normal behaviour. Both subclasses are reachable inputs to `load_config(raw: object)` and fail its exact-dict check. Exact built-in lists and tuples cannot directly instrument outer iteration; the element counters and the outer subclass counters observe calls to the instrumented methods only, not every possible traversal. Direct base-class calls, such as `list.__iter__(raw)`, bypass the instrumentation. **Assurance limitation (accepted by Z0; the production requirement is not waived):** these tests cannot observe every possible iteration over exact built-in `list` and `tuple` inputs, for example a loop that does not unpack the elements. Independent source review of the implementation must confirm the structural requirement above, including the absence of any intervening operation on the rejection path. These inputs are chosen so that `dict(raw)` or `Mapping` handling **would** succeed. **`roster`:** (g) a generator, an iterator, a `tuple`, and an instrumented `list` subclass → `ConfigError("roster")`, with the generator and iterator unconsumed and the subclass unread. (h) A `roster` item that is a `str` subclass → `ConfigError("roster")`. **Numbers:** (i) a bound or `cooldown_seconds` that is a `bool` or an `int` subclass → `ConfigError(field)`. **Snapshot:** (j) the caller's `roster` list mutated after `load_config` → the snapshot is unchanged. |

"Shown unread" and "zero calls" mean every instrumented counter is zero after the call. "Unconsumed" means a subsequent `next()` returns the first element.

The brief's repair map recorded this matrix (round-2 security B3) as "not addressed … remains open". **E11 and E12 now close it.**

## A1.4 · BN-3: wording and inventory corrections

1. **Idempotency (closes S1).** The brief's sentence "A committed crash closes the assignment. Any later cycle reads no candidate, so there is exactly one charge" is replaced by:
   - "The guarantee is about **commits**, not submissions. Once a crash for assignment X is committed, the durable log holds exactly one closing outcome for X, so the policy charges X exactly once.
   - Submission is not excluded. A cycle holding a stale read (E9 (a), (c)) may still construct and submit an outcome for X. `ledger.append` against its stale log may even succeed locally. The store's fenced commit rejects it with `StoreConflict`, so it is never recorded.
   - A submission built on a log that already holds X's crash is refused by `ledger.append` itself (`stale_outcome`).
   - A later cycle that reads the committed crash finds no candidate for X. It may legitimately find a *different*, later assignment as a candidate, for example a retry that was itself interrupted. It treats that one independently."

   **Ownership guarantee 3's second bullet** is qualified the same way. The ledger's rejection of a later outcome applies to submissions built on a log that contains the closing outcome. A submission built on an older log is stopped by the fence (contract item 3).
2. **File inventory (closes N1).**
   - `ports.py` also holds `Released` and `NotHeld`.
   - `config.py` also holds `ConfigSnapshot`, `build` and `COOLDOWN_SECONDS_MAX`. There is **no** `COOLDOWN_SECONDS_MIN` (A1.5).
   - `test_cycle.py` holds E1–E12.
3. **Step 6 wording.** "On success, and set `recovered` to it." is replaced by "On success, set `recovered` to the stored crash `Outcome`."

## A1.5 · Cooldown upper bound: safety beyond representability

**The new bound replaces the brief's.** The brief's whole "Numeric domain for `cooldown_seconds`" list is replaced by:

- `COOLDOWN_SECONDS_MAX = 252_455_616_000`
- The supported domain is `1 ≤ cooldown_seconds ≤ 252_455_616_000`.
- A value outside it, including 0 and negatives, gives `ConfigError("cooldown_seconds")` **before** conversion. So `OverflowError` cannot arise, and no value outside the domain reaches `RoutingConfig`. `RoutingConfig` still enforces positivity independently, as defence in depth.
- There is no lower-bound constant.

**Derivation.**
- Valid instants (`_valid_now`, and the ledger's `_valid_at`) lie in `[2000-01-01T00:00:00Z, 9999-12-31T23:59:59.999999Z]`.
- The largest possible difference between two valid instants is `D = 2_921_939 days 23:59:59.999999`, which is 252_455_615_999.999999 s.
- `MAX` is the smallest whole number of seconds strictly greater than `D`. So a cooldown at the bound never expires within the valid time range, and no larger value can mean anything different.
- The operator computed these values with the standard library, outside the repository. Only executable verification confirms them.

**Each operation, checked:**

| Operation | Where | Why it is safe |
|---|---|---|
| Conversion | `build`: `timedelta(seconds=n)` with `1 ≤ n ≤ MAX` | `MAX` is exactly 2_921_940 days, far below `timedelta`'s 999_999_999-day limit, so it cannot raise. |
| Digest encoding (closes N2) | `C = (days*86400 + seconds) * 10⁶ + µs` ≤ 252_455_616_000_000_000 | See **Integer representation versus numeric precision** below. The brief's previous bound of 86_399_999_999_999 s would have given 86_399_999_999_999_000_000, which exceeds int64. That is the defect this addendum closes. |
| Cooldown test | `routing._active`: `at - start < cooldown` (`routing.py:206–208`) | It subtracts two valid instants (at most `D`, which cannot overflow) and compares two `timedelta`s, which cannot overflow. The 009c test R3 already covers `datetime.max` as an instant. |
| Timestamp addition | No 009e code computes `instant + cooldown` | See **Prohibited timestamp arithmetic** below. |
| Policy, ledger, coordinator | None use the cooldown | Not applicable |

**Integer representation versus numeric precision.**
- **Integer representation, which is guaranteed:**
  - `C` is an exact Python `int`, below 2⁶³ − 1 = 9_223_372_036_854_775_807.
  - `json.dumps` writes it as an exact decimal integer literal.
  - The digest is defined over exactly those bytes, as Python's `json.dumps` produces them with the brief's arguments.
  - A consumer that parses JSON integers into exact integers, or into signed 64-bit integers, reads `C` exactly.
- **Cross-language numeric precision, which is not guaranteed:**
  - JSON does not fix numeric precision.
  - IEEE-754 binary64 represents every integer through 2⁵³ exactly, and some larger integers too.
  - Every permitted `C` is exactly representable in binary64: it is a multiple of 1_000_000, hence of 64, and is below 2⁵⁸, where the spacing is at most 32. Exact representation does not guarantee that re-serialising produces identical bytes or the same digest.
- **Rule:** a digest is checked only by recomputing it from a snapshot's integer values with exact integer arithmetic. It is never checked by parsing the JSON and re-serialising it. No 009e code parses the JSON. Cross-language interoperability beyond exact or int64 integer parsing is **not claimed**.

**Prohibited timestamp arithmetic (closes S2).**
- **Requirement:** `ports.py`, `cycle.py`, `config.py` and `fakes.py` must not add a duration to an instant, or subtract one from an instant. Any future component that needs an expiry instant must compare by subtraction of instants, as routing does, or must saturate at `datetime.max`. This is recorded as a downstream constraint, not implemented here.
- **Static gate (E8 extension, deterministic, AST only).** It flags each of the following in the four files:
  1. any read of an attribute named exactly `cooldown` (the `RoutingConfig` duration) outside `config.digest`. Names such as `cooldown_seconds` and `COOLDOWN_SECONDS_MAX` are integers and are not flagged;
  2. any reference to the name `timedelta` outside `config.build`, other than config.py's `from datetime import …` statement;
  3. inside `build`, any `+` or `-` operator (`BinOp` or `AugAssign`);
  4. inside `digest`, any `+` or `-` (`BinOp` or `AugAssign`) with an attribute named exactly `cooldown` as either immediate operand (including the target of `AugAssign`);
  5. any call to `getattr`, `setattr`, `vars`, `eval`, `exec` or `compile`, and any access to `__dict__`;
  6. any import of `operator`. The brief's allowlist already excludes it; it is named here explicitly.
  - `SteppingClock` returns scripted instants only and performs no arithmetic on them.
  - Synthetic sources must be flagged for each rule, including `d = config.routing.cooldown; deadline = now + d` in `cycle.py` (rule 1), `now + timedelta(seconds=1)` (rule 2) and `now + config.routing.cooldown` in `digest` (rule 4). Rule 4 must accept `(days * 86400 + seconds) * 1_000_000 + microseconds`, including when the three duration fields are read directly as attributes.
- **What the gate does and does not establish.** The gate confines the code paths by which a duration can be obtained. It does **not** prove that no prohibited arithmetic exists. Identifier and AST checks cannot see values that arrive through ports, through aliasing they don't model, or through dynamic code that rule 5 misses. The gate is one of three criteria, and none of them is sufficient alone:
  1. **The deterministic gate** above, applied by the operator before review. A flag is a finding.
  2. **Explicit independent review.** Each implementation reviewer must list every expression in the four files whose value can be a `datetime` or a `timedelta`, and every `+` or `-` that involves one, with its location. The reviewer records whether any of them adds or subtracts a duration to or from an instant. A missing list means the review is incomplete.
  3. **Future executable verification** (at 0A.R; not authorised now). It must run E6's boundary cases and **E6 (m)** below, and must observe no `OverflowError` and the literal expected results.

**Tests: E6's boundary cases are replaced by** the following. This supersedes every E6 item about `86_399_999_999_999`, `+1`, `10**30`, 0 and -1 "mapped from `RoutingConfig`", and `COOLDOWN_SECONDS_MIN - 1`.
- **Accepted:** `cooldown_seconds` = 1, = 3600, and = `252_455_616_000`. For the last, the built config's digest-encoded `C` = `252455616000000000`.
- **Refused:** `252_455_616_001`, `10**30`, 0 and -1 → `ConfigError("cooldown_seconds")` from `load_config`'s domain check, with no `OverflowError`.
- **Routing at the bound:** with a cooldown at `MAX`, a `quota` at `2000-01-01T00:00:00Z` keeps that provider in cooldown at `9999-12-31T23:59:59.999999Z`.
- **E6 (m), cycle at the maximum instant:**
  - Every clock reading is `9999-12-31T23:59:59.999999Z`.
  - There are two fixtures, one with `cooldown_seconds = 1` and one with `252_455_616_000`.
  - The runner is scripted to return `quota`, then `ok`.
  - `start`, then two `run_once` calls. The store holds exactly the literal sequence `Started`, `Assigned(coder, alpha)`, `Outcome(quota)`, `Assigned(coder, beta)`, `Outcome(ok)`, all at that instant. The second cycle routes to `beta` because `alpha`'s cooldown (elapsed 0) is active.
  - No `OverflowError` occurs.

## Consistency check performed before review (bounded, static)

The operator checked this repair against the accepted brief, the earlier addendum, the acceptance criteria, the test inventory and the component contracts. The resolutions:

| Possible contradiction | Resolution |
|---|---|
| Brief contract item 2 ("cannot block the store forever") versus the fake | A1.1 limits it to conforming production stores, and only up to their deadline |
| Brief § Lease lifecycle "ends by expiry" and old A1.3 item 2 "has ended" | Both are replaced by A1.2 |
| Old A1.1 "E9 (g) may show … whatever state" versus the new E9 (g) | Replaced by the A1.2 E9 (g) |
| Brief idempotency, and ownership guarantee 3's ledger check, versus E9 (a), (c) stale submissions | A1.4 item 1 |
| Brief numeric domain (MIN/MAX, `RoutingConfig` mapping of n ≤ 0) and E6's boundary items | Replaced as a whole by A1.5 |
| Inventory `COOLDOWN_SECONDS_MIN` versus its removal; `test_cycle.py` "E1–E10" | A1.4 item 2 |
| Brief repair map "security B3 … remains open" | Closed by E11 and E12 (A1.3) |
| Brief E8 allowlist versus the A1.5 gate rule 6 | Consistent. `operator` was never allowed; rule 6 only names it. |
| Brief E9 (g) fake hook "a `release` that raises" | A1.2 fixes the order: raise before any state change |
| `routing.RoutingConfig` (`routing.py:89–90`: exact positive `timedelta`) and `_active` (`:206–208`) | Unchanged and consistent. `build` passes `timedelta(seconds=n)` with n ≥ 1. |
| Ledger `stale_outcome` and `unknown_assignment` (`ledger.py:318–322`) | `_close` returns `unknown_assignment` if `event.assignment >= facts.next_assignment`; otherwise it returns `stale_outcome` if there is no open assignment or its number differs from `event.assignment`. A1.4 item 1's committed crash is a `stale_outcome` case. |

## Scope

This addendum changes acceptance criteria, wording and the static gate only: A1.1–A1.5, E6, E8, E9 (g), E11 and E12, plus the corrections above. It adds no port, production file or architectural decision. The cooldown bound of 252_455_616_000 s is unchanged from `18dcc23`.

## Repair map (A1 confirmation → repair 1)

| Finding | Where addressed |
|---|---|
| B1: outer `raw` rejection before consumption | A1.3 structural requirement (§ Owner resolution); E12 (a)–(f) with consumption detection |
| B2: release failure establishes nothing | A1.1; A1.2 (wording and E9 (g)) |
| S1: committed closure, not submission | A1.4 item 1; ownership guarantee 3 qualification |
| S2: the gate is not proof | A1.5 Prohibited timestamp arithmetic: gate rules 1–6, review list, E6 (m) for 0A.R |
| N1: inventory | A1.4 item 2 |
| N2: JSON precision | A1.5 Integer representation versus numeric precision |

## Remediation experiment (repair-1 confirmation → reviewer-proposed text)

| Finding | Source of the replacement text | Operator evaluation |
|---|---|---|
| B1: outer-container iteration undetected | Codex advisory proposal, applied verbatim: E12 (e)/(f) repeated with instrumented outer `list`/`tuple` subclasses | Accepted. The operator addition is superseded by § Owner resolution. **One operator addition:** the residual-limitation sentence, which moves the advisor's own self-check residual into the criteria, plus a reviewer check of `load_config`'s first operation on `raw` |
| B2: rule 4 rejects the digest formula | Codex, verbatim: rule 4 narrowed to `.cooldown` as an immediate operand of `+`/`-` in `digest`; synthetic cases extended | Accepted unchanged |
| S1: binary64 statement wrong | Codex, verbatim | Accepted unchanged. Checked: C is a multiple of 10⁶ (so of 64), and C ≤ 252_455_616_000_000_000 < 2⁵⁸, where the spacing is at most 32 |
| N1: `unknown_assignment` grouping | Codex, verbatim; matches `ledger.py:318–322` (`_close`) | Accepted unchanged |

**Independence limitations:**
- This is **not** a blind review.
- The advisory session saw the findings and authored the fix text. The confirming reviewer is the same provider (Codex), in a fresh session, and is exposed to the findings and to this process.
- The operator chose to apply the proposals and authored the B1 addition and this section.

## Owner resolution (B1, S1), after the experiment's CHANGES

| Finding | Change | Source |
|---|---|---|
| B1 | A1.3's production rule is replaced by Z0's structural requirement. The operator's residual and reviewer-check sentence is replaced by the accepted assurance limitation and an independent-source-review requirement. Existing tests are retained, with "fails the test" limited to the instrumented inputs. No new test, gate or instrumentation. | Z0's wording, near verbatim |
| S1 | The rounded upper bound in the remediation record's S1 row is replaced by the exact `252_455_616_000_000_000`. The other approximations are made exact: `MAX` is `2_921_940` days, and the old bound's C is `86_399_999_999_999_000_000`. The binary64 reasoning and integer digest rule are unchanged. | Z0 directive; values computed with the standard library outside the repository |

Z0 classifies this as a clarification of the required assurance strategy, **not** a security waiver or a containment exception.
