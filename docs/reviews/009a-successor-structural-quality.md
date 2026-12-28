# 009a-successor · Structural quality (craftsmanship assessment)

**Recorded by Z0's decision of 2026-12-28.**
- Z0 authorised two fresh read-only Goldfish assessments, one for security and one for craftsmanship.
- These findings are recorded **separately**. They do **not** change the round 1 static correctness GO.
- **No repair is authorised.** The implementation is not rejected because of its 426 lines.

**Assessor:** a fresh, headless, read-only Claude session. That is cross-provider, because Codex wrote the ledger. It had Read, Grep and Glob only, and was given only the brief, `ledger.py`, `test_ledger.py` and the baseline at 151698d. Nothing was executed. It cost USD 0.90 and took 252 s. The security assessment is in `009a-successor-security-assessment-claude.md` (USD 0.73, 214 s).

## Summary (the Elephant's index of the report below; nothing dropped or overridden)

| Dimension | Finding |
|---|---|
| Overall | **CRAFTSMANSHIP: DOES NOT MEET BASELINE** |
| Cohesion | The 426-line module is **cohesive**: one reason to change (the 009a schema). Splitting it into four modules would fragment it artificially. **The length is accepted without an exception.** |
| Complexity, above maximum | `apply` (`ledger.py:185-254`): 50 logical lines, CC 34, cognitive 42, nesting 3. `_valid` (`:158-182`): CC 17, cognitive 14. **No exception granted**, because a domain-aligned split exists. These are BLOCKING findings B1 and B2 under the baseline. |
| Approved exceptions | E1: `decode`, CC 12. E2: `verify_internal`, CC 10. Both were approved by the cross-provider assessor, and each lapses if its SHOULD-FIX is applied. |
| Duplication | Four rules are encoded twice: the integer bound, the event-class set, the verdict-recorded predicate, and the role and verdict vocabularies. Repetition in the test fixtures is accepted. |
| Readability and typing | Contract docstrings are missing on most of the public API. `apply` and `encode` don't narrow `event: object`. Private helpers are unannotated. `kind` is a bare `str`. The underscore-aliased imports are noisy. The dual-role exceptions are undocumented. The `try` in `decode` is too wide. |
| Rings | Conformant. The one NIT is the mutable `_EVENTS` dict at module level. |
| Tests | Faithful to the brief and readable. The denial tables run as loops instead of being parametrised, L4 mixes concerns, and the `G` fixture asserts. |

## Disposition

- **Static correctness acceptance:** unchanged. Round 1 was GO, at fb781b7.
- **Craftsmanship:** **not met.** B1 and B2 are recorded as **ledger craftsmanship obligations CO-1 (`apply`) and CO-2 (`_valid`)**, together with the SHOULD-FIX list.
  - They stay with the ledger, like the regression obligations RO-1 to RO-6, and are **not** absorbed into 009b or 009c.
  - Fixing them needs a separately approved ledger repair or increment. **No refactoring increment is started** on the strength of this report.
- **Security:** no blocking findings. M1 (`fold` reads the log twice, so a non-tuple log could skip verification) and L1–L5 are recorded as ledger security notes for that same future ledger change.
- **Executable verification and formal assurance admission:** still pending.

---

## Craftsmanship report (verbatim)

# Craftsmanship assessment: 009a-successor `ledger.py` / `test_ledger.py`

I measured everything by reading the files; nothing was executed. I'm the reviewer from a different provider than the author (Claude reviewing Codex), so under baseline §5 (`craftsmanship-baseline.md:91`) I'm eligible to approve the named exceptions below. The earlier static correctness GO is not reassessed here.

## 1. Function metrics

These use the baseline definitions at `craftsmanship-baseline.md:70-85`. Conventions:
- **LL** = logical lines; a wrapped statement counts once; `else:` counts as a line.
- **CC** = cyclomatic complexity; every `and`/`or` operator counts.
- **Cog** = cognitive complexity; `try` adds no nesting.
- **Nest** = nesting depth; **P** = parameter count.
- ● = at or above target. ▲ = above maximum.
- Targets / maxima: LL 15–25 / 40; CC 5 / 8; Cog 7 / 10; Nest 2 / 3; P 3–4 / 5.

