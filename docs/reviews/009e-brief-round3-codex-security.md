# 009e brief review round 3 (owner-authorised extension) — Security (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the repaired brief at `df40fd1`, the repair diff from `5785b60`, the round-2 findings verbatim, the approval record including the extension, the 009d brief, the four pinned components, the integration record, FP-001 and the baseline. **Exposure:** the reviewer was deliberately given the round-2 findings in order to judge whether they were resolved. It was not blind to the earlier findings, and had no other prior context. Commands run (audited): read-only only. Tokens: 28,178. Run 2026-12-29T00:37:48Z�2026-12-29T00:39:04Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r3/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Security, round 3

**GO.** All five authorised repairs resolve their underlying security concerns. I found no new blocking security defect.

Independent, read-only static review. I was deliberately exposed to the three round-2 reviews and the owner’s extension directions. No code or tests were executed.

## 1. Extension findings

| Extension item | Status | Evidence |
|---|---|---|
| 1. Ownership and recovery — security N2 | **RESOLVED** | `brief.md:82–100, 108–147, 285, 324`. An unfenced read establishes only a candidate. Recovery requires an atomic commit checking the current lease, expected anchor and chain extension. E9(b–c) covers matching-anchor fencing and the read-to-commit race. |
| 2. Lease lifecycle — security N3 | **RESOLVED** | `brief.md:83–99, 149–160, 263–270, 275–280, 324`. Both public operations require exactly one release attempt in an immediate `try/finally`. Busy acquisitions are excluded. Stale release preserves successor ownership. Release exceptions propagate with existing exception context. |
| 3. Configuration overflow — security N4 | **RESOLVED** | `brief.md:182–194, 204–208, 321`. Exact integers are range-checked before conversion. Both whole-second `timedelta` limits are correct. Positivity remains constructor-owned. E6 covers excessive integers, boundary values and nonpositive durations. |
| 4. Reachable E10 clock regression | **RESOLVED** | `brief.md:164–176, 265–269, 284–285, 296–299, 325`. Startup checks validity against an empty log. Regression is tested against an existing durable timestamp and a newly persisted assignment. Neither requires artificial production behaviour. |
| 5. Configuration provenance — security B2 | **RESOLVED** | `brief.md:180–208, 225–233, 263–269, 275–283, 293, 321`. Raw configuration is reduced to immutable primitives. Every use revalidates nested values and constructs fresh component configurations. The resulting configuration remains local and unavailable to ports. E6 directly exercises the same-strings list-roster counterexample. |

### Recovery authority

The repaired argument addresses both relevant interleavings.

- **Expiry before reading.** A stale cycle can observe a successor’s actively executing assignment. Its recovery proposal cannot commit because its lease is invalid.
- **Expiry after reading.** Even if no successor changes the anchor, the stale append fails independently on lease validity. If a successor recovers first, the original recovery cannot duplicate the charge.

The guarantee is appropriately limited to durable state. Lines 106 and 132 explicitly acknowledge that fencing cannot stop an expired runner from acting. No execution-boundary protection is implied.

### RT-3 and snapshot semantics

The replacement of the final digest check is justified. The earlier design exposed a caller-owned configuration across intervening port calls. The repaired design reconstructs the configuration locally from revalidated primitive values and provides no mutable configuration reference to a port.

This satisfies the composition-root obligation in `009d-brief.md:80–83` and `components/coordinator.py:23–46`. Exact types and frozen dataclasses serve as boundary constraints, while the accepted constructors establish domain validity.

The brief also correctly limits its claim concerning external intent and arbitrary in-process code. RT-3 remains open pending acceptance of 009e.

## 2. Contract reconciliation and containment

**Persistence and ledger — consistent.** The commit conditions match `components/ledger.py:552–575, 625–650`. The application submits the ledger-produced record, carries forward acknowledged anchors and uses the extended facts for subsequent decisions. Ledger rejection of closed-assignment outcomes provides an independent check (`ledger.py:318–322`). The brief accurately records the limits of internal chain verification at line 333.

**Coordinator — consistent.** The cycle retains exact-tuple controls, constructor-validated configuration, the nonregressing clock precondition and the coordinator’s pure decision boundary. Recovery precedes dispatch decisions, including under pause. Assignment acknowledgement still precedes runner invocation, and outcome acknowledgement precedes `Ran` (`brief.md:282–300`).

**Scope — preserved.** The lifecycle markers, finite-expiry requirement, revised configuration API, additional halt reasons and matching-anchor test are directly consequential to the authorised repairs. The changes preserve the fake-only boundary, production import restrictions, unchanged accepted components, prohibition on real I/O and absence of unattended dispatch or publication (`brief.md:39–65, 302, 336–338`).

The previous verdicts, escalation and non-reset counters remain recorded. Implementation remains unauthorised.

## 3. New findings

### NIT — Idempotency wording is broader than the guarantee

**Evidence:** `brief.md:143–145, 285–300, 318`.

Line 144 says that any later cycle reads no candidate after a committed crash.

**Failure scenario:** A cycle recovers assignment X, persists retry Y and then loses its lease while running Y. A later cycle correctly reads Y as a recovery candidate.

The guarantee is that no later cycle can recover **X again**. The surrounding algorithm and E3 already establish that narrower guarantee. This wording does not undermine the specified fencing or implementation.

### NIT — Release failure does not necessarily imply subsequent expiry

**Evidence:** `brief.md:95–99, 155–159`.

**Failure scenario:** A defective adapter invalidates its lease and then raises before returning `Released`. The lease has already ended, although line 159 says it then ends by expiry.

Finite expiry provides the fallback for a lease that remains valid following a failed release. The propagation and successor-isolation requirements remain sound.

## 4. Outstanding finding outside the extension

**Security B3 — NOT RESOLVED, SHOULD-FIX, explicitly deferred.**

The comprehensive FP-001 denial matrix for store reads and hostile configuration mappings remains absent (`brief.md:182–187, 243–247, 321–322, 372`). The production container guards remain specified. The repair does not materially worsen the previously recorded coverage gap, so it is not a blocker under Z0’s extension.

## Security conclusion

The repaired brief establishes conditional recovery authority, durable stale-writer exclusion, owner-conditional release, constructor-based configuration validity and bounded conversion failure handling. Its remaining execution risk is acknowledged and appropriately deferred.

This verdict covers the brief’s static security readiness only. It grants no implementation or execution authority.

VERDICT: GO
