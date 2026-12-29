# 009e Addendum A1, owner-directed B1/S1 resolution — bounded static confirmation (Codex Goldfish)

**Authority:** Z0, 2026-12-29 (B1/S1 decision; `009e-approval-z0.md`). One fresh confirmation; no further repair is authorised.

**Session:** a fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) covering correctness, security and craftsmanship. Its inputs:
- the Z0 decision, verbatim;
- the addendum at `aea8413` and at `80de533`;
- the previous confirmation (CHANGES);
- the accepted brief at `df40fd1`;
- the four components, sha256-matched to their pinned revisions;
- FP-001 and the baseline.

**Exposure:** not blind. The reviewer was given the previous findings.

**Run details:** commands audited as read-only. 19,967 tokens; 2026-12-29T08:59:35Z–09:00:17Z. Evidence `codex-009e-a1z-confirm/`, with an input manifest. The reviewed addendum is byte-identical to `aea8413`.

Recorded verbatim; the operator did not filter it.

---

# 009e A1 — Independent static confirmation

**CHANGES.** The mandatory B1 structural requirement is correctly specified. One assurance claim still exceeds what E12 establishes. S1 is resolved.

This was a fresh, read-only, non-blind static review covering correctness, security and craftsmanship. I compared both addendum versions and examined the supplied decision, prior findings, accepted brief, component contracts and baselines. No candidate code or tests were executed. No files were modified.

## BLOCKING

None.

## SHOULD-FIX

### S1 — E12 overstates consumption detection for instrumented subclasses

**Evidence:** `addendum.md:62,64,198`.

The accepted limitation concerning exact built-in lists and tuples is correctly disclosed. However, the revised text separately claims that, for instrumented inputs, rejection after consumption fails the test.

The specified subclass instrumentation does not establish that universal claim.

**Failure scenario:** An implementation takes this rejection path when given an instrumented list subclass:

```python
if type(raw) is not dict:
    if isinstance(raw, list):
        for pair in list.__iter__(raw):
            pass
    return ConfigError("raw")
```

Calling the built-in base implementation directly bypasses the subclass's `__iter__` override. Traversing without unpacking leaves the instrumented pair methods untouched. The required counters can therefore remain zero despite traversal of the instrumented outer container.

The mandatory independent source review correctly prohibits and would identify this implementation. The defect is confined to the description of what the black-box tests establish.

This finding does **not** reopen Z0's accepted limitation for exact built-in iteration or require additional instrumentation.

## NIT

### N1 — Duplicate acceptance-status condition

**Evidence:** `addendum.md:14`.

The status paragraph states twice that acceptance requires a fresh GO confirmation.

**Failure scenario:** A subsequent status update changes one occurrence while leaving the other stale, creating contradictory acceptance instructions. The present statements agree, so there is no current substantive ambiguity.

## B1 and S1 assessment

| Finding | Assessment | Evidence |
|---|---|---|
| B1 — Outer-container rejection | **Structural resolution confirmed.** All four mandatory requirements are present. Existing fixtures are retained. The exact-built-in limitation and independent review obligation cover the original counterexample. The separate instrumented-input assurance overclaim remains. | `51–55,62–64,198,201` |
| S1 — Numerical precision | **Resolved.** The exact maximum is 252,455,616,000,000,000 microseconds. Rounded approximations are removed. Binary64 reasoning and integer digest requirements remain correct. | `87–95,102–103,108–118,137,186,199` |

## Regression and scope assessment

| Area | Assessment |
|---|---|
| Correctness | The cooldown maximum, exact day count, historical bound and E6 fixture agree. |
| Security | The production prohibition remains mandatory. Independent source review explicitly covers intervening rejection-path operations. |
| Craftsmanship | No new tracing, AST gates or instrumentation frameworks. The assurance overclaim and duplicated status sentence remain. |
| Test inventory | Existing E1–E12 coverage is preserved. |
| Component contracts | No consequential conflict identified with ledger, policy, routing or coordinator. |
| Scope | The diff is confined to B1, S1 and associated status and evidence updates. |
| Owner classification | Correctly recorded as an assurance-strategy clarification, without a security waiver or containment exception. |

The binary64 argument is sound. Every permitted microsecond value is divisible by 64 and below \(2^{58}\), where spacing is at most 32. Exact numeric representation does not guarantee identical serialisation. The mandatory integer recomputation rule preserves that distinction.

**Disposition:** Stop under Z0's CHANGES instruction. No further repair, implementation or executable verification is authorised by this confirmation.

VERDICT: CHANGES