# 009c brief review — Correctness, round 1 (Claude Goldfish)

Fresh headless Claude session (Read/Grep/Glob only, plan mode, no session persistence, JSON output) in a scratch folder holding only the brief at 45eff93, the original 009 brief, ledger brief and ledger.py, ledger obligations, the 009b brief, the baseline (d13eabe) and OPERATING.md. Run in parallel with the other dimension, 2026-12-28T22:36:42Z–22:40:11Z. Cost $0.76; duration 204 s; output tokens 20,153. Codex authoring session: 35,051 tokens, 1 min 33 s, four read commands. Evidence: `~/theseus-evidence/codex-logs/goldfish-009c-brief-r1/`, `codex-009c-author/`. Recorded verbatim; the operator did not filter it.

---

# 009c brief review: correctness and readiness, round 1 (Claude, cross-provider)

This is a static read-only review. I ran nothing. I read `brief.md` against `009-original-brief.md` §§1, 2 and 4, `ledger.py`, `ledger-obligations.md`, `009b-brief.md`, `craftsmanship-baseline.md` and `OPERATING.md`.

## Summary

The routing rules are complete and they match the original §4:

- **Eligibility:** a provider is eligible when it is on the roster (rejection otherwise), isn't quarantined and has no active cooldown (`brief.md:112`).
- **Cooldown expiry is inclusive:** a cooldown is active while `now - s < cooldown` (`:108`). That is the same rule as the original's `out_until <= now` → eligible (`009-original:134`). The same predicate decides whether a return is stale, which matches the original's "not out" (`009-original:116`).
- **Quarantine is permanent** and a return doesn't lift it (`:106`).
- **Coder/reviewer separation covers every coder ever assigned.** The brief binds to `Facts.coders` (`:51`). `ledger.py:220–222` adds the provider to `coders` at `Assigned`, so open and failed coder assignments are included, as the brief claims.
- **Waits and rejections are typed** (`:80–100`).

Time handling is sound:

- Every instant must have `type is datetime` and `tzinfo is timezone.utc` before any arithmetic (`:63`). That closes the L1 hostile-`tzinfo` path locally.
- `future_event` gives `s ≤ now`, and `time_regression` gives `s ≤ return.at`. So every elapsed-time subtraction is non-negative and can't overflow. R3 checks this at the maximum datetime.
- Outcome instants come in as caller-supplied `CooldownStarted`. The brief explicitly forbids substituting `Facts.last_at` (`:61`).

L5 is resolved precisely (`:42`): the identifier must be an exact `str`, fully match an ASCII pattern, and is compared by exact equality with no folding. The same predicate applies to roster, coders and events, and R8 covers the obvious bypasses: `$`/newline, case, Cyrillic look-alike, `str` subclass.

The brief stays independent of 009b and of the unresolved ledger defects. It has no ledger or policy import (`:35`, R11), it calls no ledger function, and it says "Neither M1 nor L1 is a dependency" (`:61`).

I found no blocking defect. The findings below tighten the tests so they catch more plausible wrong implementations, and close two gaps in readiness.

## BLOCKING

None.

## SHOULD-FIX

**S1. The check order within one history entry is specified but never tested.**
- `brief.md:88–100` says the reasons are "listed in check order within each input", and the exact `(reason, index)` is part of the expected result.
- Every R5–R10 denial puts exactly one defect in each entry. R10 pins the order *across* inputs only.
- **Failure scenario:** an implementation checks `stale_return` before `future_event`. Then `ProviderReturned("codex", T+2h)` with `now=T` returns `stale_return,0` instead of `future_event,0`. Similarly, an implementation that checks `by` first returns `unauthorised,0` for `Quarantined("Codex", T, "other")` instead of `invalid_provider,0`. Both pass R1–R11.
- **Fix:** add these two doubly-invalid literals to R9 or R10 with the expected results above.

**S2. The scope of a return and per-class validation are untested.**
- `:105` says a return "clears only that provider's active cooldown", and `:100` says staleness is per provider.
- R10's "stale return for a different provider" comes after a quarantine with no cooldown anywhere. So an implementation that accepts a return whenever *any* cooldown is active still gets `stale_return,1`.
- No test returns one provider while another is cooling.
- **Failure scenarios:**
  - An implementation that clears all cooldowns on any valid return turns this history into `codex` instead of `gemini`: Codex start at `T`, Gemini start at `T`, Gemini return at `T`, coder at `T`.
  - An implementation that ignores the provider when checking staleness accepts this history instead of returning `stale_return,1`: Codex start at `T`, Gemini return at `T`.
  - R8 also leaves the event class unspecified. An implementation that checks `invalid_provider` only on `CooldownStarted` would answer `stale_return,0` for `ProviderReturned("other", T)` and accept `Quarantined("other", T, "z0")`.
