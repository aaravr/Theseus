# 009-R2 R2-C (RT-1/RT-2 routing tests and docstrings) — code review round 2 — Correctness (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, sources, contract, FP-001, baseline, the whole-interval diff, the repair diff, the log, round-1 findings, the accepted revision and the candidate files. Coder: Codex (repair 1 at `ad800e1`). Started 2026-12-28T23:53:19Z; duration 78799 ms; cost USD 0.532; output tokens 7569. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2c-code-r2/`. Recorded verbatim; the operator did not filter it.

---

I found nothing blocking, so the verdict is GO. The repair fixes the round-1 defect, and the routing contract is unchanged. This was a static review only and I ran nothing.

# 009-R2 R2-C, round 2: correctness and readiness review

## Is `routing.py` docstrings only?

Yes. I compared `files/routing.py` with `before/routing.py` line by line.

- **Unchanged code:** every line of code is identical. Only the line numbers move, because docstrings were added above. This covers:
  - the imports and `__all__` (`:11-31`);
  - every enum member (`:37-58`);
  - `_valid_id` (`:61-66`) and `RoutingConfig.__post_init__` (`:82-90`);
  - all the event, result and `Rejected` fields (`:100-146`);
  - `_valid_instant`, `_on_roster`, `_request_error`, `_is_control` and `_control_error` (`:155-200`);
  - `_active` (`:206-208`), `_replay` (`:232-254`), `_select` (`:260-271`) and `choose` (`:274-301`).
- **`_apply` is back to its accepted form.** It has four parameters again, including `cooldown: timedelta` (`files/routing.py:211-216`, same as `before/routing.py:186-191`). The body uses `cooldown` at `:222`, and the call at `:245` passes four arguments. The repair added exactly that one line (`repair.diff:9`).
- **The changes are exactly 10 docstring additions or extensions.** They add 25 lines (`candidate.diff:9-89`), which takes the file from 277 lines to 302. That is under the 400-line trigger for a cohesion assessment.
- **The repair ends on the same file as the candidate.** Both diffs end on blob `5aa90c7` (`repair.diff:2`, `candidate.diff:2`), so `files/routing.py` is the final state.

## Do the docstrings state the contract truthfully?

They all do. I checked each one against the code and the component brief:

| Docstring | Code it describes | Contract | Accurate? |
|---|---|---|---|
| `Role` `:35`: "convert … with `Role(value)`" | enum values are strings (`:37-38`) | `component-brief.md:40` | Yes |
| `WaitReason` `:42` | its only use is in `_select` `:271`, reached only after full validation | `component-brief.md:83,116` | Yes |
| `RejectReason` `:48`: "in check order within each input" | `now`/coders `:170-174`; class `:240`; provider, time, regression, future `:192-199`; then unauthorised or stale `:223,227`, which are mutually exclusive by class | `component-brief.md:88`, word for word | Yes. The members are also in order across inputs, so the "within" qualifier is safe. |
| `RoutingConfig` `:71-77` | `:83-90`. Each check short-circuits on the exact type before calling `set()` or comparing, so construction can only raise `ValueError` | `component-brief.md:42-47` (the pattern and no normalisation) | Yes |
| The three events `:95-120`: "no validation; `choose` rejects" | plain frozen dataclasses with no `__post_init__`; `choose` returns `Rejected` (`:241-247`) | `component-brief.md:78` | Yes |
| `Chosen` `:129` / `Wait` `:136` | `_select` scans the roster in order and returns a `Wait` only after replay succeeds (`:266-271`) | `component-brief.md:112-116` | Yes |

All seven items in 009c craftsmanship S1 (`source-review-craftsmanship.md:67-73`) are covered.

## RT-1 tests

- **Existing tests are unchanged.** The test hunk is additions only (`candidate.diff:98-124`, `@@ -479,6 +479,30 @@`). The file goes from 40 test functions to 42.
- **Test 1, `files/test_routing.py:482-488`:**
  - The positive control is `CooldownStarted("codex", T)`, which gives `Chosen("gemini")`.
  - The denial is an entry that is invalid in both provider (`"Codex"`) and instant (naive). It gives `Rejected(invalid_provider, 0)`, matching `brief.md:57`.
  - It would catch an implementation that checks time first, because that would return `invalid_time,0`.
- **Test 2, `files/test_routing.py:491-503`:**
  - The positive control is two equal valid instants, which give `Chosen("gemini")`.
  - With a second entry that has a naive instant, an implementation that checks regression first would raise `TypeError` when comparing naive and aware datetimes. The test expects `invalid_time,1`.
  - With a second entry at 1999 UTC, such an implementation would return `time_regression,1` instead of `invalid_time,1`.
  - Together these cover both "not `TypeError`" and "not `time_regression`" (`brief.md:58`). They also cover both cases in `source-review-correctness.md:48-49`.
- **Expectations are literal throughout.** Every expected value is a `Chosen(...)` or `Rejected(RejectReason.X, n)` record.
- **Statically, both tests pass against both versions.** With `before/routing.py` and with the candidate, `_control_error` order gives the expected results. That is expected for regression tests on behaviour that is already correct.

## Done-when, from the log

1. **Tests before code: met.** `b9f8d78` (RT-1 tests) comes before `b61749e` (RT-2) and `ad800e1` (the repair). The log lists newest first.
2. **Scope: met.** Across the interval, only `routing.py` (docstrings) and `test_routing.py` (added tests) change.
3. **Review GOs: pending.** This report is one of the inputs.
4. **Pending status: not yet recorded.** No commit subject in `candidate-log.txt` records executable verification or admission as pending. `approval.md:50-52` lists R2-C as "Pending". See N2.

## Round-1 findings

| Finding | Status |
|---|---|
| Correctness B1 / craftsmanship B1 (`_apply` signature, crash in `choose`) | **Resolved.** The signature is restored exactly (`files/routing.py:215`). The caller (`:245`) and the body (`:222`) are consistent again. |
| Correctness N1 / craftsmanship N1 (positive control doesn't isolate the instant fault) | Still open, but optional. R9 already covers it: `test_routing.py:380,388-390` shows a naive instant alone gives `invalid_time,0`. |
| Correctness N2 (pending status not recorded) | Still open. Carried forward as N2 below. |
| Craftsmanship N2 (regex repeated in the docstring) | Still open. The docstring copy matches `:65` and `component-brief.md:42`. No change was asked for. |

**Did the repair introduce anything new?** No. It changes one line, it has no other effects, and the end state is the same as `5aa90c7`.

## Findings

**BLOCKING:** none.

**SHOULD-FIX:** none.

**NIT**
- **N1: one commit in the history is known to be broken.** `b61749e` stays in the interval with the broken `_apply`, as `candidate-log.txt:4` records. If someone bisects or cherry-picks that commit by itself, `choose` raises `TypeError` on any valid history entry. Only the net interval and HEAD are correct. Nothing needs to change; it is recorded only so integration doesn't single out that commit.
- **N2: Done-when 4 is not yet recorded.** Executable verification and admission aren't marked as pending anywhere in the R2-C interval. The operator should record this at acceptance, alongside the verbatim verdicts, as was done for R2-A (`approval.md:48`). This is not a defect in the candidate.

VERDICT: GO
