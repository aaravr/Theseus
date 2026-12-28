# Security assessment: 009a-successor ledger (`ledger.py`)

**Scope and method.** I only read `brief.md`, `ledger.py`, `test_ledger.py` and `craftsmanship-baseline.md`. I executed nothing and changed no files. Every conclusion comes from reading the code, so none of it has been checked by running anything. The 426-line length is not treated as a security finding.

## Summary

I found no HIGH findings. The decoding of untrusted bytes is strict and closed. I could not find any payload bytes that cause an unhandled exception, unbounded work beyond the size of the input, or two different results. The digest preimage is unambiguous and carries a domain-separation prefix.

The remaining findings are at the API trust boundary, where in-process callers supply the log, the `Facts` or the event objects. They also cover some indirect impurity in the date and time functions and some missing documentation of limits. None of them can be triggered by untrusted payload bytes alone, so none blocks.

---

## HIGH

None.

---

## MEDIUM

### M1. `fold` reads the log twice without taking a snapshot, so a lazy or adversarial log skips integrity checks
- **Evidence:**
  - `ledger.py:400` runs `verify_internal(log)`, which loops over `log` once (`ledger.py:365`).
  - `ledger.py:404` then loops over `log` a second time to decode and apply.
  - Nothing checks that `log` is actually a `tuple`. The `tuple[Record, ...]` annotation is not enforced.
  - `append` reads `log` again at `ledger.py:418`, `422`, `423` and `426`.
- **Failure input:**
  - `fold(r for r in G)` or `fold(iter(G))`: `verify_internal` uses up the generator and returns `IntegrityOk(5, …)`. The second loop then sees nothing, so `fold` **silently returns `EMPTY`** with no error.
  - An adversarial iterable can return a valid chain on its first `__iter__` and forged records on its second. `fold` would then project facts from records it never verified.
  - A realistic trigger is a future storage adapter that streams records lazily.
- **Why it doesn't block:** it needs a caller in the same process that breaks the declared type. Untrusted bytes cannot reach it.
- **Change:**
  - At the start of `fold`, `append` and `verify_internal`, either take a snapshot (`log = tuple(log)`) or reject anything that is not a `tuple`. For example, `type(log) is not tuple` could become `IntegrityError("shape", 0)`, or a `TypeError`, whichever the brief owner prefers.
  - Then verify and decode the same snapshot.
  - Add a test where `fold(iter(G))` must equal `FG` or must raise.

---

## LOW

### L1. `append` returns facts built from the caller's object, not from the bytes it stores; a hostile `tzinfo` can poison the log
- **Evidence:**
  - `_valid` checks only `type(event.at) is _datetime` and `utcoffset() == timedelta(0)` (`ledger.py:161-167`). Any `tzinfo` subclass is accepted, and its `utcoffset` runs caller code each time it is called.
  - That happens in `_valid`, in the time comparison at `ledger.py:192` (the two timestamps have different `tzinfo` objects, so Python calls `utcoffset` on both), and again in `encode` (`ledger.py:258`).
  - `append` applies the object (`ledger.py:419`) but stores `encode(event)` (`ledger.py:424`). The stored bytes are never decoded back.
- **Attack input:**
  - Start from `last_at = T(10)`.
  - Submit `Assigned(datetime(2026,12,28,0,0,5,tzinfo=Flip()), …)`, where `Flip.utcoffset` returns `timedelta(0)` when `_valid` asks and `timedelta(hours=-1)` during the comparison.
  - The comparison then sees the event as later than `last_at`, so `time_regression` is skipped. The stored payload still says `…00:00:05.000000Z`.
  - The appended log now fails `fold` with `LedgerRejection(time_regression, seq)`. Every later `append` raises, so the stored log is permanently poisoned.
- **Related effects:**
  - `Facts.last_at` keeps the caller's `tzinfo` object, which may be mutable. That weakens the brief's statement that "a `Facts` value can never change" (brief.md:89).
  - If `utcoffset` raises something other than `TypeError`, `ValueError` or `OverflowError` (`ledger.py:166`), the exception escapes `apply` and `encode`. The contract says `apply` returns `Rejected(malformed)` instead.
- **Change:** in `append`, call `canonical = decode(encode(event))`, then `apply(facts, canonical)`. That way the returned facts depend only on the stored bytes, and equal `fold(new_log)` by construction. Separately, consider requiring `event.at.tzinfo is timezone.utc` in `_valid`. That is stricter than the brief, so Z0 would need to agree.

