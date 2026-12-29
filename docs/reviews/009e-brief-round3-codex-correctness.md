# 009e brief review round 3 (owner-authorised extension) — Correctness (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the repaired brief at `df40fd1`, the repair diff from `5785b60`, the round-2 findings verbatim, the approval record including the extension, the 009d brief, the four pinned components, the integration record, FP-001 and the baseline. **Exposure:** the reviewer was deliberately given the round-2 findings in order to judge whether they were resolved. It was not blind to the earlier findings, and had no other prior context. Commands run (audited): read-only only. Tokens: 36,211. Run 2026-12-29T00:37:48Z�2026-12-29T00:39:04Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r3/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Round 3 · Correctness and readiness

**GO.** All five directed repairs resolve their underlying correctness defects. I found no blocking defect introduced by the repair.

This was an independent, read-only static review. I deliberately reviewed the supplied round-2 findings and owner authority. No implementation, tests or digest computations were executed.

## 1. Directed repairs

| Extension item | Round-2 finding | Assessment | Evidence in `brief.md` |
|---|---|---|---|
| 1. Ownership and recovery | Correctness B2 | **RESOLVED** | 82–100, 108–147, 285. An unfenced read establishes candidacy only. Successful atomic persistence establishes recovery authority. |
| 1. Fencing evidence | Correctness S2 | **RESOLVED** | 324, E9(b). Expiry with an unchanged matching anchor independently exercises the lease condition. |
| 2. Lease lifecycle | Correctness B6 | **RESOLVED** | 95–99, 149–160, 263–278, 324. Both public operations guarantee exactly one release attempt per acquired lease, including early returns and exceptions. |
| 3. Configuration overflow | Correctness B8 | **RESOLVED** | 182–206, 321. Exact integer representability is checked before conversion. Constructor-owned positivity validation remains intact. |
| 4. Reachable clock regression | Correctness S5 | **RESOLVED** | 162–176, 251–258, 325. Startup invalidity and cycle regression now have separate, reachable fixtures and result reasons. |
| 5. Configuration provenance | Security B2, correctness composition review | **RESOLVED** | 180–232, 263–283, 293, 321. The runtime rebuilds fresh component configurations from revalidated immutable values and retains them locally. |

## 2. Correctness analysis

### Fenced recovery

The revised argument is sound under the specified persistence contract.

- A lease expiring before its first read can observe a successor's active assignment without acquiring authority over it.
- A successful recovery commit requires a currently valid lease, an unchanged anchor and a correctly extending record.
- The recovering cycle has made no assignment under its own fresh lease before recovery. The candidate's original lease must therefore be distinct and invalid at commit.
- Append-only persistence and conditional commit prevent two competing recoveries from closing the same assignment.
- A failed recovery commit cannot charge an attempt. A successful crash charges exactly one attempt for that assignment.

The distinction between durable fencing and stopping an already executing runner is appropriately preserved at lines 106 and 132.

E9(b) now catches a fake that checks only anchors. E9(c) separately exercises successor recovery and advancement between observation and attempted commit.

### Lease lifecycle

The common `try/finally` requirement covers every specified exit following acquisition.

| Exit | Required behaviour |
|---|---|
| Wrong snapshot type before acquisition | Raise `TypeError`, no release |
| `Busy` | Return the operation-specific busy result, no release |
| Startup nonempty log, invalid configuration or invalid clock | Return the corresponding `StartHalted`, attempt release |
| Integrity, binding, clock, ledger or persistence failure | Return the applicable halt, attempt release |
| Policy or routing hold | Return `Held`, attempt release |
| Successful startup or completed assignment | Return success, attempt release |
| Unexpected exception | Propagate through `finally` |
| Expired or superseded lease | `NotHeld`, preserve the pending result and successor ownership |
| Raising release | Propagate the release exception with any earlier exception retained as context |

The owner-conditional release operation prevents a delayed predecessor from invalidating its successor.

### Cooldown domain

The specified whole-second limits are arithmetically correct.

| Input in seconds | Expected result |
|---|---|
| `-86_399_999_913_601` | `ConfigError` before conversion |
| `-86_399_999_913_600` | Representable, rejected by `RoutingConfig` |
| `-1`, `0` | Representable, rejected by `RoutingConfig` |
| `1` | Accepted |
| `86_399_999_999_999` | Accepted |
| `86_400_000_000_000`, `10**30` | `ConfigError` before conversion |

The asymmetric limits follow from `timedelta`'s normalized day and second ranges. `routing.py:80–90` requires an exact positive duration. Its elapsed-time comparison at lines 206–208 also avoids overflowing a datetime when the maximum accepted cooldown is used.

### Configuration composition

All three positional constructor calls match the accepted components.

| Constructor | Component evidence |
|---|---|
| `PolicyConfig(attempt_bound, failover_bound)` | `policy.py:62–71` |
| `RoutingConfig(roster, timedelta(seconds=cooldown_seconds))` | `routing.py:70–90` |
| `CoordinatorConfig(policy, routing)` | `coordinator.py:24–45` |

