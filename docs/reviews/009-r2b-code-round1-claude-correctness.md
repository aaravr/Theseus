# 009-R2 R2-B (CO-3 ledger strict typing) — code review round 1 — Correctness (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, obligation source, component contract, FP-001, baseline, candidate diff and log, the accepted revision and the candidate files. Coder: Codex. Started 2026-12-28T23:47:51Z; duration 176709 ms; cost USD 0.923; output tokens 16779. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2b-code-r1/`. Recorded verbatim; the operator did not filter it.

---

I found no blocking issues. The candidate changes the typing only and keeps the behaviour of `before/ledger.py`. This was a static review: I read the files and ran nothing.

# R2-B (CO-3) code review, round 1: correctness and readiness

## What I checked

**`apply` / `_valid` / `_transition`** (`files/ledger.py:212-258`)
- **Exact-type gate kept.** The new `_is_event` (`:212-213`) does the same check as before (`any(type(event) is cls for cls in _EVENTS)`). It is a `TypeGuard` whose body is just that exact-type check, which the brief permits.
- **Same results.** The old code fell through to `_valid_outcome` / `_close` for whatever was left. The new code checks `type(event) is Outcome` explicitly, then fails closed (`:225-227`, `:256-258`). Because the exact-type gate runs first, the fail-closed branches can never be reached, so results are the same.
- **Order of checks unchanged:** malformed, then started/not-started (rules 2–3), then `time_regression`, then dispatch (`:238-247`). The new comment "Rules 2–3" matches `component-brief.md:131-132`.

**Encoding and digests**
- `encode` changed only by a `dict[str, object]` annotation (`:389-391`).
- `_format_at`, `_digest`, `json.dumps(sort_keys, separators, ensure_ascii=False)` and the record/verify/fold/append code are untouched, so canonical bytes and digest inputs are the same.
- `_EVENTS` has the same members in the same order as `get_args` produced (`:58`). Order doesn't matter anyway, because it is only used by `any` and by a lookup on unique names.

**`_parse_at`** (`:368-377`)
- `parts` always has exactly 7 entries, so the unpacking can't fail.
- The unpacking is inside the same `try`, and only `datetime`'s `ValueError` can be raised. Results are unchanged.

**Decode paths** (`:423-492`, compared with `before/ledger.py:401-434`). The decoder still returns only `Rejection.malformed` on failure and never raises.
- **Not a dict, or `type` missing or not a string:** `type(obj) is not dict`, then `_wire_string(fields.get("type"))`. A missing key gives `None`, which is rejected. Same as before.
- **Missing or extra keys:** the key-set check runs before `at` is parsed and before any field is read (`:466`). Same as before.
- **Fields of the wrong type:** before, the event was built and `_valid` rejected it afterwards. Now `_wire_string` / `_wire_integer` raise `MalformedEvent`, which is a `ValueError` caught at `:487`. Both give `Rejection.malformed`.
- **Bool where an int is expected:** `type(True) is not int`, so it is rejected. The oracle's `"step":true` case (`test_ledger.py:704`) still holds.
- **`verdict` null:** maps to `None` (`:453`), and a non-null verdict must be an exact `str`. `"go"` and `""` still reach `_valid` and are rejected (`test_ledger_remediation.py:432-437`).
- **Lone surrogates and out-of-range or empty values:** still caught by `_valid` at `:490`. `_wire_string` only checks the type.
- **Order:** the time is still parsed before the field values are checked (argument order at `:468`). This matches steps 4 → 5 of `component-brief.md:176-177`, and every failure gives the same result.
- **Field mapping:** the positional arguments in `_wire_event` match each dataclass's field order: Started (`at, increment, config_digest`), Assigned (`at, assignment, step, role, provider`), Outcome (`at, assignment, provider, exit_class, verdict`). The round-trip check `encode(event) != data` would also catch a swap.