### L2. Date formatting and parsing reach the environment, the filesystem and modules outside the allowlist
- **Evidence:**
  - `encode` calls `strftime` (`ledger.py:262`). CPython hands this to `time.strftime`, and from there to C `strftime`. glibc's `strftime` calls `tzset()`, which reads the `TZ` environment variable and may read `/etc/localtime` or zoneinfo files. It also changes process-wide C state.
  - `decode` calls `strptime` (`ledger.py:308`). That imports `_strptime`, which in turn imports `time`, `locale`, `calendar`, `re` and `_thread`. It also queries the process `LC_TIME` locale and keeps module-level caches.
- **What is not affected:** results stay deterministic within the valid domain. The year range at `ledger.py:161` and the canonical re-encode at `ledger.py:310` make sure Unicode `\d` digits, lowercase `t`/`z` (which `_strptime` matches case-insensitively) and `%m`/`%d` widths of one or two digits all end up as `malformed`.
- **What is affected:** the code breaks baseline §1, which forbids environment and filesystem access in the Domain ring. "Pure" (`ledger.py:1`) is overstated. The L10 import probe (`test_ledger.py:651-671`) cannot see these indirect imports.
- **Change:**
  - Format by hand: `f"{at.year:04d}-{at.month:02d}-{at.day:02d}T{at.hour:02d}:{at.minute:02d}:{at.second:02d}.{at.microsecond:06d}Z"`.
  - Parse by fixed position: check that each digit is ASCII `0`–`9`, require the literal `-`, `T`, `:`, `.` and `Z` separators, and build the value with `datetime(..., tzinfo=timezone.utc)`.
  - Over the valid domain this produces exactly the same bytes. The brief names `strftime` and `strptime`, so the brief owner or Z0 would need to accept this wording deviation.

### L3. `apply` trusts that `Facts` is internally consistent, but `Facts` is public and unvalidated
- **Evidence:** `steps[-1]` at `ledger.py:210` and `ledger.py:250`. `Facts` has public defaults and runs no checks (`ledger.py:81-93`).
- **Failure input:** `apply(Facts(started=True, current_step=1), Assigned(T(1), 1, 1, "coder", "x"))` raises an unhandled `IndexError`. Similarly, `open_assignment` set with `steps=()` makes an `Outcome` raise `IndexError` at line 250.
- **Change:** state in the docstring that `facts` must come from `EMPTY`, `fold` or `apply`, or add one named consistency check. `fold` and `append` only ever produce consistent `Facts`.

### L4. Docstrings overstate some guarantees and leave others unstated
- **Evidence:**
  - The module docstring says "Pure … immutable projection" (`ledger.py:1`). L1 and L2 show where that falls short.
  - Only `verify_internal` documents its limits (`ledger.py:359-363`). That docstring is accurate.
  - `verify_anchored` (`ledger.py:382`), `fold` (`ledger.py:399`) and `append` (`ledger.py:415`) have no docstrings.
- **What is unstated:**
  - `fold` and `append` check internal consistency only. `fold(G[:4])` succeeds.
  - `append` will extend a truncated or completely rewritten log and produce a chain that is valid internally.
  - `verify_anchored` is only as strong as the integrity and authenticity of the anchors, which this code never establishes (brief.md:232).
  - The chain is an unkeyed SHA-256, so anyone holding the log can rebuild it. It is not tied to a specific increment, so a whole log from another increment passes `verify_internal`.
- **Change:** add contract docstrings to these three functions stating the limits above.

### L5. Provider strings are unrestricted Unicode, so identities can be confused downstream
- **Evidence:** `_text` (`ledger.py:148-155`) accepts any non-empty, UTF-8-encodable string of any length. `coders` membership uses exact string equality (`ledger.py:221`).
- **Failure input:** a coder `"codex"` and a reviewer `"codex\u200b"` (zero-width space), or the NFC and NFD forms of the same name, are different strings. The ledger records them as different providers, which defeats the 009c rule that a reviewer must not also be a coder. The ledger "decides nothing" (brief.md:45), so this is a risk for downstream code.
- **Change:** in a future schema version, limit `provider` (and possibly `increment`) to a closed ASCII pattern with a maximum length, such as `[a-z0-9-]{1,64}`. Until then, record this as a constraint that 009c must handle.

