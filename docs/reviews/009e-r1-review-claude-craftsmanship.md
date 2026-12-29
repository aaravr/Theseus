# 009e security remediation R1, review: craftsmanship (Claude Goldfish)

**Candidate:** R1 tests `84a766d` and R1 production change `f900338` (both Codex), operator gates `6b2c7bf`. Every reviewed file is byte-identical to its committed revision, and the input manifest was unchanged after the review.

**Session:** fresh, stateless, read-only; `claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`, stdin closed, run in a scratch input folder with no repository access beyond those copies.

**Exposure:** the reviewer received the R1 specification, the round-1 **security** review (source of S1 and S2), the deferred-obligations list, the brief, addendum A1 and the R1 gate report. It did not receive the round-1 correctness or craftsmanship reviews. This is the single bounded R1 review round; no repair round is authorised.

**Run details:** 2026-12-29T10:39:50Z–2026-12-29T10:42:42Z. cost USD 0.7621 (as reported by the CLI); output tokens 15767; cache-read 229041; cache-write 50116; duration 166478 ms. Evidence: `~/theseus-evidence/codex-logs/goldfish-009e-r1/`, with an input manifest.

Recorded verbatim; the operator did not filter it.

---

# Goldfish craftsmanship review: 009e R1 (Codex candidate)

**Verdict: GO.** I found no BLOCKING or SHOULD-FIX issues, only six NITs. No unit is above a §5 maximum, both mandatory obligations hold, and the change is small and fits the module. This was a static review only: I read the files and executed nothing.

**What I reviewed:** `r1-cycle.diff`, `candidate/application/cycle.py`, `candidate/application/tests/test_cycle_hardening.py`, `candidate/adapters/fakes.py` and `candidate/application/ports.py`. I also read `candidate/application/tests/test_cycle.py` (its test doubles and fixtures), the `AnchorOk` definition in `components/ledger.py`, the spec, the baseline, the deferred-obligations list and the gate report.

## Mandatory obligation (A): R1 conformance — confirmed

**(1) Acquisition handling: confirmed for both entry points.**

`start`, `cycle.py:243-248`:
```
243  lease = store.acquire()
244  if type(lease) is Busy:
245      return StartHalted("busy")
246  _require_lease(lease)
247  try:
```

`run_once`, `cycle.py:337-341`: the same order, returning `BusyResult()` at :339 and calling `_require_lease(lease)` at :340 before the `try` at :341.

`_require_lease`, `cycle.py:107-109`:
```
108  if type(lease) is not Lease or type(lease.epoch) is not int:
109      raise TypeError("store acquisition must yield an exact Lease with an int epoch")
```

- Because `or` short-circuits, `.epoch` is read only after the exact `Lease` check has passed.
- `type()` reads the object's type slot directly and never calls `__getattribute__`. A `Lease` subclass, including E13(c)'s counting one, is therefore rejected with no attribute access.
- The `TypeError` is raised before the `try`, so the `finally` that calls `release` (:250 and :362) is never reached. Nothing is read, appended, run, or released with the bad value.
- The snapshot check at :242 comes before `acquire`, as it did before R1.

**(2) `_persist` acknowledgement check: confirmed, in the specified order.** `cycle.py:148-158`:
```
148  committed = store.append(lease, anchor, updated[-1])
149  if type(committed) is StoreConflict:
150      return Halted(HaltReason.store_conflict)
151  if type(committed) is not _ledger.AnchorOk:
152      raise TypeError(...)
153  if type(committed.length) is not int or type(committed.head) is not str:
154      raise TypeError(...)
155  expected_ack = _ledger.AnchorOk(len(updated), updated[-1].digest)
156  if committed != expected_ack:
157      raise ValueError(...)
158  return updated, committed, facts
```

`AnchorOk` is a frozen dataclass (`ledger.py:520`). With both objects of the exact class, `!=` compares field tuples of exact `int`s and `str`s, so a subclass `__eq__` can never run.

**(3) The four commit points: confirmed.** In every case the exception passes through exactly one `finally` with the already validated lease (:250 for `start`, :362 for `run_once`).

