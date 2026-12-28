# 009c code review — Craftsmanship, round 1 (Claude Goldfish)

Fresh headless Claude session (Read/Grep/Glob only, plan mode, no session persistence, JSON output) in a scratch folder holding only the brief, mandatory addendum A1, approval record, FP-001, baseline (d13eabe), candidate diff cb4a595..bf96cab, commit-order log and the candidate files. Three dimensions in parallel, 2026-12-28T23:10:47Z–23:13:20Z. Cost $0.47; duration 103 s; output tokens 10,170. Evidence: `~/theseus-evidence/codex-logs/goldfish-009c-code-r1/`. Recorded verbatim; the operator did not filter it.

---

# 009c code review, round 1: craftsmanship (Claude, fresh read-only Goldfish session)

**Scope read:** brief.md, addendum.md (A1 and R12), approval.md, FP-001.md, craftsmanship-baseline.md, candidate-log.txt, candidate.diff, files/routing.py and files/test_routing.py. This was a static review and I executed nothing. The diff touches only `drafts/assurance/routing/routing.py` and `drafts/assurance/routing/tests/test_routing.py`. The log shows the tests (782b8e8) committed before production (bf96cab).

## §1 Domain purity
- The only imports are `__future__`, `re`, `dataclasses`, `datetime`, `enum` and `typing` (`routing.py:11-17`), all inside the allowlist.
- There is no I/O, clock, randomness or environment access, no import of the policy or the ledger, and no provider name in the logic.
- The only string literal in the logic is the authority `"z0"` (`routing.py:201`), which the brief requires. It is not a provider identity. **Compliant.**

## §2 Explicit dependencies
- Time (`now`), configuration and history all come in as parameters.
- `RoutingConfig` is a frozen value object that validates itself once in `__post_init__`.
- The only module-level values are immutable: `__all__` is a tuple and `_Control` is a type alias. Replay state (`starts`, `quarantined`) is local to each `_replay` call. **Compliant.**

## §3 Typed domain state
- All records are `frozen=True` dataclasses. The vocabularies are enums. Collections are tuples or frozensets on the public surface.
- There is no `Any`. Every function and field is annotated. `TypeGuard` narrows `_Control` correctly.
- A1 and FP-001 hold:
  - `choose` checks `type(role) is Role` and the exact tuple types before reading any element (`routing.py:265-268`).
  - One snapshot is used throughout. The same `coders` object is validated at `:147` and used for exclusion at `:244`, with no copy, `tuple(x)` or `isinstance` widening.
  - `RoutingConfig` checks that the roster is an exact tuple before iterating it (`:71`), and checks identifier validity before `set()` (`:73-75`), so unhashable entries cannot raise a `TypeError` first.
- Expected outcomes are typed results. Exceptions are used only for boundary programming errors and invalid configuration. **Compliant.**

## §4 Balance
- **Cohesion:** the module is cohesive, split into validation, replay and selection, which matches the brief's "keep validation, replay and ordered selection explicit".
- **DRY:**
  - The identity rule is defined once (`_valid_id`, `:55`) and reused by both the roster and `_on_roster`.
  - The active-cooldown rule is defined once (`_active`, `:181`) and reused for the return check (`:197`) and the state at `now` (`:227`).
  - The instant rule is defined once (`_valid_instant`, `:130`).
- **YAGNI:** there are no ports, registries, clock abstractions or event framework.
- **No arbitrary extraction:** each helper makes one named decision. `_on_roster` is small, but it combines two rules the brief always applies together, in three places. **Compliant**, with the minor points in N1 and N2 below.

## §5 Per-function metrics (measured by reading, using the baseline definitions)

| Function (`routing.py`) | Logical lines | Cyclomatic | Cognitive | Nesting | Params | At/above target |
|---|---|---|---|---|---|---|
| `_valid_id` :55 | 1 | 2 | 1 | 0 | 1 | — |
| `RoutingConfig.__post_init__` :70 | 8 | **8** (4 `if`, 2 `or`, 1 genexp `for`) | 6 | 1 | 0 | CC equals the maximum (target 5), cited at :71-77 |
| `_valid_instant` :130 | 1 | 3 | 1 | 0 | 1 | — |
| `_on_roster` :138 | 1 | 2 | 1 | 0 | 2 | — |
| `_request_error` :142 | 6 | 4 | 4 | 2 | 3 | Nesting equals the target, at :147-148 |
| `_is_control` :153 | 1 | 3 | 1 | 0 | 1 | — |
| `_control_error` :161 | 9 | 6 | 5 | 1 | 4 | CC 6 is above the target, at :167-173 |
| `_active` :181 | 1 | 2 | 1 | 0 | 3 | — |
| `_apply` :186 | 12 | 7 | 8 | 2 | 4 | CC 7 and cognitive 8 are above the target, at :194-202. Nesting equals the target, at :197/:201 |
| `_replay` :207 | 15 | 7 | 7 (9 if comprehension clauses are counted) | 2 | 3 | CC 7 is above the target. Cognitive and nesting equal the target, at :214-227 |
| `_select` :235 | 6 | 5 | 6 | 2 | 4 | CC equals the target. Nesting equals the target, at :241-244 |
| `choose` :249 | 11 | 6 | 5 | 1 | **5** | Params equal the maximum, a signature the brief mandates (:249-255). CC 6 is above the target |

