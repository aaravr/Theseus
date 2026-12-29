# 009e deferred obligations (non-blocking findings from code review round 1)

**Authority:** Z0, 2026-12-29 (`docs/reviews/009e-approval-z0.md`, § security remediation, item 2). The craftsmanship findings and the nits are **deferred**. Each one is tracked here individually, with its source location and the reason it is deferred.

**Source:** the round-1 reviews of `b90b049` (production code) and `18370d7` (tests):
- `docs/reviews/009e-code-round1-claude-correctness.md`
- `docs/reviews/009e-code-round1-claude-security.md`
- `docs/reviews/009e-code-round1-claude-craftsmanship.md`

The findings below are paraphrased; those files hold the verbatim text. Line numbers refer to `b90b049` and `18370d7`.

**In R1 scope, so not deferred:**
- security S1 and correctness NIT-2, which describe the same defect;
- security S2.

Both go to `009e-remediation-R1-security.md`.

**General rationale for deferral:**
- Each item is non-blocking in its original review.
- None of them changes behaviour for a conforming adapter.
- Z0 directed that the remediation scope must not expand silently.
- An obligation is closed only by a later authorised change that is independently reviewed, or by an explicit owner disposition.

## Should-fix (craftsmanship)

| ID | Finding | Location | Why deferred | Status |
|---|---|---|---|---|
| DO-01 | **Craftsmanship S1:** narrowing with `type(x) is C` is not understood by static type checkers on the negative branch unless `C` is `@final`. | `cycle.py:121, 142, 146, 176, 223, 235, 332, 335, 341, 346`; `config.py:70, 80–85, 115` | Only static typing precision is affected; runtime behaviour is not. The reviewer could not confirm it without running a type checker, and running one is not authorised before 0A.R. Fixing it touches result classes across the files. | Open; for 0A.R typing evidence |
| DO-02 | **Craftsmanship S2:** `_State` is a positional 3-tuple. | `cycle.py:96`; positional reads at `:223, 332, 335, 342–343` | It is readable as it stands. A refactor would touch every call path and needs its own review. R1 adds no positional read. | Open |
| DO-03 | **Craftsmanship S3:** `StartReason` is a `Literal` while `HaltReason` is an `Enum`. | `cycle.py:42–45` vs `:56–64` | Runtime impact assessed (below): none. A vocabulary-style inconsistency only. | Open, not material |
| DO-04 | **Craftsmanship S4:** `_policy_error` has no direct test. | `config.py:88–98`, reached from `:119` | Indirect coverage assessed (below): none, but the output is fail-closed and correct for the pinned policy. | Open, not material; for 0A.R test addition |

### DO-03: can the string-versus-enum mismatch affect runtime behaviour?

**No.** This was established by static reading and an AST listing of `cycle.py` at `b90b049`. Nothing was executed.
- **`Literal` has no runtime effect.** `StartReason` is a typing alias, erased at runtime. `StartHalted.reason` holds a plain `str`.
- **Every construction site uses a listed literal.** `cycle.py` constructs `StartHalted` at exactly six sites. Each passes a string constant, and the six constants are exactly the six `Literal` members:
  - `:209` `not_empty`
  - `:212` `config_invalid`
  - `:215` `invalid_clock`
  - `:221` `store_conflict`
  - `:222` `ledger_rejected`
  - `:233` `busy`

  No reason is computed or derived from input.
- **There is no cross-family comparison.** The only place one vocabulary feeds the other is `cycle.py:220–222`. It compares `stored.reason is HaltReason.store_conflict`, which is an `Enum`-to-`Enum` identity test, and maps the result to a literal `StartReason`. Since `_persist` returns only `store_conflict` or `ledger_rejected`, the mapping is total.
- **Converting would not change behaviour either.** With a `str`-based `Enum`, results would still compare equal to the bare strings the tests use (round-1 craftsmanship S3). Neither form validates a value at construction.
- **The residual risk is a future typo** in a new `StartHalted("…")` site, which only a type checker would catch. That is a maintainability concern, not a correctness or security one. **Not escalated.**

### DO-04: is `_policy_error` covered indirectly by existing acceptance criteria?