The original same-strings list-roster mutation now fails snapshot revalidation before binding or persistence. Subsequent mutation of the external roster list cannot affect the copied tuple.

Replacing the second binding check is justified by the changed ownership model. The freshly constructed configuration has no mutable caller-owned nested values and is never passed to a port. This satisfies the RT-3 composition obligation described in `009d-brief.md:80–83`, within the stated trusted-process assumption.

The canonical digest encoding is preserved. The literal hash remains subject to executable verification.

### Clock and result vocabularies

The exact clock predicate matches `routing.py:155–160`.

E10(a) and E10(b) are reachable using the specified stepping clock. The shared fixture's `T` is safely inside the admissible year range, so subtracting one microsecond produces a valid but regressing instant. E10(c) correctly uses an empty startup log.

`StartHalted` and `Halted` now distinguish `invalid_clock` from chronological regression consistently. Startup cannot regress. The cycle's new `config_invalid` and existing `config_mismatch` also describe distinct failures.

## 3. Ledger and coordinator reconciliation

The reconciliation at lines 327–334 agrees with the accepted components.

- **Chain construction.** `ledger.py:553–575, 624–646` uses zero-based sequence numbers, the previous digest and `GENESIS` for an empty log.
- **Verification and replay.** The distinction between a returned integrity error, raised replay rejection and returned proposal rejection is preserved.
- **Recovery.** `ledger.py:317–342` permits a matching crash without a verdict and rejects a subsequent outcome for the closed assignment.
- **Policy.** `policy.py:191–200, 270–331` supports the attempt, failover, pause and completion expectations.
- **Coordinator.** `coordinator.py:75–122` accepts the five specified inputs and returns the component hold or proposed assignment required by the cycle.
- **Persistence limits.** The brief correctly assigns tail-removal and rewritten-history protection to the store contract. Internal ledger verification alone cannot establish those properties.

## 4. Acceptance-test readiness

| Test | Assessment |
|---|---|
| E1 | Ready. Coder alpha, reviewer beta, GO and subsequent `Done` follow from role selection and reviewer exclusion. |
| E2 | Ready. Durable write-ahead observation and assignment-conflict denial remain meaningful. |
| E3 | Ready. One crash permits retry at A=2 and blocks at A=1. Each seeded log must bind its corresponding configuration. |
| E4 | Ready. Returned execution failure and propagated runner defect have distinct durable effects. |
| E5 | Ready. Independent histories, inclusive cooldown expiry, same-instant return and unsorted regression agree with routing. |
| E6 | Ready. Snapshot isolation, malformed snapshot denial, binding mismatch and conversion boundaries are specified. |
| E7 | Ready. Exact-container denial precedes writes. A valid pause permits recovery and prevents dispatch. |
| E8 | Ready. The revised construction and lifecycle requirements fit the production import allowlist. |
| E9 | Ready. Matching-anchor fencing, successor recovery, stale release, conflict retry and cleanup failures are independently exercisable. |
| E10 | Ready. Both chronological regression fixtures and the startup invalidity fixture are reachable without artificial production behaviour. |

## 5. New findings

### SHOULD-FIX — Fake expiry needs an explicit simulated-time qualification

**Evidence:** `brief.md:80, 87–88, 103, 155–159, 324`.

The persistence contract states that every lease expires within a finite duration, including for the fake. The fake models expiry exclusively through an explicit hook.

**Failure scenario:** A test injects a release exception before invalidation, catches it and repeatedly calls `acquire` without invoking `expire`. The fake can return `Busy` indefinitely.

The natural interpretation is that the fake's expiry hook represents advancement to the store-defined deadline. This is implementable without real time or scheduling. The unconditional liveness claim should be read with that simulation qualification. The issue does not invalidate fencing or the specified deterministic tests.

### NIT — Idempotency wording is broader than the guarantee

**Evidence:** `brief.md:143–145, 285, 318, 324`.

**Failure scenario:** A cycle recovers X, persists retry Y and loses its lease before recording Y's outcome. The next cycle legitimately reads Y as a recovery candidate.

Line 144's assertion that a later cycle reads “no candidate” is true only for the already recovered assignment X. The surrounding procedure correctly implements per-assignment idempotency.

## 6. Scope and authority

The repair remains within the five directed items and their necessary consequences. The additional result reasons, release markers, snapshot interface, binding simplification and reconciliation section are justified by those repairs.

Previously accepted transaction ordering, control-container checks, history merging, recovery under pause, write-ahead execution and runner-failure containment are preserved.

Security B3 remains the explicitly deferred SHOULD-FIX at line 372. The repair does not materially worsen that coverage gap.

The pinned revision and digest entries match `integration.md:11–14`. Branch ancestry and executable behaviour were not independently verified. The earlier failed verdicts, escalation and exceptional review budget remain recorded.

**This verdict concerns brief correctness and readiness only. Implementation remains unauthorised.**

VERDICT: GO
