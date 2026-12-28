# 009-R2 R2-B (CO-3 ledger strict typing) — code review round 1 — Security (Claude Goldfish)

Fresh read-only Claude session (`claude -p --tools Read,Grep,Glob --permission-mode plan --no-session-persistence`, stdin closed) over a scratch input folder holding the brief, approval, obligation source, component contract, FP-001, baseline, candidate diff and log, the accepted revision and the candidate files. Coder: Codex. Started 2026-12-28T23:47:51Z; duration 93594 ms; cost USD 0.563; output tokens 9246. Evidence: `~/theseus-evidence/codex-logs/goldfish-009r2b-code-r1/`. Recorded verbatim; the operator did not filter it.

---

# R2-B (CO-3) security review, round 1

**Scope checked.** The diff touches only `drafts/assurance/ledger/ledger.py` and adds `tests/test_ledger_typing.py`. `test_ledger.py` and `test_ledger_remediation.py` don't appear in the diff, so they are unchanged. The tests were committed first: `3f59419` comes before `959c8b8` in `candidate-log.txt`. A search of `files/ledger.py` found no `cast`, `Any`, `# type: ignore` or `get_args`. The five `isinstance` uses are the ones already in the accepted revision (`:294`, `:594`, `:611`, `:619`, `:642`). Each one tests a value the ledger made itself, never caller input.

## Exact-type and integrity checks, boundary by boundary

1. **`_valid` (`files/ledger.py:212-227`).** The class check moves into `_is_event` (`:212-213`). Its body is the same exact-type `any(type(event) is cls for cls in _EVENTS)` as before (`before/ledger.py:213`), which is a permitted TypeGuard. It still runs first, before `event.at` or any other attribute is read, so a subclass or hostile object is rejected before any of its code runs. Before, the last branch was an implicit `return _valid_outcome(event)`. It is now an explicit positive `type(event) is Outcome` branch followed by `return False` (`:225-227`). That is stricter and fails closed. Nothing was replaced by `isinstance` or a Protocol.
2. **`apply` / `_transition` (`:238-258`).** Malformed, then started/not-started, then time-regression still come first and in the same order. The dispatch now uses three positive exact-type branches with a fallback of `Rejected(malformed, facts)` (`:258`). That fallback can't be reached because `_valid` has already required one of the three exact classes. If it were reached, it would fail closed and return the identical `facts`.
3. **`_EVENTS` (`:58`).** It is now a typed constant: an immutable tuple of the same three classes, in the same order that `get_args` returned. The exact-type checks and the name lookup at `:465` behave the same.
4. **The decode path (`:423-468`).**
   - **Nothing newly accepted.** The `type` key still has to be an exact `str` (`:463`), with a missing key read as `None` and rejected, just as at `before:403`. The key set still has to match exactly (`:466`), and `_parse_at` still runs before construction.
   - **New type checks at construction.** `_wire_event` adds exact-type checks while building the event. `_wire_string` and `_wire_integer` use `type(x) is not str/int`, so `bool` is rejected. These checks only add to the existing guards: the full `_valid(event)` and the canonical re-encode `encode(event) != data` still run afterwards, unchanged (`:490`). So decode cannot accept anything the accepted revision rejected.
   - **Nothing newly rejected.** Every type `_wire_event` requires is also required by `_valid` (str or int fields, `verdict` either `None` or `str`).
   - **No untyped crashes.** The only new exception is `MalformedEvent`, which is a `ValueError` and is caught at `:487`. The `obj[...]` lookups can't raise `KeyError`, because the key-set equality at `:466` has already passed. Unpacking the seven `_parse_at` parts happens inside the existing `try` (`:368-377`); there are always exactly seven parts, and any `ValueError` would still become `MalformedEvent`.
   - **Same argument order.** The positional arguments match each dataclass's field order (Started, Assigned, Outcome). If they didn't, the re-encode would fail closed.
5. **`encode`, `_unique_object`, `_reject_number`.** These change only in annotations. `None` → `NoReturn` changes no behaviour. Canonical bytes and digests are untouched: `_format_at`, `json.dumps` arguments and `_digest` are byte-identical.
6. **FP-001.** No collection-typed boundary was touched. `_require_log`, the exact-tuple checks in `verify_internal`, `verify_anchored`, `fold` and `append`, and the single-snapshot replay are all unchanged (`:540-647` match `before:482-589`).
7. **Subclass regression test (`files/test_ledger_typing.py:274-284`).** For each of Started, Assigned and Outcome, it checks:
   - **Positive control:** the exact event gives `Accepted` and `encode` gives bytes.
   - **Denial:** the derived event gives `Rejected(malformed)` with the identical `facts`, and `encode` raises `MalformedEvent`.

   This covers the places where narrowing changed (`_is_event`, `_valid`, `_transition`). The decode path can't yield a subclass, because names resolve only through `_EVENTS`. The existing test `test_ledger.py:704` (`"step":true`) already covers the new wire-type rejection on that path.

## Findings

**BLOCKING:** none.

**SHOULD-FIX:** none.

**NIT-1: `files/ledger.py:462`.** `fields: dict[str, object] = obj` gets its key type from the implicit `dict[Any, Any]` that a type checker infers after `type(obj) is dict`. No explicit `Any` or `cast` is written, but the `str` key type is asserted, not checked. Security impact is nil:
- The only producer is `_unique_object`, and JSON object keys are always `str`.
- The key-set equality at `:466` then checks every key exactly against the field names.
- Failure scenario: none reachable.

I'm noting it only so the correctness and craftsmanship reviewers see the implicit narrowing. No change is required.

**NIT-2: `files/test_ledger_typing.py:216-225`.** The derived classes are plain `pass` subclasses. The test shows they are rejected but not that none of their attributes are read. It can't fail open, because `_is_event` (`:217`) runs before any attribute access and runs no caller code. The brief asks only that subclass rejection is shown, so this is not required.

VERDICT: GO