---

## INFO

1. **Strict decoding: verified as sound by reading.**
   - **UTF-8:** strict mode (`ledger.py:295`) rejects overlong and CESU-encoded surrogates. A BOM raises `JSONDecodeError`, which is a `ValueError` and is caught.
   - **Duplicate keys:** rejected at every nesting level (`ledger.py:268-274`).
   - **Number hooks:**
     - Fractions and exponents are rejected (`ledger.py:277-278`, `297`).
     - `NaN` and `±Infinity` are rejected.
     - `-1` and `0` fail the first-digit check (`ledger.py:283`). Leading zeros are a JSON syntax error.
     - Tokens longer than 10 digits are rejected before `int()` is called (`ledger.py:283`). The 5,001-digit token never gets converted, so the interpreter's integer-to-string limit doesn't matter.
     - For 10-digit tokens with a non-zero first digit, the string comparison matches the numeric comparison (`ledger.py:285`).
   - **JSON-level surrogates:** a lone surrogate from `\ud800` is caught by `_text` (`ledger.py:310`). A valid escaped pair is rejected by the canonical re-encode, which writes raw UTF-8.
   - **Literal check:** `true`, `null` or a nested value in an integer field fails `_integer`.
   - **Event shape:** the key set must match exactly (`ledger.py:303`), and the class comes only from the fixed `_EVENTS` map (`ledger.py:302`). Nothing goes through `eval`, `getattr` on untrusted names, or `pickle`.
   - **Exceptions:** deep nesting raises `RecursionError`, which is caught (`ledger.py:313`).
   - **Same bytes, same result:** decode depends only on the bytes, so the same input always gives the same result.
   - **Resources:** memory and time grow linearly with the payload size.
2. **The digest preimage is unambiguous** (`ledger.py:350-355`). It is a fixed domain tag, then decimal `seq` (which cannot contain `\n`), then `\n`, then a 64-character `prev`, then `\n`, then the payload, which runs to the end. A payload cannot be confused with header fields.
   - `seq` must be exactly an `int` (so `bool` is excluded) and must equal its index.
   - `prev` and `digest` must be lowercase hex (`ledger.py:366-377`).
   - Comparisons are not constant-time, which doesn't matter because nothing secret is compared.
3. **Exceptions are used as values.**
   - `IntegrityError` and `LedgerRejection` are dataclasses that are neither frozen nor hashable (`ledger.py:131-134`, `331-334`). `IntegrityError` is both returned (`ledger.py:371-377`) and raised (`ledger.py:402`). Each call creates a fresh one, so this is safe, but callers can change it.
   - The single `except` (`ledger.py:313`) wraps the whole of `decode`. Any internal `TypeError` caused by a programming mistake would be reported as `malformed` instead of surfacing. Narrowing the `try` to the parsing calls would fix that.
4. **Cost and size.** `append` re-folds and re-hashes the whole log on every call (`ledger.py:418`), so building N records costs O(N²). No length limit exists for payloads or strings. Neither is a security problem today, but both are worth noting before a persistence adapter is added.
5. **Gaps in the L10 import probe.** The probe (`test_ledger.py:651-671`) does not flag `eval`, `exec`, `compile`, `open`, `getattr(__builtins__, …)` or `builtins.__import__`, and it cannot see indirect imports (see L2). The production code uses none of these today. Adding them to the probe's deny list would make it harder to slip past.
6. **Minor robustness and state.**
   - `verify_internal(None)` raises `TypeError` instead of returning an `IntegrityError`.
   - `_EVENTS` (`ledger.py:46`) is a mutable dict at module level. Baseline §2 forbids mutable module-level state, so a `MappingProxyType` or `if`/`elif` dispatch would comply.
   - `AnchorError.kind` and `IntegrityError.kind` are plain `str` values, although baseline §3 says closed vocabularies should be enums.
   - Once `next_assignment` exceeds 2,147,483,647, no further `Assigned` can be accepted. The brief allows this, and it can't happen in practice.
7. **Tests worth adding.** I found no tests for:
   - a BOM
   - deep nesting
   - `-1`, `0` and `01` tokens
   - an escaped valid surrogate pair
   - lowercase `t`/`z` and non-ASCII digits in `at`
   - `fold` given an iterator
   - `append` given a `tzinfo` that changes its offset between calls (L1)

---

SECURITY: NO BLOCKING FINDINGS