| Function | LL | CC | Cog | Nest | P |
|---|---|---|---|---|---|
| `_Event.type` `ledger.py:16-18` | 1 | 1 | 0 | 0 | 0 |
| `_hex_digest` `:137-141` | 1 | 4 | 1 | 0 | 1 |
| `_integer` `:144-145` | 1 | 2 | 1 | 0 | 1 |
| `_text` `:148-155` | 7 | 4 | 3 | 1 | 1 |
| `_valid` `:158-182` | 16 ● | **17 ▲** | **14 ▲** | 2 ● | 1 |
| `apply` `:185-254` | **50 ▲** | **34 ▲** | **42 ▲** | 3 ● (at max) | 2 |
| `encode` `:257-265` | 6 | 3 | 1 | 1 | 1 |
| `_unique_object` `:268-274` | 6 | 3 | 3 | 2 ● | 1 |
| `_reject_number` `:277-278` | 1 | 1 | 0 | 0 | 1 |
| `_parse_integer` `:281-288` | 3 | 7 ● | 3 | 1 | 1 |
| `decode` `:291-314` | 20 ● | **12 ▲** | 10 ● (at max) | 2 ● | 1 |
| `_digest` `:350-355` | 2 | 1 | 0 | 0 | 3 ● |
| `verify_internal` `:358-379` | 12 | **10 ▲** | 10 ● (at max) | 2 ● | 1 |
| `verify_anchored` `:382-396` | 12 | 7 ● | 6 | 1 | 3 ● |
| `fold` `:399-412` | 13 | 5 ● | 6 | 2 ● | 1 |
| `append` `:415-426` | 9 | 3 | 2 | 1 | 2 |

Derivations for the values above maximum:

**`_valid`**
- CC 17 = 1, plus 6 `if`s (`:159,161,164,168,170,172`), plus 1 `except` (`:166`), plus 9 boolean operators (`:161`, `:169`, `:170`, `:174-175` ×2, `:178-180` ×4).
- Cog 14 comes from 6 `if`s, 1 `except`, and 7 boolean-sequence increments.

**`apply`**
- LL 50 (49 if `else:` at `:218` is not counted).
- CC 34 = 1, plus 20 `if`s, plus 13 boolean operators (`:188,190,192,221,232`, `:236` ×2, `:238` ×2, `:243`, `:247-249` ×3).
- Cog 42:
  - 5 top-level guards (`:186-194`) give 5, and their `and`s add 3.
  - `if` at `:202` adds 1.
  - 5 `if`s nested at level 1 (`:203,205,207,209,221`) add 2 each, and the `and` at `:221` adds 1.
  - `:211` and `:213` at level 2 add 3 each.
  - `else` at `:218` adds 1.
  - 7 top-level `if`s for Outcome (`:230-247`) add 7, and their operator sequences add 8.
- Nesting: `:202` → `:209` → `:211`.

**`decode`**
- CC 12 = 1, plus 5 `if`s, plus 4 `or`s, plus 1 comprehension `for` (`:303`), plus 1 `except` (`:313`).

**`verify_internal`**
- CC 10 = 1, plus 1 `for`, plus 4 `if`s, plus 4 `or`s in the shape predicate (`:366-370`).

## 2. Module cohesion (426 lines, over 400)

The module falls into four sections:
- events and validity (`:9-182`);
- the projection: `Facts`, `Rejection` and `apply` (`:49-254`);
- the canonical codec (`:257-314`);
- records, digest and verification, plus `fold` and `append` (`:317-426`).

These are not independent reasons to change:
- A schema change touches events, `_valid`, the codec's field sets and `apply` all at once.
- The digest domain tag `theseus-009a-event-v1` (`:352`) is tied to the same schema version.
- The codec depends on `_valid`, and `fold`/`append` depend on all three other sections.