| Commit point | Where it fails | What cannot happen |
|---|---|---|
| `Started` | `_start_empty` :230 raises | `StartOk` at :235 is never reached |
| Recovery crash | `_recover` :267 raises | No `_dispatch` (:360), so no `Assigned` append and no runner call |
| `Assigned` | `_dispatch` :373 raises | `runner.run` at :376 never runs; no outcome append |
| `Outcome` | `_complete` :396 raises | `Ran` at :399 is never returned; the runner was called once |

## Mandatory obligation (B): previously accepted behaviour — confirmed

**No `test_cycle.py` double is now rejected.**
- Every store double in `test_cycle.py` (`_ObservedStore` :132, `_ReadRaceStore` :1086, `_RaisingReadStore` :1199) passes `acquire` and `append` straight through to `InMemoryLedgerStore`. The read-side doubles override only `read`.
- The fake returns:
  - an exact `Lease(self._epoch)` with an `int` epoch (`fakes.py:50-52`);
  - an exact `StoreConflict()` (`fakes.py:80, 82, 84`);
  - `AnchorOk(len(self._records), record.digest)` only after `_extends` has checked that the expected length and head match the current tail (`fakes.py:83-86`). After the commit, `self._records` therefore equals `updated`, so the reply equals `expected_ack`.
- The E9 race path still produces a fenced `StoreConflict`. E1–E12 are therefore unaffected.

**A1.5 holds.** The diff (`r1-cycle.diff:9-12, 21-27, 35, 43`) contains no `datetime` or `timedelta` expression and no `+` or `-` at all.

## §5 measurements (by reading)

| Unit | Measure | Value | Target / max | Note |
|---|---|---|---|---|
| `cycle.py:136` `_persist` | logical lines | 15 | 15–25 / 40 | Was 8; now at the target floor |
| `_persist` | cyclomatic | **7** | 5 / 8 | 6 `if` + 1 `or`; above target, one below the maximum |
| `_persist` | cognitive | 6 | 7 / 10 | |
| `_persist` | parameters | **5** | 3–4 / 5 | At the maximum; existed before R1 and unchanged |
| `_persist` | nesting | 1 | 2 / 3 | |
| `cycle.py:335` `run_once` | logical lines | **26** | 15–25 / 40 | Was 25 (+1 line for `_require_lease`) |
| `run_once` | cyclomatic / cognitive / nesting | 7 / 6 / 2 | 5 / 7 / 2 | R1 adds no branch, only a call |
| `cycle.py:107` `_require_lease` | cyclomatic | 3 | 5 | 1 + `if` + `or`; other measures trivial |
| `cycle.py:238` `start` | lines / cyclomatic | 9 / 2 | — | Below target |
| `cycle.py` module | physical lines | **399** | 300 / 400 | Was 385; 14 lines inserted, 0 deleted |

My figures agree with `r1-gates.md`. Since nothing is above a maximum, no exception is needed.

**Cohesion assessment (asked for at 399 lines):**
- The module is still cohesive. It holds one use case (start, plus a single advance cycle) and the checks at its own port boundary.
- R1's additions sit in the existing `# --- Storage` section, next to `_read`'s exact-tuple check and in the same style.
- Spending 14 lines on two contract checks is proportionate. Nothing could have been dropped without losing a required check.
- The headroom is now gone, so the next change to `cycle.py` will trigger a §5 cohesion assessment. The natural split is the storage-boundary group (`_require_lease`, `_read`, `_load`, `_persist`, about 55 lines). That is for planning, not a finding.

**Minimal, local, typed:**
- The change is confined to `cycle.py`, adds no imports, and uses no `Any` or `cast`. There is no dead or duplicated code.
- Line 151's positive `type(...) is not AnchorOk` → `raise` check also slightly improves static narrowing of `committed`, compared with the old reliance on the negative branch (DO-01). R1 does not make DO-01 worse.

## Findings