**Strict typing** (reasoned against `mypy --strict`, not run)
- There is no `Any`, `cast`, `# type: ignore` or new `isinstance`. The only `isinstance` calls are on internal values (`:294`, `verify_anchored`, `fold`) and existed before.
- **Narrowing works:**
  - `type(x) is C` and `is not C` with an early raise or return narrow correctly.
  - The negated `TypeGuard` with an early return narrows the code that follows it.
  - `cls` from `next(..., None)` is narrowed by `cls is None or …: raise`.
  - The constructors in `_wire_event` are called directly, so `type[...]` never needs narrowing.
- **No unreachable-code errors:** the classes are not `@final`, so mypy won't narrow on the negative branch. That makes the fail-closed defaults count as reachable, and `--strict` doesn't enable `warn_unreachable` anyway.
- **Implicit `Any` is contained:** the only sources are `getattr` at `:390` and `json.loads` at `:482`. Both go straight into `object`-typed targets, and `--strict` doesn't flag either.
- **`_reject_number -> NoReturn`** fits `parse_float` / `parse_constant` (`Callable[[str], Any]`).

**New tests** (`files/test_ledger_typing.py`)
- **Positive controls:** an exact Started, Assigned and Outcome each give `Accepted(<literal Facts>)`. I recomputed the expected values by hand from the brief's rules: STARTED, ASSIGNED (step 1 is new, coder `codex` added, `next_assignment` 2) and CLOSED (step completed, OutcomeFact, no verdict). All three are correct.
- **Denials:** a plain dataclass subclass of each event gives `Rejected(malformed, facts)` with `result.facts is facts`, and `encode` raises `MalformedEvent`.
- **Catches the obvious wrong fix:** if `_is_event` or `_valid` used `isinstance`, the subclass would be accepted and the test would fail. That is the FP-001/M1 regression the brief worries about.
- **Covers what the brief asks:** the narrowing changed in `_valid` (`apply` and `encode` go through it) and in `_transition` (only reachable after `_valid`). `_wire_event` dispatches on `cls` taken from `_EVENTS`, so callers can't pass in a subclass there.

**Done-when (readiness)**
1. **Tests before code:** met. The log lists `3f59419` (tests) before `959c8b8` (code), oldest first.
2. **Scope:** met. The diff touches only `ledger.py` and the new `test_ledger_typing.py`, and neither oracle file changed.
3. **Reviews:** this report is one of the required review dimensions.
4. **Executable verification and admission:** not recorded in the candidate log (see N4).

## BLOCKING

None.

## SHOULD-FIX

None.

## NIT

- **N1. Weak check on `encode` in the new test** (`files/test_ledger_typing.py:278`). The positive control only checks `type(encode(event)) is bytes`.
  - **Failure scenario:** an `encode` that returned the wrong canonical bytes would still pass this file.
  - The oracle (`test_ledger.py` L11, X5–X11) already checks the exact bytes, so this file adds nothing on encoding. A literal payload would make the file stand on its own, but it isn't required.
- **N2. Two type checks on the decode path, only one covered by tests** (`files/ledger.py:423-432` and `:490`). `_wire_string` / `_wire_integer` repeat the exact-type rule that `_text`, `_integer` and `_valid_*` already enforce.
  - The oracle only exercises `"step":true`. No test feeds a non-string `role`, `provider`, `increment` or `verdict`, or a string `assignment`.
  - **Failure scenario:** dropping one `_wire_*` check, or making it looser, would break no test.
  - It would also change no behaviour, because `_valid` stays the authoritative check. So this is redundancy, not a defect, and I'm not asking for new tests beyond the brief.
- **N3. The event set is spelled out twice** (`files/ledger.py:57-58`). The `_EventValue` alias and the `_EVENTS` tuple both list the three classes. The brief explicitly allows typed constants in place of `get_args`, and any drift would need a schema version change anyway.
- **N4. Readiness gaps in the log** (`candidate-log.txt`).
  - It doesn't show which files each commit touched, so I can't confirm from this material that `3f59419` contains only the test file.
  - Nothing records executable verification and admission as pending. The operator needs to state that in the R2-B acceptance record, as was done for R2-A (`approval.md:48`).

VERDICT: GO
