# 009-R2 R2-C (RT-1/RT-2 routing tests and docstrings) — code review round 1 — Craftsmanship (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, obligation source, component contract, FP-001, baseline, candidate diff and log, the accepted revision and the candidate files. Coder: Codex. Started 2026-12-28T23:47:51Z; duration 63076 ms; cost USD 0.371; output tokens 6343. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2c-code-r1/`. Recorded verbatim; the operator did not filter it.

Note: the candidate log given to the reviewer included the commit subject recording the operator's failed scope gate, so this review was not blind to that finding.

---

# 009-R2 R2-C code review, round 1: craftsmanship (Claude, fresh read-only Goldfish session)

**What I read:** brief.md (R2-C), the 009c craftsmanship review (S1), component-brief.md, addendum.md, craftsmanship-baseline.md, candidate.diff, candidate-log.txt, and both the before and candidate copies of `routing.py` and `test_routing.py`. This was a static review and I executed nothing.

**Commit order:** b9f8d78 (RT-1 tests) comes before b61749e (RT-2). The log line for b61749e already admits that the operator's scope gate failed on a non-docstring change in `_apply`.

## BLOCKING

**B1: RT-2 contains a code change that is out of scope and breaks behaviour.**
- **Where:**
  - The diff hunk at `candidate.diff:94-99` removes the `cooldown: timedelta` parameter from `_apply` (`files/routing.py:211-215`).
  - The body still reads `cooldown` at `files/routing.py:221`. That name is no longer bound locally, and the module doesn't define it.
  - The only caller still passes four arguments: `_apply(entry, starts, quarantined, config.cooldown)` at `files/routing.py:244`.
- **Scope breach:** the brief limits `routing.py` to "docstrings only" and says "There is no behaviour change" (`brief.md:60-66`). That makes "Done when" item 2 (`brief.md:76`) fail.
- **Failure scenario:** any `choose` call whose history contains a control that passes `_control_error` now raises `TypeError` ("takes 3 positional arguments but 4 were given") at `:244`. For example, `route(history=(CooldownStarted("codex", T),))` should give `Chosen("gemini")` but raises instead.
  - That breaks the positive controls in both new RT-1 tests (`files/test_routing.py:483-485`, `:492-495`).
  - It also breaks most existing tests from R1 to R10, such as `test_r1_first_eligible_provider_in_roster_order` at `:76-79`.
  - `choose` stops being total, against `component-brief.md:78`.
  - If the call site were "fixed" to three arguments, a `ProviderReturned` entry would then raise `NameError` at `:221`.
- **Fix:** restore `_apply`'s signature exactly as it is in `before/routing.py:186-191`, so that the only change to `routing.py` is docstrings.

## SHOULD-FIX

None.

## NIT

**N1: The precedence test's positive control doesn't isolate the instant fault** (`files/test_routing.py:482-488`).
- The control shows that a fully valid entry is accepted. It doesn't show that the naive instant on its own gives `invalid_time,0`.
- **Scenario:** if `_valid_instant` were later loosened so that it accepted naive datetimes, the test would still pass. But it would no longer be testing precedence, because only one of the two faults would be live.
- **Fix:** add an assertion that `CooldownStarted("codex", datetime(2026, 12, 28, 12))` gives `Rejected(invalid_time, 0)`. This is optional hardening within RT-1.

**N2: The `RoutingConfig` docstring repeats the identifier regex** (`files/routing.py:76`), which `_valid_id` at `:65` also defines.
- This is acceptable as contract documentation, and it matches `component-brief.md:42` exactly. The risk is that the two copies drift if the pattern ever changes.
- I'm not asking for a change.

## RT-2 coverage against 009c craftsmanship S1

| S1 item | Candidate | Accurate? |
|---|---|---|
| `Role` docstring, including the `Role(value)` conversion | `:35` | Yes |
| `WaitReason` | `:42` | Yes |
| `RejectReason`: member order is the check order | `:48`, "in check order within each input" | Yes. It matches `component-brief.md:88` exactly, and "within each input" is the right qualifier, because precedence across inputs follows input position. |
| `Chosen` | `:129` | Yes. It matches `_select` at `:265-269`. |
| `Wait` | `:136` | Yes |
| `RoutingConfig` raises `ValueError`, and the identifier rule | `:71-77` | Yes. It covers the non-empty exact tuple, distinct entries, exact positive `timedelta`, exact `str`, full ASCII match and no normalisation, and it matches `__post_init__` at `:83-90`. |
| The three events: construction doesn't validate, `choose` rejects | `:95-98`, `:106-109`, `:117-120` | Yes. It matches `component-brief.md:78`. |

- Every S1 item is covered, and each docstring is concise and states a contract or limit, as baseline §4 asks.
- The existing docstrings were extended, not rewritten in a way that changes their meaning.

## RT-1 tests

- **Names:** `test_r10_invalid_provider_precedes_invalid_time` and `test_r10_second_instant_is_validated_before_regression_check` are descriptive. They sit in the R10 section next to the related precedence test.
- **Literal style:** both tests use the file's literal `route(...)` style, with exact `Rejected(reason, index)` oracles.
- **Coverage of the brief:**
  - The naive second instant covers "not `TypeError`", because a naive-versus-aware `<` comparison would raise.
  - The second instant in 1999 UTC covers "not `time_regression`".
- **Scope:** both tests are additions only, and no existing test changed.
- **Limits:** baseline §5 assesses tests for readability only, and they are readable.
- **Against the accepted revision:** both tests pass statically with `before/routing.py`, which is expected for check-order regression tests.

## Complexity (baseline §5)

The docstrings don't change any logical-line or complexity figure. The module grows from 276 to 301 physical lines, just over the 300 target and well below the 400-line cohesion trigger, so no assessment is needed. Once B1 is repaired, the figures in the 009c review stand unchanged.

Static review only. Executable verification and admission remain pending.

VERDICT: CHANGES