- Module length is 276 physical lines, under the 300 target, so no cohesion assessment is needed.
- **No unit exceeds a maximum, so no exception is required.** `__post_init__` has no headroom at CC 8, but splitting it would fragment one cohesive validation, so it should stay as it is.
- My figures match Codex's self-estimates in the bf96cab commit notes.

## Findings

### BLOCKING
None.

### SHOULD-FIX

**S1: Public contracts are partly undocumented** (baseline §4: "Public APIs document contracts and limits").
- **Where:**
  - `Role` (`routing.py:34`), `WaitReason` (`:39`), `RejectReason` (`:43`), `Chosen` (`:107`) and `Wait` (`:112`) have no docstring.
  - `RoutingConfig`'s docstring (`:65`) doesn't say that it raises `ValueError`, or what the identifier rule is.
  - The three event classes (`:82-103`) don't say that construction does no validation, so `choose` rejects bad values instead.
- **Failure scenario:** the later application use case could catch only `TypeError` around `RoutingConfig(...)`, or assume a constructed `CooldownStarted` is already valid and skip handling `Rejected(invalid_provider, …)`. It could also miss that `RejectReason`'s member order is the specified check order, and that the caller must convert the ledger's role string by value with `Role(value)`.
- **Fix:** one-line docstrings on these public names. There is no change to behaviour.

### NIT

**N1: The control vocabulary is enumerated in three places, and `_apply` has a silent fall-through.**
- **Where:** `_Control` (`routing.py:124`), `_is_control` (`:153-158`) and `_apply`'s `if`/`elif`/`elif` (`:194-203`).
- **Failure scenario:** if a fourth control is added to `_Control` and `_is_control` but not to `_apply`, the new control is accepted and silently ignored (`return None` at `:204`).
- **Fix:** make the last branch a plain `else:` for `Quarantined`, so the reachable cases are exhaustive. This is a maintainability point only. It isn't reachable today.

**N2: Helper error shapes and one name are inconsistent.**
- `_request_error` returns `Rejected | None` (`:144`), while `_control_error` and `_apply` return `RejectReason | None`. The split is defensible, because the per-entry helpers have no index.
- "request" is vague for "now and coders". A name like `_input_error` or `_now_or_coder_error` would read closer to the domain. This is optional.

**N3: R11 asserts that every file is non-empty instead of probing only the non-empty ones.**
- **Where:** `test_routing.py:521`, `assert source.strip()`.
- **Failure scenario:** the brief says the probe runs over "non-empty `drafts/assurance/routing/*.py`". If an empty `__init__.py` is added later to make `drafts.assurance.routing` a regular package, R11 fails even though the import boundary is intact.
- **Fix:** skip empty sources and keep `assert sources`.

**N4: The frozen-record oracle covers only `RoutingConfig`** (`test_routing.py:312-315`).
- The event records and result records are also declared frozen (`routing.py:81-121`), but nothing asserts that.
- The brief's R8 only requires the config check, so this is optional hardening.

## Test readability and oracle quality
The tests are good:
- The `route` helper has literal defaults (`test_routing.py:65`), and every assertion compares exact records, including reasons and indices.
- Literal histories make each case self-explanatory, and section banners map the tests to R1–R12.
- The boundary oracles are strong:
  - The microsecond on both sides of expiry (`:131-135`).
  - The `datetime.max` overflow case (`:145-151`).
  - First-rejection precedence within one entry (`:466-479`).
  - FP-001 evidence: the generator and iterator are shown unconsumed by `next(...)` after the `TypeError` (`:586`, `:591`, `:619`, `:624`).
  - The hostile tuple subclasses record that `__iter__` and `__contains__` were not called (`:550-573`, `:603-608`, `:627-632`).
  - Boundary checks are shown to precede element validation (`:641-647`).
- The R10 snapshot assertions are weak by nature, because the inputs are immutable, but they meet the brief as written.

Static review only. Executable verification and assurance admission remain pending.

VERDICT: GO
