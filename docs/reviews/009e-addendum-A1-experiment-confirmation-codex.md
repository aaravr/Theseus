# 009e Addendum A1 remediation experiment — bounded static confirmation (Codex Goldfish)

**Authority:** Z0, 2026-12-29, the reviewer-proposed remediation experiment, Phase 3 (`009e-approval-z0.md`).

**Process:**
- **Phase 1:** a read-only Codex advisory session (evidence `codex-009e-a1x-propose/`, 15,785 tokens, 08:51:24Z–08:52:11Z) proposed exact replacement text for B1, B2, S1 and N1. It modified no files; its inputs were byte-checked afterwards.
- **Phase 2:** the operator evaluated the proposals and applied them mechanically at `80de533`, with one operator addition to B1 and the remediation-record section.
- **Phase 3:** this confirmation, in a fresh read-only Codex session (stdin closed) covering correctness, security and craftsmanship. Commands audited as read-only. 22,615 tokens; 08:53:35Z–08:54:17Z. Evidence `codex-009e-a1x-confirm/` (with an input manifest). The reviewed addendum is byte-identical to `80de533`.

**Independence: this is NOT a blind review.**
- The confirming reviewer was deliberately given the previous findings and the advisory proposals.
- The advisor and the confirmer are the same provider.

Recorded verbatim; the operator did not filter it.

---

# 009e A1 — Independent static confirmation

**CHANGES.** B1 remains incomplete, and the newly added remediation record introduces a numerical contradiction. B2 and N1 are resolved.

This was a fresh, read-only confirmation covering correctness, security and craftsmanship. The previous findings and advisory proposals were deliberately supplied. The advisory and confirmation sessions share the same provider. This was **not a blind review**.

No candidate code or tests were executed. No files were modified.

## BLOCKING

### B1 — The original outer-traversal counterexample still passes E12

**Evidence:** `addendum.md:51–56,63–65,174,185`; `brief-accepted.md:182–187`; Z0 mandate Phase 2.

The advisory proposal adds useful outer-container instrumentation. Counting on entry detects ordinary iteration attempts against the instrumented subclasses, including attempts abandoned before accessing a pair.

However, the original counterexample remains undetected by every mandatory fixture.

**Failure scenario:** An implementation contains the following rejection path.

```python
if type(raw) is not dict:
    if type(raw) in (list, tuple):
        for pair in raw:
            pass
    return ConfigError("raw")
```

- Exact lists and tuples are traversed without invoking any instrumented pair method.
- Instrumented outer subclasses bypass the traversal branch.
- Every required counter remains zero.
- The exact-dict check is the first operation on `raw`.

The implementation violates the production prohibition and can perform work proportional to the size of an unsupported input. Nevertheless, E12 passes.

**Separate assessment of the operator addition:** The residual-limitation disclosure at line 63 is accurate. The added mandatory reviewer check does not close the gap. The counterexample satisfies that check because the exact-dict check occurs first. The prohibited traversal happens afterwards, before rejection.

The operator addition also introduces a mandatory reviewer obligation beyond the advisory replacement. Even treating that obligation as clarification of the existing production rule, it cannot establish Z0's explicit requirement that the **test fail** when the container is touched before rejection.

The closure claims at lines 67, 160 and 174 consequently remain unsupported.

## SHOULD-FIX

### S1 — The remediation record introduces a false upper-bound inequality

**Evidence:** `addendum.md:104,117–119,138,187`.

The revised binary64 explanation at lines 117–118 is mathematically correct. Every permitted microsecond value is divisible by 64 and below \(2^{58}\), throughout which the relevant binary64 spacing is at most 32.

However, the operator's newly added evaluation at line 187 asserts:

\[
C \le 2.52\times10^{17}
\]

The specified maximum is:

\[
252455616000000000
=2.52455616\times10^{17}
>2.52\times10^{17}.
\]

**Failure scenario:** The mandatory E6 maximum fixture at line 138 directly falsifies the recorded inequality by 455,616,000,000,000 microseconds.

The binary64 conclusion remains valid, as does the integer recomputation requirement. The new evaluation record nevertheless contradicts the accepted maximum and contains an unsupported mathematical claim.

## NIT

No additional independent nit identified.

## Four-finding assessment

| Finding | Assessment | Evidence |
|---|---|---|
| B1 — Outer-container consumption | **Incomplete.** Subclass instrumentation improves coverage, but the original exact-container traversal counterexample survives both the fixtures and the operator's additional first-operation check. | `51–56,63–65,185` |
| B2 — Arithmetic gate | **Resolved.** The immediate-operand rule accepts the specified nested integer conversion and flags direct cooldown arithmetic. Existing independent review covers aliases outside the gate's model. | `122–135` |
| S1 — Binary64 precision | **Partially resolved.** The normative explanation and integer recomputation rule are correct. The new evaluation record introduces a false inequality. | `104,117–119,138,187` |
| N1 — Ledger classification | **Resolved.** The ordered predicates agree with `_close`. An assignment at or above `next_assignment` is unknown. An earlier assignment without a matching open assignment is stale. | `72–77,164`; `components/ledger.py:318–322` |

## Regression and scope assessment

| Area | Assessment |
|---|---|
| Correctness | The cooldown bound, integer digest calculation, E6 maximum fixture and ledger classification remain consistent apart from the line 187 inequality. |
| Security | B1 remains an acceptance-evidence gap at the FP-001 configuration boundary. The production prohibition itself is sound. |
| Craftsmanship | Rule 4 is materially simpler and avoids an unnecessary arithmetic analyser. The operator's additional B1 reviewer obligation does not establish the required property. |
| Test inventory | E1–E12 remains consistent. The revised E8 synthetic cases preserve the legitimate digest expression. |
| Component contracts | No further conflict identified with the pinned ledger, policy, routing or coordinator contracts. |
| Architecture | No new port, production file, domain abstraction or separate AST gate was introduced. |
| Independence | The remediation record accurately discloses same-provider exposure and the operator's intervention. |

**Disposition:** Stop and escalate to Z0 under Phase 3. No further repair, implementation or executable verification is authorised by this confirmation.

VERDICT: CHANGES