Two splits were considered:
- **Four modules** would fragment the code artificially. The codec would be about 60 lines and the chain about 80, private helpers would have to become cross-module API, and `test_ledger.py:11` imports everything from `ledger.ledger`. Keeping that import would need a re-export facade, which is the kind of indirection that carries no decision (§4).
- **Two modules** (projection vs. wire/integrity) is the only defensible seam. I don't recommend it now. Revisit it if a second schema version or a later increment adds to the module.

**Verdict: the module is cohesive. One domain unit, one reason to change (the 009a ledger schema). I accept the length.** The refactors in B1 and B2 will add roughly 20–30 lines, and that is acceptable for the same reason.

## 3. Duplication

**Rules encoded twice (fix these):**
- **The integer bound.** It is `_MAX_INTEGER = 2147483647` at `:11` and again as the literals `10` and `"2147483647"` at `:283,285`. Derive both from `str(_MAX_INTEGER)`.
- **The set of event classes.** It appears at `:46`, `:159` and `:291`. Define `Event = Started | Assigned | Outcome` and one `_EVENT_TYPES` tuple, and use them in all three places.
- **The "verdict recorded" predicate.** `opened.role == "reviewer" and event.verdict is not None` appears at `:243` and again at `:248`. Compute it once.
- **The vocabularies.** `"coder"`/`"reviewer"` and `"GO"`/`"CHANGES"` appear inline at `:175,180`, and `"coder"`, `"reviewer"` and `"ok"` are repeated across `:221-247`, while exit classes get a constant (`:12`). Name `_ROLES` and `_VERDICTS` the same way.

**Acceptable repetition:**
- `AnchorOk` and `IntegrityOk` have identical shapes (`:325-340`), but the brief requires both (`brief.md:206,221`).
- `test_ledger.py:74-89` rebuilds the digest preimage on purpose, as required by `brief.md:286`.
- The literal `Facts` fixtures in the tests repeat values for clarity.

**Done well:** validity is centralised in a single `_valid`, shared by `apply`, `encode` and `decode` (`:186,258,310`), exactly as `brief.md:76` requires.

## 4. Readability

**Naming**
- Domain names follow the brief closely, which is good.
- The predicate helpers read like nouns or computations:
  - `_hex_digest` (`:137`) sounds like it computes a digest;
  - `_integer`, `_text` and `_valid` sound like values.
- Rename them to `_is_hex_digest`, `_is_bounded_int`, `_is_text` and `_is_valid` (NIT).

**Docstrings**
- Only three exist: the module (`:1`), `MalformedEvent` (`:128`) and `verify_internal` (`:359`).
- Baseline §4 (`:55`) says public APIs document contracts. These have none:
  - `apply`: first failing rule wins, and the same `facts` object comes back on rejection;
  - `fold`: an integrity failure takes precedence over a rejection, and both raise;
  - `append`: raises on a bad log, returns `Rejected` on a bad event;
  - `decode`, `verify_anchored`, `Facts`, `Record` and `Rejection`.

**Implicit invariants**
- `steps[-1]` at `:210` relies on `current_step` always being the last `StepFact`. Its safety when `current_step == 0` depends on `_integer` rejecting step 0.
- `steps[-1]` at `:250` relies on the open assignment always belonging to the last step.
- Both need a comment explaining *why* they are safe.

**Typing strictness**
- There is no `Any`, and no untyped dict crosses the module boundary: `obj` in `:260` and `:296` is local.
- However:
  - `apply(facts, event: object)` reads `event.at`, `event.step` and so on without narrowing (`:192-254`), and `encode` does the same (`:261-262`). Under strict checking these fail, because `_valid` has no `TypeGuard`.
  - All private helpers are unannotated (`:137-182`, `:268-288`).
  - `decode`'s return type is wider than it needs to be: `Rejection` (`:291`) where only `Literal[Rejection.malformed]` is possible.
  - `kind: str` (`:333`, `:345`) is a closed vocabulary typed as a bare `str`.

**Underscore-aliased imports** (`:3-7`)
- These keep the namespace private, but they make every decorator `_dataclass(frozen=True)` and every call (`_replace`, `_json`) noisy.
- The idiomatic way to state the public contract is plain imports plus `__all__`.