**NIT-1: error messages describe the contract imprecisely** (`cycle.py:109, 154`).
- Line 109 says "an int epoch", but the check requires an exact `int` and rejects `bool` and `int` subclasses.
- Line 154, "anchor length and head must be exact int and str", leaves out the subject its neighbours use ("store acknowledgement …"). Inside `_persist`, "anchor" also reads as the `anchor` parameter, which is the expected anchor sent to the store, not the reply.
- Failure scenario: someone debugging a `Lease(True)` rejection reads "int epoch", sees an epoch that is an `int`, and misdiagnoses it. Suggested wording: "exact int epoch" and "store acknowledgement fields must be exact int and str".

**NIT-2: the safety-critical position of `_require_lease` has no "why" comment** (`cycle.py:107-109, 246, 340`).
- Calling it before the `try` is the R1.2 property: an unvalidated token is never released. Nothing in the code says so, and the helper has no docstring.
- That matches `_require_snapshot`, but baseline §4 asks comments to explain why.
- Failure scenario: a later edit moves the call inside the `try` "for tidiness", and malformed values get passed to `release`. E13's `releases == []` assertion would catch it, so this is a NIT.

**NIT-3: the `_persist` docstring was not updated** (`cycle.py:143`).
- "…expose the extension only after commitment" now hides the new acknowledgement check.
- It also leans toward what R1.3 explicitly does not claim: a valid reply is not proof of durability.
- Suggested: "…only after a recognised acknowledgement".

**NIT-4: the two validations are structured differently** (`cycle.py:107-109` vs `:151-157`).
- Lease validation is a helper; acknowledgement validation is inline, which raises `_persist`'s cyclomatic count from 3 to 7.
- Inlining is defensible under the module-length limit; a helper would have pushed the module past 400 lines.
- Failure scenario: one more branch in `_persist` reaches the maximum of 8. Consider extracting it when the module is next split.

**NIT-5: the per-point E14 logic is spread across five places** (`test_cycle_hardening.py:373-402, 382-385, 388-391, 432-446, 466-494`).
- `store_for`, `script_append`, `invoke`, `expected_ack`, `assert_stopped_at` and the body of `test_e14_exact_acknowledgements_proceed_by_value` each branch on `point`.
- The expectations are still literal and each test checks one behaviour, but adding or changing a commit point means editing five places in step.
- A single per-point table (setup events, append number, expected records, expected runner calls) would read more clearly.
- Related:
  - `malformed_reply` (:525-547) builds all eleven values for every call and treats `"echo"` as a special case outside the dict.
  - `assert_bad_ack` (:559-562) holds assertions that apply only to some cases.
  - `append_script` is an unnamed positional 3-tuple (:121, :385).

**NIT-6: duplicated fixtures share names but not contracts** (`test_cycle_hardening.py:44-84, 87-137, 140-169`).
- Re-declaring the constants and `log_of`, `anchor_of` and `assert_stored` is justified: R1.4 requires a new, self-contained file, and `test_cycle.py` must not change.
- But `_ObservedStore.appends` holds 3-tuples here (:118) and 4-tuples with the result in `test_cycle.py:154`.
- `assert_released(store)` (:160) has a different signature and stricter meaning than `test_cycle.py:189`'s `assert_released(store, lease)`.
- `seed` also takes different parameters (`test_cycle.py:164`).
- The module docstring does not mention that the duplication is deliberate. Separately, the one-element `acquire_script` sentinel (:105-107), which is needed because `None` is a valid bad value, copies the fake's unexplained pattern (DO-16).
- Failure scenario: a maintainer moves an assertion between the files and is misled by the matching names.

**Strengths of the test file:**
- It touches no private fake state; it uses only `records`, `current_lease` and `expire`.
- Observation happens through a subclass that records every port call, including unsuccessful ones.
- `error.type is exception` (:308, :569) tightens `pytest.raises`, which would otherwise also accept subclasses.
- The spoof tests assert `calls == []`, which shows that no subclass `__eq__` ever ran.
- Positive controls include an equal but distinct `AnchorOk` (:410-415).

VERDICT: GO
