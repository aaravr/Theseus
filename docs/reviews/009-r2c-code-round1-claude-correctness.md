# 009-R2 R2-C (RT-1/RT-2 routing tests and docstrings) — code review round 1 — Correctness (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, obligation source, component contract, FP-001, baseline, candidate diff and log, the accepted revision and the candidate files. Coder: Codex. Started 2026-12-28T23:47:51Z; duration 66388 ms; cost USD 0.380; output tokens 6197. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2c-code-r1/`. Recorded verbatim; the operator did not filter it.

Note: the candidate log given to the reviewer included the commit subject recording the operator's failed scope gate, so this review was not blind to that finding.

---

# R2-C round 1: correctness and readiness review

The new tests are good. The docstrings are accurate. But the docstring commit also changed how `_apply` is called, and that change breaks `choose`. That one finding blocks the candidate.

## BLOCKING

**B1: The `_apply` signature changed, so `choose` now crashes on any valid history entry.**
- **Evidence:**
  - `candidate.diff:94-99` deletes the `cooldown: timedelta,` parameter from `_apply` (`files/routing.py:211-215`, compare `before/routing.py:186-191`).
  - The caller was left alone. `files/routing.py:244` still passes four arguments: `_apply(entry, starts, quarantined, config.cooldown)`.
  - The body was left alone too. `files/routing.py:221` still uses the variable `cooldown`, which no longer exists inside the function.
  - The log admits it. `candidate-log.txt:1` says "operator scope gate failed (non-docstring signature change in _apply)".
- **Failure scenario:** `choose(Role.coder, (), (CooldownStarted("codex", T),), CONFIG, T)` used to return `Chosen("gemini")`. Now it raises `TypeError: _apply() takes 3 positional arguments but 4 were given`.
  - Every valid entry that passes `_control_error` reaches line 244, so the crash happens on every one. `choose` is no longer total, which breaks the contract at `component-brief.md:78`.
  - Fixing only the call would not be enough. Any `ProviderReturned` entry would then hit a `NameError` at line 221.
  - Many existing tests would fail, including R1, R3–R7, R9's positive cases and R10's replay test. So would the new RT-1 positive controls (`files/test_routing.py:483-485`, `:492-495`).
  - This breaks the brief's "docstrings only … There is no behaviour change" (`brief.md:60-66`) and Done-when 2 (`brief.md:76`).
- **Fix:** put back `cooldown: timedelta,` exactly as in `before/routing.py:190`.
  - I compared every other hunk against `before/routing.py`. Each one only adds or extends a docstring, plus the blank line after it.
  - With the parameter restored, the `routing.py` change is docstrings only.

## SHOULD-FIX

None.

## NIT

- **N1, `files/test_routing.py:482-488`:** the positive control fixes the provider and the instant at the same time. So this test never shows on its own that `datetime(2026, 12, 28, 12)` triggers `invalid_time`. R9 already covers that: `test_r9_invalid_now_and_event_instants` with a naive instant returns `invalid_time,0`. The test still meets the brief, so no change is needed.
- **N2, Done-when 4:** nothing in the candidate interval records executable verification and admission as pending. That entry belongs at acceptance time, alongside the verbatim verdicts. It is not a defect in this candidate.

## Confirmed correct

**RT-2 docstrings.** I checked each one against the code and against `component-brief.md`:
- **`Role`:** matches "converts by value" (`component-brief.md:40`).
- **`RejectReason`:** "check order within each input" matches `component-brief.md:88`. It also matches the code: `_replay:239` checks for an unknown control, then `_control_error:192-199` checks provider, time, regression and future, then `_apply` checks `unauthorised` or `stale_return`. Those last two can never apply to the same entry.
- **`RoutingConfig`:** it only ever raises `ValueError`, and the type checks run before any comparison (`:83-90`). The identifier pattern and the no-normalisation rule match `component-brief.md:42-46`.
- **The three events:** they are plain frozen dataclasses, so construction really does no validation. `choose` returns `Rejected` for bad values.
- **`Chosen` and `Wait`:** both docstrings match `_select`.

**RT-1 tests.**
- **Existing tests:** unchanged. The test diff only adds lines, at `candidate.diff:110-131`.
- **Expectations:** every expected result is written out literally.
- **Positive controls:** each test has one.
- **Test 1:** a wrong implementation that checks time before provider would return `invalid_time,0`, so this test catches it.
- **Test 2:** a wrong implementation that checks regression before time would raise `TypeError` on the naive instant (comparing naive with aware), or return `time_regression,1` on the 1999 UTC instant. The test checks both cases. This covers exactly the two cases in `source-review-correctness.md:48-49`.

**Commit order and scope.**
- **Tests first:** `b9f8d78` (tests) comes before `b61749e` (code), since the log lists newest first.
- **Files touched:** only the two files the brief allows.

VERDICT: CHANGES