**Exceptions used as values**
- `IntegrityError` is returned by `verify_internal` and raised by `fold` (`:371-377`, `:402`). The brief requires this dual role (`brief.md:206,236`).
- `IntegrityError` and `LedgerRejection` are non-frozen dataclasses (`:131`, `:331`), contrary to "records are frozen" (§3). This is probably deliberate, because frozen exception dataclasses break when frameworks assign `__traceback__`. That reasoning is unwritten.
- The JSON hooks signal failure by raising `MalformedEvent` (`:272,278,287`). They are caught only because `MalformedEvent` subclasses `ValueError` (`:127`, `:313`), which is a silent coupling.

**Try scope in `decode`**
- The `try` at `:294-314` also wraps `cls(**obj)` and `encode(event)`.
- `encode` is only reached after `_valid` passes, so any `TypeError` or `ValueError` from it there is a programming bug. That bug would be masked as `Rejection.malformed`. This conflicts with §3: exceptions are for programming errors, so they should surface.

## 5. Ring and dependency conformance

- **Imports:** only `hashlib`, `json`, `dataclasses`, `datetime` and `enum` (`:3-7`), all on the allowlist (`brief.md:262-270`).
- **Purity:** no I/O, wall clock, randomness, logging, environment or provider names in the logic. Time is an input (the `at` fields).
- **Ports:** none, and none are needed.
- **One deviation:** `_EVENTS` (`:46`) is a mutable `dict` at module level. It is never mutated, but §2 says "no mutable module-level state". Replace it with a tuple and a lookup (`types.MappingProxyType` would mean importing `types`, which is not on the allowlist).

**Conformant, apart from that NIT.**

## 6. Test suite

**Strengths**
- Every test maps 1:1 to the brief's L-numbers.
- Payloads are literals (`test_ledger.py:46-71`).
- The digest is rebuilt independently (`:74-89`).
- Expected `Facts` are written out in full as fixtures (`:133-227`), and derived states use `replace` over a named base (`:410-417`, `:449-477`), which reads as specification.
- The helpers carry exactly the brief's denial contract:
  - `assert_rejected` (`:230-236`) checks equality, identity and non-mutation;
  - `assert_fold_rejection` (`:245-250`);
  - `assert_malformed_domain_case` (`:755-761`).

**Weaknesses**
- **Denial tables run as loops inside one test.** Examples: `:277-290`, `:298-307`, `:550-558`, `:603-636`, `:699-716`, `:794-833`. The first failure hides the rest, and the report doesn't name the failing case. Use `pytest.mark.parametrize` with brief-derived ids.
- **`test_l4_immutability` covers four concerns** in one function (`:346-396`): `append` non-mutation, `apply` non-mutation, tuple typing and frozenness.
- **The `G` fixture asserts** (`:109`). It is the only check that `encode` matches payloads 3 and 4, and a failure there shows up as setup errors across every test that uses `G`. Move it into L1.
- **Duplicated derivation.** The "P6[:4] open" facts expression is written twice (`:430-435`, `:597-602`). Make it a fixture.
- **Minor:**
  - `O` (`:747`) will trip ruff E743 once linting is automated; it is a brief-mandated name, so keep it but add `# noqa`.
  - `assert_intact` also returns the log, which the name hides.
  - The module docstring mentions "S1 in L13", which isn't in the brief, with no pointer to where S1 comes from.

**Overall:** readable and faithful to the brief, but not yet granular as a specification.

## 7. Speculative abstraction and indirection

- No ports, factories or registries.
- `_Event` (`:15-18`) is justified: it provides the brief's `type` attribute (`brief.md:60`).
- No artificial fragmentation: every helper is used more than once, except `_reject_number`, which serves two JSON hooks.
- **The problem is the opposite of fragmentation:** under-decomposition in `apply` and `_valid`.

## Findings

### BLOCKING