- **Fix:** add the two return literals above. Require R8's `invalid_provider` and R9's `invalid_time` cases for each of the three classes.

**S3. Inputs outside the preconditions can fail open on reviewer independence.**
- `:78` limits totality to "a routing `Role` … exact tuple containers", but the brief doesn't say what happens otherwise. `:40` leaves role conversion to the caller.
- **Failure scenario:** an implementation writes `if role is Role.reviewer: … else: <coder scan>`. A caller then passes `"reviewer"` (the ledger's string) without converting it, and gets back the first eligible provider, possibly a former coder. That is a self-review.
- The same applies to a `tuple` subclass for `coders` that overrides `__contains__`. This is the same exact-type gap the ledger review rated material for M1 (`ledger-obligations.md:51`).
- `RoutingConfig` already enforces exact `tuple` (`:46`), so `choose` is the odd one out.
- **Fix:** require `type(role) is Role`, `type(coders) is tuple` and `type(history) is tuple`, raising `TypeError` as a programming error per baseline §3. Add one denial test each: string role, `list`, `tuple` subclass.

**S4. The review and repair budget is not stated, so readiness is ambiguous.**
- `:153` says "Review rounds and repairs stay within Z0's approved budget". Neither the brief nor the code-review rules (`:155`) state that budget.
- 009b stated it inline: "At most two rounds, with one repair. A second CHANGES escalates to Z0" (`009b-brief.md:187`).
- **Failure scenario:** after a code-review CHANGES, the operator can't tell from the review materials (`:157`) whether a repair is authorised or the brief must escalate.
- **Fix:** state the brief budget (two rounds, this being round 1) and the code-review budget, plus the escalation rule. Alternatively, require the approval record to quote them.

## NIT

**N1. Some expectations aren't literal.** This conflicts with "Assert exact result records" (`:128`).
- R1's "No absent provider is selected" (`:132`) names no input or result.
- R2's "failed first coder and a later successful coder" (`:133`) can't be expressed: a `coders` tuple carries no outcome. It reduces to `("codex","gemini")`.
- R9's "Equal history times and `now` are accepted" (`:140`) needs a named history and result, for example Codex start then return at `T`, `now=T` → `codex`.
- R7's "at any later instant" (`:138`) should be pinned at or after `T+h`, so the test catches an implementation that treats quarantine as a cooldown on its own. R6 already catches that indirectly.

**N2. `:61` overstates the limits of `Facts`.** "Routing cannot establish these from `Facts`" is true for instants and ordering. It isn't fully true for completeness, because `Facts.outcomes` carries each outcome's provider and `exit_class`, so the count of `quota`/`auth` per provider could be cross-checked.
- I'm not asking for that check.
- Suggested wording: "cannot establish instants or interleaving".
- Separately: until the ledger's R1 fix lands, the completeness of `coders` (which the caller owns) needs the caller to pass an exact tuple to `fold`. Under M1, `fold(iter(log))` returns `EMPTY`, so `coders=()`. One sentence in Out of scope would make this caller obligation visible without making 009c depend on M1.

**N3. R9's "custom zero-offset `tzinfo`" (`:140`) is ambiguous.**
- In CPython, `timezone(timedelta(0))` *is* the `timezone.utc` singleton, so it passes. `timezone(timedelta(0), "UTC")` doesn't.
- Name the intended fixture, a `tzinfo` subclass or the named instance, so the test author doesn't pick one that passes.

## Assessment

The specification is complete, unambiguous and total for the domain it states. It handles time without a wall clock or per-outcome ledger times. It resolves L5 and stays independent of 009b, M1 and L1. Done-when (`:159–165`) is consistent with static-only acceptance and the standing rules. The no-self-review rule is stated for code review (`:155`).

The SHOULD-FIX items strengthen the tests and close two readiness gaps. None makes the specified behaviour incorrect.

VERDICT: GO
