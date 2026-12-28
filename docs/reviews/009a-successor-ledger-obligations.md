# 009a-successor ledger: obligations, reassessments and remediation scope

**Authority:** Z0's decision of 2026-12-28.
**Subject:** `drafts/assurance/ledger/ledger.py` and `tests/test_ledger.py` at `ae3769b` (reviewed at `fb781b7`).
**Author:** Claude (operator, Elephant). This is an analysis by reading. Nothing was executed.

## 1. Classification (unchanged)

- The original **static correctness GO** (`docs/reviews/009a-successor-code-round1-claude.md`) stands.
- The ledger is **not** craftsmanship-compliant (`009a-successor-structural-quality.md`: DOES NOT MEET BASELINE).
- It is **not** executable-verified and **not** admitted.

## 2. Ledger obligations

These obligations belong to the ledger. They are not absorbed into 009b or 009c.

| ID | Source | Obligation | Weight |
|---|---|---|---|
| RO-1 | code review | Test the year bound 2000–9999 (both edges and both sides) | regression |
| RO-2 | code review | Test the `role` vocabulary | regression |
| RO-3 | code review | Test the `exit_class` vocabulary | regression |
| RO-4 | code review | Test the `verdict` vocabulary | regression |
| RO-5 | code review | Test the `config_digest` length | regression |
| RO-6 | code review | Test the empty `increment` | regression |
| CO-1 | craftsmanship | `apply` (`ledger.py:185–254`): 50 logical lines, CC 34, cognitive 42, nesting 3. No exception granted. | baseline violation |
| CO-2 | craftsmanship | `_valid` (`:158–182`): CC 17, cognitive 14. Its rules are duplicated elsewhere. | baseline violation |
| M1 | security | `fold` iterates the log twice, once to verify and once to decode | **material**, see §3 |
| L1 | security | A hostile `tzinfo` can bypass `time_regression`; `append` stores bytes that differ from the applied event | **material**, see §4 |
| L2 | security | `strftime`/`strptime` touch the environment (locale, TZ, `tzset`) and lazily import `_strptime` | purity, see §4 |
| L3 | security | `apply` raises `IndexError` on inconsistent hand-built `Facts` | documentation precondition |
| L4 | security | Docstrings are missing or overstated | documentation |
| L5 | security | Unrestricted Unicode provider strings allow identity confusion | constraint on 009c (schema) |

The security assessment's further observations (its items 3–7: exception values, O(N²) append, import-probe gaps, mutable `_EVENTS`, string `kind` fields, missing codec tests) stay recorded there as non-material ledger obligations. R1 also covers `verify_internal(None)`, and R6 covers `_EVENTS`.

## 3. M1 reassessed against the input contract

**Contract.** The brief (`009a-successor-ledger.md:194`) says "A log is a tuple of records". The annotations say `tuple[Record, ...]`. Nothing enforces either.

**Mechanism.** `fold` (`ledger.py:399–412`) calls `verify_internal(log)` and then iterates `log` again to decode. `verify_internal` checks each record's exact type, links and digests. It does not check the log's own type, and it doesn't keep what it saw.

**Cases:**

| Input | What happens | Within the contract? |
|---|---|---|
| exact `tuple` | Immutable, so both passes see the same records. Safe. | yes |
| a generator or iterator, e.g. `fold(iter(log))` | Verification consumes it, then decoding sees nothing. It returns `EMPTY` with no error. | no, but the annotation can't stop it |
| a `tuple` subclass overriding `__iter__` | It passes `isinstance(log, tuple)` and the annotation. It can give verification a valid chain and decoding a different one. | yes, as typed |
| a `list` mutated between passes | Only possible under concurrent mutation | no |

**Assessment: material, not cosmetic.** `fold` is the integrity gate between stored bytes and the projection that 009b decides on. In the second and third cases the gate fails open: it reports success for records it never checked, or for an empty state in place of a non-empty one.

An empty projection read as "not started" or "no steps" would lead the policy to launch step 1 again on an increment already under way. The documented contract names a tuple, but the exact-type discipline used everywhere else in the ledger (`type(record) is Record`) is missing at exactly this point.

Exploiting the subclass case needs in-process code. That limits the threat today, which is why there is no blocking finding. The iterator case needs only a careless adapter.

**Fix (R1):**
- `fold`, `append`, `verify_internal` and `verify_anchored` require `type(log) is tuple`. Anything else raises `TypeError`.
- Each verifies and decodes the same, single pass or snapshot.
- Add regression tests for `iter(log)`, a `list`, and a hostile `tuple` subclass.

## 4. Date and time: deterministic replay

**Supported environment.** CPython `>=3.12,<3.13` (`pyproject.toml`), on any locale and TZ.

**Encoding.** `encode` uses `strftime("%Y-%m-%dT%H:%M:%S.%fZ")`, which has only numeric directives plus `%f` (formatted by Python itself). With `_valid` enforcing years 2000–9999, every field has a fixed width and ASCII digits. Numeric directives don't depend on locale or TZ. **Bytes are reproducible.**

