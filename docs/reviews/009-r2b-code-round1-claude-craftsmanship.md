# 009-R2 R2-B (CO-3 ledger strict typing) — code review round 1 — Craftsmanship (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, obligation source, component contract, FP-001, baseline, candidate diff and log, the accepted revision and the candidate files. Coder: Codex. Started 2026-12-28T23:47:51Z; duration 161911 ms; cost USD 0.805; output tokens 15916. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2b-code-r1/`. Recorded verbatim; the operator did not filter it.

---

# R2-B (CO-3) craftsmanship review, round 1

**Scope checked.** The diff touches only `drafts/assurance/ledger/ledger.py` and the new `tests/test_ledger_typing.py`. `test_ledger.py` and `test_ledger_remediation.py` don't appear in the diff. All of the CO-3 constraints hold:
- Every `type(x) is C` check is kept.
- No `isinstance` was added on caller input. The only `isinstance` calls are on the module's own return values, at `:294`, `:594`, `:611`, `:619` and `:642`, and none of them is new.
- There is no `cast`, no `Any` and no `# type: ignore`.
- The only new import is `typing.NoReturn` (`files/ledger.py:12`), and `typing` is on the ledger brief's allowlist (`component-brief.md:269`).

## §5 metrics for every function the diff adds or changes (measured by reading)

| Function | Logical lines | Cyclomatic | Cognitive | Nesting | Params | Note |
|---|---|---|---|---|---|---|
| `_is_event` `:212` (new) | 1 | 2 | 0 | 0 | 1 | |
| `_valid` `:216` | 9 | **6** (target 5) | 5 | 1 | 1 | Was 5; it gains the explicit `Outcome` branch |
| `apply` `:230` | 8 | **6** (target 5) | 6 | 1 | 2 | Was 8, at the maximum |
| `_transition` `:250` (new) | 7 | 4 | 3 | 1 | 2 | |
| `_parse_at` `:354` | 14 | **8** (= max) | 6 | 1 | 1 | Unchanged by the diff: the unpacking adds no decision |
| `encode` `:380` | 6 | 3 | 1 | 1 | 1 | |
| `_unique_object` `:399` | 6 | 3 | 3 | 2 | 1 | Annotation only |
| `_reject_number` `:408` | 1 | 1 | 0 | 0 | 1 | Annotation only |
| `_wire_string` `:423`, `_wire_integer` `:429` (new) | 3 each | 2 | 1 | 1 | 1 | |
| `_wire_event` `:435` (new) | 8 | **5** (= target) | 5 | 1 | 3 | |
| `_event_from_object` `:458` | 7 | **7** (target 5) | 3 | 1 | 1 | Was 8: one fewer `or` |
| `decode` `:471` | Annotation only | | | | | The E1 status is unchanged |

Nothing exceeds a maximum, so no exception is needed. `_parse_at` sits at the cyclomatic maximum, as it did before.

## Was the decomposition necessary?

**`_transition` is justified.** In the accepted revision, `apply` was already at CC 8 (`before/ledger.py:224-244`). Without `typing.final`, a strict checker doesn't narrow after `type(e) is C`, so the fail-closed dispatch needs a third explicit branch. Added inside `apply`, that branch would make it CC 9, above the maximum.

Moving the dispatch out names a ledger concept: the per-event transition that R3 anticipated. It is not fragmentation to satisfy a metric. Choosing positive branches over `@final` is also sound, because the test suites subclass the events.

**`_wire_*` are justified.** `cls(**obj)` over `dict[str, object]` can't type-check without `cast`, which the brief forbids. Per-field exact checks ending in `raise MalformedEvent()` (`:455`) are the brief's permitted means.

The other changes are the minimum needed or cheap and accurate:
- `_EVENTS` now uses a typed literal (`:58`).
- The `_parse_at` unpacking (`:369-375`).
- `obj: object` in `decode` (`:482`) stops `Any` spreading from `json.loads`.

`NoReturn` (`:408`) and the `dict[str, object]` annotations (`:389`, `:400`) aren't strictly required, but they're more truthful and cost nothing.

## Module length and cohesion

The module grows from 589 to 648 lines (+59, about 10%). It was already past the 400-line trigger and the brief's ~300-line guidance, so a **cohesion assessment is triggered**.

It has three cohesive parts:
- the event model, validation and transitions (`:25-344`);
- the canonical codec (`:347-492`);
- the hash chain (`:495-647`).

Each has one reason to change, and the coupling between them goes through `encode`, `decode` and `apply` only. All the growth traces to CO-3; the `_wire_*` codec construction accounts for about 34 lines of it. I judge the growth **proportionate** and the module **acceptable as one cohesive unit for this item**. Splitting it is outside R2-B's scope. The operator should record this assessment with the review.

## Findings

**BLOCKING:** none.

**SHOULD-FIX**

- **S1. `_wire_event` builds each event positionally (`files/ledger.py:440-454`).** This restates each dataclass's field order a second time, against §4 and R6 (one definition per rule). Before the change, `cls(**obj)` bound fields by name.
  - **Failure scenario:** a later edit reorders `Outcome.provider` and `Outcome.exit_class` (`:52-53`), or `Assigned.assignment` and `step`. Both pairs have the same type, so a strict checker stays silent and decoding quietly swaps the values. The canonical re-encode check (`:490`) then rejects every stored record, so `fold` raises `LedgerRejection` on every valid log. That fails closed, but it locks you out of the whole ledger and reports the wrong reason.
  - **Fix:** pass keyword arguments (`Started(at=at, increment=…, config_digest=…)`, and the same for the others). This changes the same lines, keeps behaviour and typing the same, and leaves the dataclass as the only definition of field order.

**NIT**

- **N1. The new helpers `_is_event` (`:212`), `_wire_string` (`:423`) and `_wire_integer` (`:429`) have no docstrings.** That matches the module's existing private one-line predicates, but the `_wire_*` helpers raise `MalformedEvent`. A one-line docstring would state that contract.
- **N2. Three near-identical names in two lines (`:462-466`).** The local `fields` sits next to the imported `_fields` and the comprehension variable `field`. A name like `wire` or `members` would read more clearly.
- **N3. No comment explains why `_parse_at` now unpacks into seven names (`:369-375`).** The reason is presumably the strict-checker rule against `*args` of unknown length next to the keyword `tzinfo`. §4 says comments explain *why*; without one, a future reader may "simplify" it back.
- **N4 (observation, no action).** `_EventValue` and `_EVENTS` (`:57-58`) now list the three classes twice. The brief sanctions this. If they diverge, it fails closed: `_is_event` rejects a class missing from the tuple.

**Outside my dimension, for the operator.** `candidate-log.txt` doesn't say which direction it is listed in. If it's newest-first, the tests (`3f59419`) came before the code (`959c8b8`), and readiness should confirm that. The new test file is small and readable. It has a positive control and a denial for each event kind, with the expected `Facts` given as literals. It covers subclass rejection through `apply` and `encode`, which are the places where narrowing changed.

VERDICT: GO
