# 009a-R code review — Craftsmanship, round 1 (Claude Goldfish)

Fresh headless Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence --strict-mcp-config --output-format json`) in a scratch folder holding only the remediation brief, approval record, ledger brief, obligations record, baseline (d13eabe), candidate diff 7779a56..222bb3b, commit-order log and the candidate files; `ledger-before.py` (ae3769b) was added for contract comparison, beyond the brief's materials list (disclosed). Three dimensions ran in parallel, 2026-12-28T22:35:43Z–22:39:32Z. Cost $1.11; duration 224 s; output tokens 22,200; cache read 206,160; cache write 78,012. Evidence: `~/theseus-evidence/codex-logs/goldfish-009ar-code-r1/`. Recorded verbatim; the operator did not filter it.

---

**Craftsmanship review: 009a-R, round 1 (static, read-only; nothing executed)**

**Scope check.** The interval has two commits in order. Tests came first (`83ea73f`, which adds `tests/test_ledger_remediation.py`), then code (`222bb3b`, which modifies `ledger.py`) (`candidate-log.txt:1-18`). `test_ledger.py` is not touched, and nothing outside the brief's locations changes.

## CO-1 / CO-2: resolved by domain responsibility

- **`apply`** (`ledger.py:224-244`) went from 50 LL / CC 34 / cog 42 / nest 3 to 13 / 8 / 8 / 1.
  - It now holds only the common guards: rule 1 (validity), rules 2–3 (started), rule 4 (time order). Then it dispatches to one transition per event kind, exactly as R3 asks: `_start` (`:247`), `_assign` (`:274`, rules 5–9 plus the step and coder effects) and `_close` (`:303`, rules 10–14 plus the outcome, verdict and completion effects).
  - There are two sub-helpers. `_assignment_steps` (`:254`) holds rules 7–9, the ledger brief's "step structure" group (L7). `_verdict_rejection` (`:294`) holds rules 13–14, "verdict requirement". Each names a ledger concept. Both are also needed for the metrics: inlined, `_assign` would reach CC ≈ 9 and `_close` CC ≈ 12. Each takes a concept whole and keeps its rules in brief order, so they read as the domain's own groupings. I accept them as cohesive.
- **`_valid`** (`:212-221`) went from CC 17 / cog 14 to 9 / 6 / 4 / 1. It is now an event-class check, one time check (`_valid_at`, `:180`) and one validator per kind (`:190`, `:194`, `:202`). That is exactly R3's shape.
- Rejection precedence is preserved by reading:
  - Rules 2/3 are merged into `facts.started == starting` (`:235-236`). This is equivalent: not started + non-`Started` gives `not_started`; started + `Started` gives `already_started`.
  - Rules 5→6→7→8→9 and 10→11→12→13→14 keep their order.
  - `_verdict_rejection` matches rule 14. `requires_verdict` is reviewer ∧ ok, so its negation with a non-`None` verdict is coder ∨ ¬ok.

## Per-function metrics (by reading, per baseline §5 definitions)

| Function | `ledger.py` | LL | CC | Cog | Nest | Params | Flag |
|---|---|---|---|---|---|---|---|
| `_Event.type` | 27 | 1 | 1 | 0 | 0 | 0 | |
| `_hex_digest` | 159 | 1 | 4 | 1 | 0 | 1 | |
| `_integer` | 166 | 1 | 2 | 1 | 0 | 1 | |
| `_text` | 170 | 7 | 4 | 3 | 1 | 1 | |
| `_valid_at` | 180 | 1 | 4 | 1 | 0 | 1 | |
| `_valid_started` | 190 | 1 | 2 | 1 | 0 | 1 | |
| `_valid_assigned` | 194 | 1 | 5 | 1 | 0 | 1 | CC at target |
| `_valid_outcome` | 202 | 1 | 7 | 3 | 0 | 1 | CC > target |
| `_valid` | 212 | 9 | 6 | 4 | 1 | 1 | CC > target |
| `apply` | 224 | 13 | **8** | 8 | 1 | 2 | CC **at max**; cog > target |
| `_start` | 247 | 1 | 1 | 0 | 0 | 2 | |
| `_assignment_steps` | 254 | 12 | 5 | 4 | 1 | 2 | CC at target |
| `_assign` | 274 | 12 | 6 | 5 | 1 | 2 | CC > target |
| `_verdict_rejection` | 294 | 6 | 6 | 5 | 1 | 2 | CC > target |
| `_close` | 303 | 18 | **8** | 7 | 1 | 2 | CC **at max**; cog at target |
| `_format_at` | 333 | 1 | 1 | 0 | 0 | 1 | |
| `_parse_at` | 340 | 13 | **8** | 6 | 1 | 1 | CC **at max** (Codex reports 7; the generator's `for` at `:355` counts) |
| `encode` | 360 | 6 | 3 | 1 | 1 | 1 | |
| `_unique_object` | 377 | 6 | 3 | 3 | 2 | 1 | nest at target |
| `_reject_number` | 386 | 1 | 1 | 0 | 0 | 1 | |
| `_parse_integer` | 390 | 4 | 7 | 3 | 1 | 1 | CC > target |
| `_event_from_object` | 401 | 8 | **8** | 4 | 1 | 1 | CC **at max** |
| `decode` | 413 | 11 | 5 | 4 | 1 | 1 | CC at target |
| `_digest` | 474 | 2 | 1 | 0 | 0 | 3 | |
| `_require_log` | 482 | 2 | 2 | 1 | 1 | 1 | |
| `_well_shaped` | 487 | 1 | 5 | 1 | 0 | 1 | CC at target |
| `verify_internal` | 495 | 13 | 6 | 9 | 2 | 1 | CC, cog > target; nest at target |
| `verify_anchored` | 519 | 13 | 7 | 6 | 1 | 3 | CC > target |
| `fold` | 545 | 13 | 5 | 6 | 2 | 1 | nest at target |
| `append` | 567 | 12 | 4 | 3 | 1 | 2 | |

- **Nothing exceeds a maximum.** E1 (`decode`) and E2 (`verify_internal`) lapse, and no new exception is needed.
- Four functions sit exactly at CC 8 and have no headroom: `apply`, `_close`, `_parse_at` and `_event_from_object`.
- Every logical-line count is below the 15–25 target band.

## R6: one definition per rule

All four of R6's rules are met, and `_EVENTS` is now immutable.

- **Integer bound:** defined once as `_MAX_INTEGER` (`:15`). The token form and its width are derived from it (`:16`, `:391`).
- **Event-class set:** one definition. `_EventValue` is the union (`:57`) and `_EVENTS` is taken from it with `get_args` (`:58`), so `_EVENTS` is now an immutable tuple.
- **Vocabularies:** `_ROLES`, `_EXIT_CLASSES` and `_VERDICTS` (`:17-22`) are the only definitions. A grep finds no remaining literal `"coder"`, `"reviewer"`, `"ok"`, `"GO"` or `"CHANGES"` outside them.
- **"Step completes":** a single site, `:325`.
  - It now reads `exit_class == _OK`, which relies on rules 13–14 having already run. The comments at `:318` and `:323-324` say so.
  - This is a correct, documented coupling rather than a duplicated rule.
- **Not duplication:** the field validators `_integer` and `_text` are applied in both `_valid_assigned` and `_valid_outcome`. Each rule is still defined once.
- **Inherent to a codec:** the time format's positions appear in both `_format_at` and `_parse_at`. The re-encode check in `decode` (`:432`) ties the two together.

## Module cohesion (590 physical lines, above the 400 trigger)

**Assessment: cohesive, accepted.**

- The file reads in one dependency order: schema → validity → transitions → time codec → canonical encode/decode → chain records → verification → replay/append.
- Every section serves the single concept "the increment ledger" and shares its types.
- The accepted file was already 427 lines. The growth is mostly docstrings (about 50 lines), the R3 split and the R7 codec.
- The brief limits changes to this one file and requires the public names to stay put, so splitting the module would be outside scope anyway.

## Findings

**BLOCKING:** none.

**SHOULD-FIX**

- **S1. The new type annotations would fail a strict type checker.** This is judged by reading; I couldn't run mypy.
  - **Evidence:** `ledger.py:213-215`. The `any(type(event) is cls for cls in _EVENTS)` check doesn't narrow `object`, so `event.at` at `:215` and `_valid_outcome(event)` at `:221` are ill-typed under `--strict`.
  - `ledger.py:244`: `type(x) is C` doesn't narrow the negative branch for a non-final class, so `_close(facts, event)` receives the full `Started | Assigned | Outcome` union.
  - `_EVENTS = _get_args(...)` (`:58`) is typed `tuple[Any, ...]`, which wipes out the types downstream (`:406`).
  - **Failure scenario:** once 0A.R allows ruff and mypy, these lines fail. The quickest local "fix" is `isinstance` or `cast`. `isinstance` admits subclasses, which brings back exactly the exact-type gap that M1 closed.
  - The candidate introduced `TypeGuard`, so it should type-check honestly. Baseline §3 calls for strict typing in the domain.
  - **Remedy:** make each branch of `_valid` and `apply` an explicit exact-type test that ends in a fail-closed default. This stays within the CC maximum.

**NIT**

- **N1.** `ledger.py:234-237`: rules 2 and 3 are folded into one equality, `facts.started == starting`. It is correct and keeps `apply` at CC 8, but it no longer lines up one-to-one with the numbered rules. A one-line comment ("rules 2–3: a `Started` must come first and only once") would restore traceability.
- **N2.** `ledger.py:290`: `current_step=event.step` replaces the ledger brief's `max(current_step, step)`. Rule 7 makes the two equivalent, but nothing says so here, the way `:264` and `:323` do for their invariants.
- **N3.** `ledger.py:386`: `_reject_number` is annotated `-> None` but never returns. It should be `NoReturn`.
- **N4.** `ledger.py:413`: the public signature of `decode` now shows the private alias `_EventValue` instead of `Started | Assigned | Outcome`. The type is the same, but public readers see a private name.
- **N5.** `ledger.py:401` and `:487`: `_event_from_object` and `_well_shaped` are extracted from `decode` and `verify_internal`. Those functions are outside the two R3 names (obligations §5: "R3 is limited to the two functions named"), and the extractions are what let E1 and E2 lapse.
  - Both name ledger concepts: the event schema/key-set check (which is also where R7's time parse is invoked) and the `shape` integrity kind.
  - Neither is speculative. Undoing them would only bring the exceptions back. As cross-provider reviewer I accept them and record that here.
- **N6.** `ledger.py:12`: a new `typing` import contradicts the brief's statement that the new code needs no new import. `typing` is on the ledger brief's allowlist, so the L10 probe is unaffected.
- **N7.** `ledger.py:254`: the name `_assignment_steps` undersells what the function does, which is to enforce rules 7–9 and return either the new steps or a `Rejection`. The docstring makes up for it.

## Other checks

- **Docstrings (R5):** every public function states its precondition, return values, exceptions and limits.
  - `apply` documents ledger-produced `Facts` and the `IndexError` (`:225-231`).
  - The four log functions document exact-tuple input and `TypeError`. `fold` and `append` get the check through `verify_internal`, which is acceptable and stated in their docstrings.
  - The module docstring no longer claims purity (`:1-5`).
- **Comments** explain why rather than what (`:181`, `:264`, `:318`, `:323`, `:430`).
- **Naming** follows the domain.
- **Speculative work:** none beyond R1–R7 (N5 is recorded above).
- **Tests** (`test_ledger_remediation.py`, assessed for readability):
  - The fixtures are literal byte pieces with a local `rechain`, and the imports stay inside the allowlist.
  - X3's comment explains the bypass it guards against. X2's `HostileTuple.iterated` neatly shows nothing was consumed.
  - The positive controls in X1 and X2 repeat for every parametrised operation. That's harmless redundancy.

VERDICT: GO