**Decoding.** `decode` checks that the timestamp is 27 characters long, calls `strptime`, then accepts only when `encode(event) == data`.
- `_strptime` matches with `IGNORECASE` and Unicode `\d`. It therefore accepts a lowercase `t`/`z` and non-ASCII digits.
- The canonical re-encode then rejects those inputs as `malformed`, every time.
- A locale change only rebuilds `_strptime`'s regex cache, and the numeric patterns don't change.
- **The accept/reject outcome and the decoded value are reproducible.**

**Conclusion.** The date/time findings do **not** break deterministic replay of stored logs in the supported environment. What they do break:

1. **Purity (L2).** Decoding reads the process locale. `_strptime`'s `LocaleTime` calls `time.tzset()`, a process-global side effect, and the first call imports `_strptime`. That breaks the baseline's domain-ring rule (no environment access). Behaviour on other interpreters or major versions hasn't been assessed and isn't supported.
2. **Append/replay divergence (L1).** `_valid` calls `event.at.utcoffset()` once, and `apply` compares aware datetimes, which calls `utcoffset()` again. A hostile `tzinfo` can answer differently on each call, so the comparison isn't stable.
   - So `append` can accept an event that passes `time_regression` at append time.
   - It then stores `encode(event)`. Encoding uses the naive wall-clock fields and ignores the offset.
   - On the next `fold`, the stored bytes decode with `timezone.utc` and may fail `time_regression`. The whole log then raises `LedgerRejection`.
   - The result is a **poisoned log**: accepted once, then permanently unreadable.
   - Also, the `Facts.last_at` returned by `append` keeps the caller's `tzinfo`, so the returned projection differs from the replayed one.
   - Replay itself stays deterministic. It is the append-time view that diverges from it. This is material for an append-only ledger.

This analysis is by reading only. Executable confirmation across locales and TZ settings is part of R4.

## 5. Remediation scope (concise; public contract preserved)

**Not started.** This is a scope for Z0's approval, not a repair round. It changes no public name, signature, event schema, encoding byte, digest preimage or `Rejection` member. Existing valid logs keep their bytes and digests.

| # | Change | Addresses | Notes |
|---|---|---|---|
| R1 | Exact-`tuple` check on logs, with verification and decoding over the same snapshot | M1 | Raises `TypeError` on a non-tuple; only invalid inputs change behaviour |
| R2 | `_valid` requires `type(event.at.tzinfo) is timezone` and an offset of zero. `append` applies and returns `decode(encode(event))`, which is the event it stores. | L1 | The appended `Facts` equal the replayed `Facts` |
| R3 | Split `apply` into per-event handlers (started, assigned, outcome) and `_valid` into per-event validators, each within the §5 limits. No behaviour change. | CO-1, CO-2 | The existing tests are the behavioural oracle |
| R4 | Tests for RO-1..RO-6; M1 and L1 regressions; append/replay equality | RO-1..6, M1, L1 | Tests are written first, as usual |
| R5 | Contract docstrings: the log is an exact tuple; `apply` expects ledger-produced `Facts` | L3, L4 | |
| R6 | One definition per vocabulary and per bound, shared by validation and decoding | CO-2 duplication | |
| R7 (optional) | A fixed-position ASCII time codec in place of `strftime`/`strptime`, giving identical bytes | L2 | Separable; only for domain purity |

**Out of scope:**
- L5 (Unicode provider identity) changes the schema, so it is recorded as a constraint on 009c's provider roster.
- No uncontrolled refactor: R3 is limited to the two functions named.

**Ordering:**
- R1, R2 and R4 come first: they are integrity fixes with regression tests.
- R3, R5 and R6 follow without changing behaviour.
- R7 is last, or deferred.

**Review:**
- 009a is elevated risk, so this needs correctness, security and craftsmanship review.
- Craftsmanship compliance is a required acceptance dimension.

## 6. Effect on 009b

009b reads `Facts` fields only. It never calls `fold`, `append`, `apply` or the codec. None of M1, L1, L2 or CO-1/2 affects its inputs as specified. Its tests build literal `Facts` and don't depend on ledger behaviour.

## 7. Outstanding after 009a-R (Z0, 2026-12-28)

009a-R (`222bb3b`, accepted at `0ee95d3`) closed M1, L1, L2, L4, CO-1, CO-2, RO-1..RO-6 and the R6 duplications. All of this is by reading; executable verification is pending.

| ID | Source | Obligation | Constraint |
|---|---|---|---|
| CO-3 | 009a-R craftsmanship review S1 | Strict typing: the annotations in `_valid` and `apply` do not narrow `object`, and `_EVENTS` is typed `tuple[Any, ...]` (`ledger.py:58`, `:213-215`, `:244`). A strict type checker would fail. | **Do not weaken exact-type validation.** `isinstance` or `cast` would reopen FP-001/M1. No repair round is started without Z0's approval. |
