# 009c code review — Correctness, round 1 (Claude Goldfish)

Fresh headless Claude session (Read/Grep/Glob only, plan mode, no session persistence, JSON output) in a scratch folder holding only the brief, mandatory addendum A1, approval record, FP-001, baseline (d13eabe), candidate diff cb4a595..bf96cab, commit-order log and the candidate files. Three dimensions in parallel, 2026-12-28T23:10:47Z–23:13:20Z. Cost $0.59; duration 149 s; output tokens 14,039. Evidence: `~/theseus-evidence/codex-logs/goldfish-009c-code-r1/`. Recorded verbatim; the operator did not filter it.

---

## 009c code review, round 1: correctness and readiness (Claude, Goldfish, static only)

I read all nine files in the input directory and ran nothing. The diff is two new files under `drafts/assurance/routing/`, and their hunk lengths and content match `files/`.

### Implementation against the brief and A1

| Requirement | Evidence | Result |
|---|---|---|
| Role and tuples checked with exact types (A1), raising `TypeError` before any element is read | `routing.py:265-268` runs before the first element read at `:270` | ✓ |
| One snapshot: validation and exclusion use the same tuple | `coders` goes to `_request_error` (`:270`) and to `_select` (`:276`) with no copy. Its elements are exact `str` (`:58`), so `in` cannot run caller code | ✓ |
| Identity rule defined once: exact `str`, ASCII `fullmatch`, no normalising | `:55-60`. `fullmatch` rejects `"codex\n"`, and `[a-z]` is a literal ASCII range | ✓ |
| `RoutingConfig`: exact non-empty tuple, valid and distinct entries, exact positive `timedelta` | `:71-78` | ✓ |
| Instant rule: exact `datetime`, `tzinfo is timezone.utc`, year 2000–9999, checked before any compare or subtract | `:130-135`. `now` is checked first (`:145`). Each event's `at` is checked (`:169`) before the comparisons at `:171`/`:173` | ✓ |
| Check order: `now`, then coders, then history; inside an entry: class, provider, time, regression, future, then unauthorised or stale | `:145-149`, `:215-222`, `:167-174`, `:200-202`, `:197-198`. Indexes are zero-based, and `now` gets `None` | ✓ |
| Exact history classes only, subclasses rejected | `:153-158` uses `type(...) is` | ✓ |
| Cooldown: active when `t - s < cooldown`, using elapsed time, inclusive expiry, no overflow | `:181-183`. `at ≥ start` holds because order and future checks come first, so subtraction stays in range at `datetime.max` | ✓ |
| A new start replaces the old one; a return clears only its own provider's cooldown and is stale at its own instant | `:195`, `:197-199` uses `entry.at`, not `now` | ✓ |
| Quarantine is permanent, repeats are harmless, and a return leaves it in place | `:203`. It is added to a set and never removed. Exclusion is cooling ∪ quarantined (`:225-229`) | ✓ |
| Selection follows roster order; a reviewer may not be any coder; otherwise a typed `Wait` | `:241-246` | ✓ |
| Pure and total: all state is local, inputs are not changed, nothing in the valid domain can raise | `_by` is type-checked before `!=` (`:201`), and every attribute comes from an exact frozen class | ✓ |
| Imports stay inside the allowlist; no provider names in the logic | `:11-17`. `"z0"` is a control-authority literal, not a provider | ✓ |

### Tests against R1–R12

Each brief cell has a literal assertion with exact result records: R1 at `test_routing.py:72-101`, R2 at `:107-125`, R3 at `:131-151` (including the `datetime.max` overflow case), R4 at `:157-170`, R5 at `:176-214` (`stale_return` at indexes 0, 1 and 2), R6 at `:220-249`, R7 at `:255-284`, R8 at `:290-362`, R9 at `:368-406`, R10 at `:412-479`, R11 at `:485-544` and R12 at `:550-647`. The R12 hostile subclasses record calls to `__iter__` and `__contains__`, and the tests assert they stayed `False` (`:607-608`, `:631-632`). The generator and iterator cases check that nothing was consumed (`:586`, `:591`, `:619`, `:624`). Each would catch the obvious wrong implementations: `isinstance` checks, `tuple(x)` copies, an early `now`/elapsed overflow, checking a return's staleness at `now`, keeping the earliest cooldown start, and `==` on `tzinfo`.

### Done when (readiness)

1. **Tests before code.** `782b8e8` (tests, 23:09:10) comes before `bf96cab` (production, 23:10:45) in `--reverse` order (`candidate-log.txt:1-18`). ✓
2. **Only permitted locations touched.** The interval adds only `drafts/assurance/routing/routing.py` and `drafts/assurance/routing/tests/test_routing.py`. ✓
3. **Code review GOs.** Still pending; this report is one input.
4. **Standing rules.** Both commits say "not executed", with no push or publication claimed. ✓
5. **Pending status.** Executable verification and assurance admission are recorded as pending in both commit notes and in `approval.md:31-32`. ✓

### Findings

**BLOCKING:** none.

**SHOULD-FIX**

- **S1: Two required check-order pairs have no test.** The brief lists rejection reasons "in check order within each input" (`brief.md:88-100`), and the code follows that order. But no test has an entry that fails both the provider rule and the instant rule, and no test has a *second* entry with a bad `at`.
  - Case 1: an implementation that checks `invalid_time` before `invalid_provider` passes every test. `test_r8…fails_closed` (`:345-356`) always uses valid `T`, and `test_r9_invalid_now_and_event_instants` (`:386-396`) always uses the valid `"codex"`. For `CooldownStarted("Codex", datetime(2026,12,28,12))` it would return `invalid_time,0` where the brief requires `invalid_provider,0`.
  - Case 2: an implementation that checks `time_regression` before `invalid_time` also passes every test, because invalid instants only appear at index 0, where there is no previous entry. With `(CooldownStarted("codex", T), CooldownStarted("codex", datetime(2026,12,28,12)))` it would raise `TypeError` when comparing a naive and an aware datetime. That breaks totality instead of returning `invalid_time,1`.
  - Fix: add both literal cases to `test_r10_first_rejection_within_one_entry` (`:466-479`).

**NIT**

- **N1:** R9 asks for a "custom zero-offset `tzinfo`". The test uses `timezone(timedelta(0), "UTC")` (`test_routing.py:382`). That is a separate instance, not `timezone.utc`, so it does catch `==`/offset-based checks. A user-defined `tzinfo` subclass returning a zero offset would match the brief's wording more literally.
- **N2:** The R11 probe asserts every `routing/*.py` file is non-empty (`test_routing.py:521`). No such file exists now, but adding an empty `__init__.py` later would fail this test. The brief's wording ("over non-empty `drafts/assurance/routing/*.py`") supports either reading, so this is only a note.

VERDICT: GO
