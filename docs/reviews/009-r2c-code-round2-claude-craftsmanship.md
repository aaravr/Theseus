# 009-R2 R2-C (RT-1/RT-2 routing tests and docstrings) — code review round 2 — Craftsmanship (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, sources, contract, FP-001, baseline, the whole-interval diff, the repair diff, the log, round-1 findings, the accepted revision and the candidate files. Coder: Codex (repair 1 at `ad800e1`). Started 2026-12-28T23:53:19Z; duration 42321 ms; cost USD 0.330; output tokens 4405. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2c-code-r2/`. Recorded verbatim; the operator did not filter it.

---

I found no blocking issues in this second-round craftsmanship review of 009-R2 R2-C (RT-1 tests, RT-2 docstrings).

## What I checked
- **Scope.** I compared `files/routing.py` line by line against `before/routing.py`. With the repair applied, the only differences are docstrings and the blank lines that follow them:
  - added: `Role`, `WaitReason`, `RejectReason`, `Chosen`, `Wait`;
  - extended: `RoutingConfig` and the three events.
- **Unchanged code.** The `_apply` signature at `files/routing.py:211-216` now matches `before/routing.py:186-191` exactly. The call at `:245` and the read of `cooldown` at `:222` agree with it again.
- **Tests.** In `test_routing.py` the candidate only adds lines, at `candidate.diff:102-124`, and no existing test changed. Both files are within the brief's scope (`brief.md:66`).
- **Commit order.** The tests commit `b9f8d78` comes before the docstrings commit `b61749e`, which comes before the repair `ad800e1` (`candidate-log.txt`).

## Round-1 findings
| Finding | Status |
|---|---|
| Craftsmanship B1 / Correctness B1: `_apply` lost its `cooldown` parameter | **Resolved.** `repair.diff:9` restores `cooldown: timedelta,` and nothing else. |
| Craftsmanship N1 / Correctness N1: the RT-1 precedence test's positive control doesn't isolate the instant fault | **Not addressed.** It was optional and still is (see N1 below). |
| Craftsmanship N2: the identifier pattern appears in the docstring and in the code | **Unchanged.** It was accepted as contract documentation (see N2 below). |
| Correctness N2: Done-when 4 not recorded | Out of the candidate's scope. It belongs at acceptance. |

**What the repair added:** nothing. It is a one-line restoration and leaves the docstrings and tests untouched.

## RT-2 coverage against 009c craftsmanship S1
| S1 item | Candidate | Accurate and concise? |
|---|---|---|
| `Role`, including conversion with `Role(value)` | `files/routing.py:35` | Yes |
| `WaitReason` | `:42` | Yes |
| `RejectReason`: member order is the check order | `:48` ("in check order within each input") | Yes. The member order at `:50-58` matches `_request_error` at `:170-174`, then `_replay` at `:240`, then `_control_error` at `:192-199`, then `_apply` at `:223,227`. |
| `Chosen` | `:129` | Yes. It matches `_select` at `:266-270`. |
| `Wait` | `:136` | Yes. It matches `:271`. |
| `RoutingConfig`: raises `ValueError`, plus the identifier rule | `:71-77` | Yes. It matches `__post_init__` at `:83-90` and the pattern in `_valid_id` at `:65`. |
| The three events: construction doesn't validate, `choose` rejects | `:95-98`, `:106-109`, `:117-120` | Yes. They are plain frozen dataclasses with no `__post_init__`. |

Each docstring states a contract or a limit, as baseline §4 requires (`craftsmanship-baseline.md:55`).

## RT-1 tests
- **Names.** `test_r10_invalid_provider_precedes_invalid_time` (`files/test_routing.py:482`) and `test_r10_second_instant_is_validated_before_regression_check` (`:491`) describe what they check. They sit next to the related R10 precedence tests.
- **Style.** Both use the file's literal `route(...)` helper (`:65`) and exact `Rejected` results.
- **Positive controls.** Each test has one (`:483-485`, `:492-495`).
- **Brief coverage.**
  - The naive instant covers "not `TypeError`".
  - The 1999 UTC instant covers "not `time_regression`".
- **Baseline §5 limits.** These apply to production code only (`craftsmanship-baseline.md:68`). The tests read clearly.
- **Complexity.** No logical-line or complexity figure changes. The module grows from 276 to 301 physical lines, just over the 300 target and well under the 400-line trigger for a cohesion assessment.

## BLOCKING
None.

## SHOULD-FIX
None.

## NIT
- **N1** (carried over from round 1, optional): the positive control at `files/test_routing.py:483-485` fixes the provider and the instant together.
  - **Scenario:** if `_valid_instant` were later loosened to accept naive datetimes, `:486-488` would still pass but would no longer test precedence.
  - **Mitigation:** R9 (`:386-390`) already pins the naive instant to `invalid_time,0`, so leaving this as it is is acceptable.
- **N2** (carried over from round 1, no change requested): the identifier pattern appears in the docstring (`files/routing.py:76`) and in `_valid_id` (`:65`).
  - **Scenario:** if the pattern changes in one place only, the two copies drift.
  - **Why accept it:** it is contract documentation, and baseline §4 asks for exactly that.

This is a static review only; executable verification and admission are still pending.

VERDICT: GO