**No.** The behaviour is still correct and fail-closed.
- **No test or criterion exercises it.**
  - `_policy_error` runs only when `PolicyConfig(attempt, failover)` refuses (`config.py:117–119`). That happens only for exact `int`s outside 1–100, because `_numbers` has already rejected non-`int`, `bool` and `int`-subclass bounds (`config.py:45–48`).
  - None of E1–E12 supplies an out-of-range bound. The E6 and E12 (i) bound tests use `bool` and `int` subclasses (`test_cycle.py:1720–1725`), which `_numbers` rejects first.
  - The brief's general rule "any failure gives `ConfigError(field)`" is therefore not exercised for this branch.
- **The output is correct for the pinned policy.** Policy `6f4668e` checks both bounds against the same 1–100 domain (`policy.py:55–71`). If `attempt` is out of range, `PolicyConfig(attempt, attempt)` raises and the field is `attempt_bound`. Otherwise `attempt` is valid, so the refusal must come from `failover`, and the field is `failover_bound`.
- **The behaviour is fail-closed.** Every path returns a `ConfigError`, so a misattribution can only mislabel the field of a rejected configuration. It can never accept an invalid one. Both the load-time and use-time checks still refuse.
- **The residual risk** (round-1 craftsmanship S4) is that a future change to policy domains could make the label wrong unnoticed. Policy is a pinned, accepted component, so such a change would need its own increment. **Not escalated.**
- **Recommended for 0A.R:** add literal tests `attempt_bound=0 → ConfigError("attempt_bound")` and `failover_bound=101 → ConfigError("failover_bound")` (correctness NIT-3).

## Nits

| ID | Finding | Location | Why deferred |
|---|---|---|---|
| DO-05 | Correctness NIT-1: the merge path for a malformed suffix is untested | `cycle.py:291–293, 298` | E5 does not require it; the behaviour matches the brief |
| DO-06 | Correctness NIT-3: `test_e6_missing_or_extra_key_is_refused` checks only the type; no test of a policy range failure | `test_cycle.py:543–547`; `config.py:88–98` | Test precision only; see DO-04 |
| DO-07 | Security N1: the runner result is not type-checked | `cycle.py:378–381` | Fail-closed in practice (`AttributeError`, ledger validation). The brief does not name it as a boundary. Outside Z0's R1 scope (S1 and S2) |
| DO-08 | Security N2: `assert_unread` is trivially true for a plain list | `test_cycle.py:667–670`, used at `:700, :1432` | Naming and precision only; E11 does not require it |
| DO-09 | Security N3: the fake's test hooks are public | `fakes.py:108–114` | Needed by E9 (g) and E11; adapter ring only; never part of a production adapter |
| DO-10 | Craftsmanship N1: `load_config`'s if/else layout; the key check lacks a "why" comment | `config.py:76–79, 58` | A1.3 is satisfied; layout only |
| DO-11 | Craftsmanship N2: `build` sits at the cyclomatic maximum of 8; `CoordinatorConfig` is inside the `roster` `try` | `config.py:101–124` | At the maximum but not above it; the mislabelled arm is unreachable |
| DO-12 | Craftsmanship N3: `recovered` is threaded through `_dispatch` and `_complete`; the run step is hidden from `run_once` | `cycle.py:350–385` | Structure only |
| DO-13 | Craftsmanship N4: `_valid_now` lacks a note tying it to `routing.py:155–160`; `("quota", "auth")` is unnamed | `cycle.py:179, 265` | Documentation only |
| DO-14 | Craftsmanship N5: the name `_check_binding` understates that it also builds the config | `cycle.py:168` | Naming only |
| DO-15 | Craftsmanship N6: `ports.py` has a redundant `pass` and missing docstrings | `ports.py:30`; `Busy`, `Released`, `NotHeld`, `Clock` | Tidiness only |
| DO-16 | Craftsmanship N7: the fake's scripted-read sentinel is unexplained; leases are compared by identity | `fakes.py:36, 56–58, 81, 94, 101` | Comment only. Identity comparison is stricter, which security round 1 noted as a strength |
| DO-17 | Craftsmanship N8: test readability (bundled tests; `assert_released` checks the last result) | `test_cycle.py:189–192, 451–473, 498–515, 543–547` | Test readability only |

**Count:** 4 should-fix items (DO-01 to DO-04) and 13 nit entries (DO-05 to DO-17).
- Round 1 reported 14 nits: correctness 3, security 3 and craftsmanship 8.
- Correctness NIT-2 is handled in R1, which leaves the 13 nits tracked here.
