# 009c brief review — Craftsmanship, round 1 (Claude Goldfish)

Fresh headless Claude session (Read/Grep/Glob only, plan mode, no session persistence, JSON output) in a scratch folder holding only the brief at 45eff93, the original 009 brief, ledger brief and ledger.py, ledger obligations, the 009b brief, the baseline (d13eabe) and OPERATING.md. Run in parallel with the other dimension, 2026-12-28T22:36:42Z–22:40:11Z. Cost $0.54; duration 98 s; output tokens 9,135. Codex authoring session: 35,051 tokens, 1 min 33 s, four read commands. Evidence: `~/theseus-evidence/codex-logs/goldfish-009c-brief-r1/`, `codex-009c-author/`. Recorded verbatim; the operator did not filter it.

---

# 009c brief, round 1: craftsmanship review (Claude, fresh session, static only)

**Scope:** I read `brief.md` against baseline §§1–5, and checked it for consistency with 009b, the original 009 brief §§1, 2 and 4, the ledger obligations (L5, M1, L1) and OPERATING.md. Nothing was executed.

## Summary

The design fits the baseline:
- It is a single domain module with a pure standard-library allowlist (`brief.md:33`) and no import of the ledger or the policy (`:35`).
- It exposes one total function, `choose` (`:67–76`), with a closed set of frozen result records (`:82–84`).
- Configuration is frozen and validated at the edge (`:44–47`).
- Expected failures come back as typed `Rejected` values. Only `RoutingConfig` raises (`:44`, `:78`).
- It forbids ports, registries, clock abstractions and event frameworks (`:122`).
- It requires one definition each for identity validity and active cooldown (`:122`, `:42`, `:108`).

The public API has 11 names: `choose`, `Role`, `RoutingConfig`, three events, `Chosen`, `Wait`, `WaitReason`, `Rejected` and `RejectReason`. That is small and readable. The standard risk class (`:32`) matches baseline §8 and the reason the brief gives is accurate. The process text is proportionate and follows the 009b pattern.

**Can it be decomposed within §5?** Yes. A natural split is:
- `_valid_id`
- `_valid_instant`
- `_active(start, t, cooldown)`
- coder validation
- a per-entry check
- a replay loop holding local cooldown and quarantine state
- `_select`

Each of these can stay within CC 8, cognitive complexity 10 and nesting depth 3. The module should come to roughly 150–200 lines.

## BLOCKING

None.

## SHOULD-FIX

**S1. The exact-tuple rule for `coders` and `history` is only a precondition, not a check. The M1 failure can happen again, this time against reviewer independence.**
- **Evidence:** `brief.md:78` says `choose` is total only "for … exact tuple containers". The roster, by contrast, gets an exact-tuple check (`:46`, R8 at `:139`).
- **Why it matters:** `coders` is used twice: once when validating in tuple order (`:88`), then again for membership during selection (`:115`). The ledger obligations (`ledger-obligations.md:47–53`) rate exactly this two-pass pattern on a container that isn't an exact tuple as material.
- **Failure scenario:** A careless adapter calls `choose(Role.reviewer, (p for p in facts.coders), …)`.
  1. Validation consumes the generator and finds every coder valid.
  2. The `p not in coders` test then runs against an exhausted iterator.
  3. `codex` is returned as reviewer of an increment it coded.

  A hostile `tuple` subclass can do the same by overriding `__iter__` or `__contains__`. In both cases routing fails open on the one invariant it exists to enforce.
- **Baseline:** §3 says an illegal state should be made unrepresentable where that is cheap, or else rejected by one named validation function with a typed result. Here the check is cheap.
- **Fix (minimal):** Require `type(coders) is tuple` and `type(history) is tuple`, and reject anything else with a typed result. For example, add a `RejectReason` member `invalid_container` with `index=None`, checked right after `now`. Add one denial row each to R8/R10, covering a generator, a `list` and a `tuple` subclass. Alternatively, require selection to use only the snapshot taken during validation. Either way, state it in the brief so the code reviewer can check it.

## NIT

**N1. Feasibility hint for the per-entry check (`:90–100`).** There are seven ordered reasons per entry. Put in one function, together with the exact-`str` `by` test and the boolean operators of the identity and instant predicates, they would reach about CC 9–11, which is over the maximum. A sentence such as "checks common to all three event classes in one helper, class-specific checks (`unauthorised`, `stale_return`) in another" would prevent both an exception request and over-splitting into one function per reason. (009b's brief gave similar guidance at `009b-brief.md:144`.)

**N2. `choose` has five parameters (`:68–74`).** That is the §5 maximum and above the 3–4 target. Five is justified here: every input is a separate, explicit dependency under §2, and bundling them would add a wrapper that makes no decision. The code reviewer must still cite it under `:125`. Stating "five parameters, at the maximum, accepted" in the brief would save a round-trip.

**N3. `WaitReason` has a single member (`:83`).** This is mildly speculative. It is defensible because it mirrors 009b's result shape for the later application use case, but the brief could say so in one clause, so that a reviewer doesn't flag it under YAGNI.

**N4. Public names clash with 009b.** `Role`, `Wait`, `WaitReason`, `Rejected` and `RejectReason` all have the same names in 009b. This is forced by the no-mutual-import rule (`:35`), and the conversion by value at `:40` handles it. One sentence saying the application layer imports both modules qualified would document the intent.

**N5. `Quarantined.by == "z0"` (`:99`) is a string-equality check, not authentication.** `:61` already gives authentication of controls to the caller. The check comes from the source scope (`009-original-brief.md:64`, `:127`), so keep it, but describe it as a schema check, so nobody reads it as an assurance claim.

**N6. The code-review budget is not stated (`:153`).** "Within Z0's approved budget" gives no number. 009b stated "At most two rounds, with one repair" (`009b-brief.md:187`). Baseline §6 requires bounded budgets, so the brief or the approval record should give the actual bound.

**N7. The public surface is not listed explicitly.** One line such as "the public names are exactly those above; helpers are `_`-prefixed" would make R11 and the code review's API check mechanical.

## Dimension checks

| Baseline | Result |
|---|---|
| §1 Domain ring purity | Met (`:32–36`). `re` with ASCII class ranges and no `LOCALE` flag is pure. No provider names appear in logic (`:49`). |
| §2 Explicit dependencies | Met. Time, configuration and history are all inputs (`:26`, `:63`). There is no mutable module state (`:122`). |
| §3 Typing and value objects | Met, apart from S1. Records are frozen dataclasses (`:40`), vocabularies are enums, results are typed and there is no `Any`. `tuple[object, ...]` with exact-class dispatch matches the accepted 009b precedent. |
| §4 Balance | Met. There is no port or framework, and each rule is defined once. The test literals are clear. |
| §5 Limits | Feasible (see N1, N2). Measurement and exception handling are stated correctly (`:124–125`). |
| §6 Risk class | Standard, which is coherent. I see no reason to raise it. |

S1 should be fixed in the one remaining round. It does not block, because the brief does state the exact-tuple contract, and strict typing at the application edge catches the generator case.

VERDICT: GO
