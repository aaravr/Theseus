# 009e Addendum A1 repair 1 — bounded static confirmation (Codex Goldfish)

Authority: Z0, 2026-12-29 (repair; `009e-approval-z0.md`, § Addendum A1 repair). This is one fresh confirmation, and no further repair is authorised. Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed), covering correctness, security and craftsmanship in one pass, over a scratch input folder:
- both Z0 mandates verbatim;
- the repaired addendum at `94aecb5` and the previous version at `18dcc23`;
- the previous confirmation (CHANGES);
- the accepted brief at `df40fd1` (byte-checked with `cmp`);
- the round-3 reviews and the approval record;
- the four components, each sha256-matched to its pinned revision;
- FP-001 and the baseline.

**Exposure:** the reviewer was deliberately given the previous confirmation's findings and the round-3 reviews.

Commands run (audited): read-only only. Tokens: 39,566. Run 2026-12-29T08:43:19Z–08:44:22Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-a1r1-confirm/` (with an input manifest). Recorded verbatim; the operator did not filter it.

---

# 009e Addendum A1 Repair 1 — Independent static confirmation

**CHANGES.** The cooldown bound and runtime scenarios are sound. Two acceptance-criteria defects remain, and the revised JSON precision explanation contains a mathematical error.

Read-only review covering correctness, security and craftsmanship. Prior findings were deliberately supplied. No candidate code or tests were executed. No repairs were made.

## BLOCKING

### B1 — E12 still permits undetected traversal of unsupported outer inputs

**Evidence:** `addendum.md:49–54,61–65,172`; `brief-accepted.md:182–187`.

E12(e) and (f) instrument the pair objects inside exact lists and tuples. They detect unpacking those pairs, including through `dict(raw)`, but do not detect iteration over the outer container itself.

**Failure scenario:** An implementation performs the following before rejecting unsupported inputs.

```python
if type(raw) in (list, tuple):
    for pair in raw:
        pass
    return ConfigError("raw")
```

Every instrumented pair counter remains zero. The implementation traverses the entire unsupported input and satisfies the specified assertions. An arbitrarily large list consequently incurs work before rejection.

The production prohibition is correct. The mandatory acceptance evidence does not establish the owner's requirement to detect attempted consumption, including iteration. Exact built-in containers cannot directly instrument their own iteration. That limitation also needs explicit treatment in the verification criteria.

### B2 — E8 rule 4 rejects the brief's specified digest expression

**Evidence:** `addendum.md:102,121–125,129–131`; `brief-accepted.md:217`.

The accepted digest calculation is:

```python
(days * 86400 + seconds) * 1_000_000 + microseconds
```

Rule 4 permits integer constants, designated attributes and products of those as operands of addition or subtraction. It does not permit a product containing an addition as a factor.

**Failure scenario:** An implementation writes the specified formula directly using the duration's attributes. The outer addition's left operand is a multiplication whose left factor is itself an addition. That factor is outside the permitted grammar. A literal implementation of E8 therefore reports a finding against the intended production calculation.

This conflicts with the requirement for a deterministic gate that accepts the specified production code. Rule 4 also leaves implementers to decide whether nested sums are implicitly permitted.

## SHOULD-FIX

### S1 — The binary64 precision warning is incorrect for this particular numeric domain

**Evidence:** `addendum.md:102,107–117,177`.

The general distinction between exact integer representation and cross-language numeric precision is appropriate. The claim that binary64 may round the permitted cooldown microsecond values because they exceed \(2^{53}\) is incorrect.

Every permitted value satisfies

\[
C=n\times1{,}000{,}000=n\times2^6\times15{,}625.
\]

Every such value is divisible by 64. The maximum is below \(2^{58}\), where the largest binary64 spacing encountered is 32. Consequently **every permitted \(C\) is exactly representable in binary64**.

**Failure scenario:** A consumer parses the maximum value `252455616000000000` using correctly rounded binary64 conversion. It obtains the exact integer, contrary to the suggested domain-specific precision hazard. A reviewer could incorrectly attribute a digest discrepancy to numeric rounding when the actual cause was serialization formatting.

Identical JSON bytes across serializers remain unguaranteed. The exact-integer digest rule is sound.

## NIT

### N1 — The consistency table incorrectly groups two ledger rejection reasons

**Evidence:** `addendum.md:72,162`; `components/ledger.py:318–322`.

The table says `stale_outcome` and `unknown_assignment` apply only to a log containing the closing outcome.

**Failure scenario:** An outcome names an assignment whose number equals `facts.next_assignment`. The ledger returns `unknown_assignment` even though that assignment has never existed and has no closing outcome.

The principal idempotency guarantee remains correct. The reconciliation table overstates the ledger predicate.

## Repair mandate assessment

| Previous finding | Assessment |
|---|---|
| B1 — Outer input consumption | **Incomplete.** The production rule is explicit, but the outer-container traversal counterexample remains. |
| B2 — Release failure | Resolved for the specified valid-lease failure fixture. Production expiry and manual fake expiry are distinguished. |
| S1 — Committed closure | Resolved. Stale submissions are explicitly permitted and fenced. |
| S2 — Static arithmetic gate | **Incomplete.** Review and future executable criteria are explicit, and the gate's limitations are acknowledged. Rule 4 introduces a false positive. |
| N1 — File inventory | Resolved. The upper-bound constant and E1–E12 inventory agree. |
| N2 — JSON precision | **Partially resolved.** The interoperability qualification is present, but the domain-specific binary64 explanation is incorrect. |

## Other confirmation results

| Area | Assessment |
|---|---|
| E11 store reads | Reachable through both public operations. The distinct `Record` subclass outcomes agree with startup ordering and ledger integrity validation. |
| E12 roster and snapshot | The applicable container, element-subclass and mutation cases are present. |
| E9(g) | Reachable with a scripted runner exception and a release fault before invalidation. `Busy`, manual expiry and a greater successor epoch are consistent with the fake contract. |
| Cooldown bound | Preserved at **252,455,616,000 seconds**. The largest valid elapsed interval is one microsecond shorter. |
| Conversion and digest | The maximum safely converts to `timedelta`. Its microsecond encoding fits signed int64. |
| Routing | `routing.py:206–208,215–252` uses elapsed-time subtraction and duration comparison safely at the maximum instant. |
| E6(m) | Consistent with the shared failover bound of two. `quota` charges one failover, leaves the coder step incomplete, and excludes `alpha` at zero elapsed time. `beta` is eligible. Ledger timestamp equality is permitted. |
| Architecture and scope | No new port, component change or unrelated architectural reopening identified. |

**Disposition:** Stop and escalate to Z0 under the repair mandate. No further repair, implementation or executable verification is authorised by this confirmation.

VERDICT: CHANGES