**B1 — `apply`: LL 50, CC 34, Cog 42, nesting 3 (`ledger.py:185-254`).** It exceeds three maxima by 1.25× to 4×. There is no recorded justification, and a cohesive split exists that follows the brief's own structure (rules 1–4, 5–9, 10–14; effects per event type). Change it to:
```
apply:              reason = _rejection(facts, event); if reason → Rejected; dispatch on type to _start/_assign/_close
_rejection:         _common_rejection (rules 1–4, CC≈8, Cog≈7)
                    then _assignment_rejection (5–9, CC≈7, Cog≈8)
                    or  _outcome_rejection (10–12, CC≈5) → _verdict_rejection (13–14, CC≈7)
_assign / _close:   effects only (CC≈4 / ≈7)
```
- Precedence is preserved, because the rules for each event type are disjoint and the common rules run first.
- Every unit lands within its maxima, so no exception is needed.
- Add the `steps[-1]` invariant comments as part of this change.

**B2 — `_valid`: CC 17, Cog 14 (`ledger.py:158-182`).** Keep `_is_valid` as the one named validation function (§3). Have it check the class, then call `_valid_at(at)` and one per-type field check (`_valid_started`, `_valid_assigned`, `_valid_outcome`). Each lands at CC ≤ 5. Annotate it as `-> TypeGuard[Event]`.

### SHOULD-FIX

1. **`decode`** (`:294-314`). Narrow the `try` to steps 1–4 of the brief (`_parse`, `_build`). Run `_valid` and the canonical `encode` comparison outside it, so bugs in `encode` are not masked. This also brings CC under 8. If it is left unchanged, exception E1 applies.
2. **`verify_internal`.** Extract `_well_shaped(record)` for the brief's `shape` rule (`:366-370`). CC becomes 6. If it is left unchanged, exception E2 applies.
3. **Strict typing.** Introduce the `Event` alias and `TypeGuard`. Annotate the private helpers. Narrow `decode` to `Literal[Rejection.malformed]`. Use `Literal[...]` for `kind`, `role`, `exit_class` and `verdict`.
4. **Contract docstrings** on `apply`, `fold`, `append`, `decode`, `verify_anchored`, `Facts`, `Record` and `Rejection`.
5. **Comment the dual-role exceptions** (`:131`, `:331`): why they are non-frozen and why they are both returned and raised. Also comment the `MalformedEvent`-is-a-`ValueError` coupling (`:127`, `:313`).
6. **Remove the rule duplication from §3:** the integer bound (`:283-285`), the event-class set (`:46,159,291`), and the verdict-recorded predicate (`:243,248`).
7. **Replace the underscore-aliased imports** (`:3-7`) with plain imports plus `__all__`.
8. **Tests:** parametrize the denial tables with ids, split L4, and move the assertion out of the `G` fixture (`test_ledger.py:109`) into L1.

### NIT

- Rename the predicates (`_is_hex_digest`, and so on).
- Name the role and verdict constants.
- Replace the mutable `_EVENTS` dict (`:46`) with a tuple.
- Explain the magic `27` at `:306` with a constant derived from `_TIME_FORMAT`, or a comment.
- Comment why `utcoffset()` is guarded at `:163-167` (a custom `tzinfo` can raise).
- Make "P6[:4] open" a fixture.
- Add `# noqa: E743` for `O`.
- Explain "S1/L13" in the test docstring.

### Named exceptions (approved by this cross-provider reviewer)

| Id | Unit | Metric | Value | Reason | Condition |
|---|---|---|---|---|---|
| E1 | `decode` `ledger.py:291-314` | CC | 12 (max 8) | A linear guard sequence that mirrors the brief's strict-decoding steps (`brief.md:167-178`). Cog is within max (10), nesting is 2, and it has a single untrusted-input boundary. | Lapses if SHOULD-FIX 1 is applied. |
| E2 | `verify_internal` `ledger.py:358-379` | CC | 10 (max 8) | Four of the points come from the `or`s of a single brief rule (`shape`, `brief.md:212`). Cog is within max. | Lapses if SHOULD-FIX 2 is applied. |
| — | `apply`, `_valid` | — | — | **No exception granted.** A domain-aligned decomposition reaches the baseline without fragmenting cohesive logic. | — |

I accept the module length (426 lines) on the cohesion grounds in §2. It does not need an exception.

CRAFTSMANSHIP: DOES NOT MEET BASELINE