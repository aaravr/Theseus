# 009e brief review round 2 — Correctness (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the repaired brief at `bfdf73e`, the repair diff from `88ce0a0`, the round-1 findings verbatim, the 009e approval record (with items 7–8), the 009d brief, the four pinned components, the integration record, FP-001 and the baseline. Commands run (audited): read-only only. Tokens: 27,578. Run 2026-12-29T00:15:31Z�2026-12-29T00:16:39Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r2/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review · Round 2 · Correctness and readiness

**CHANGES — escalate to Z0.** The repair resolves most round-1 findings, but the ownership inference is unsound under the revised read contract, startup cleanup remains incomplete, and configuration conversion has an unhandled failure path.

Static review only. No code or tests were executed.

## Round-1 findings

| Finding | Status | Evidence in `brief.md` |
|---|---|---|
| B1 — Ledger-to-store transaction | RESOLVED | 150–162, 194–213 specify verification, folding, anchor construction, record extraction, rejection and advancement after persistence. |
| B2 — Recovery ownership | NOT RESOLVED | 74–85, 95–101, 237 establish fresh epochs and fencing, but explicitly permit stale reads that invalidate the ownership inference. |
| B3 — Routing history merge | RESOLVED | 195, 199–205 specify exact containers, stable source order, tie precedence and malformed-control handling. |
| B4 — Recovery and controls ordering | RESOLVED | 102, 195–206, 235 check containers before writes and distinguish recovery under pause from dispatch. |
| B5 — Configuration and digest | RESOLVED | 120–148, 196, 206, 234 establish the schema, canonical encoding, literal vector and bounded binding claim. A new conversion defect remains below. |
| B6 — Startup and failure paths | NOT RESOLVED | 166–184, 189–191, 209–221 define results and runner failures, but unconditional cleanup is specified only for `run_once`. |
| B7 — Import boundaries | RESOLVED | 47–56, 236 restrict E8 to the four new production files and permit the required standard-library dependencies. |
| S1 — Exact clock predicate | RESOLVED | 104–116, 238 match `routing.py:155–160`, including timezone identity and year limits. |
| S2 — Recovery and fencing evidence | NOT RESOLVED | 231, 237 improve budget and replay coverage, but the stale-write denial no longer isolates lease fencing from anchor mismatch. |
| S3 — Cooldown fixture isolation | RESOLVED | 225, 233 specify separate histories, sufficient failover budget, both failover exits, inclusive expiry and early return. |
| S4 — Concurrent recovery postconditions | RESOLVED | 219–220 correctly limit the failed cycle’s claim to its own writes. |
| N1 — Lease cleanup wording | RESOLVED | 189–193 explicitly exclude `Busy` from release and require cleanup for acquired cycle leases. Startup remains covered by B6. |
| N2 — Record fidelity | RESOLVED | 85 requires complete records, including sequence, previous digest, payload bytes and digest. |

## Blocking findings

### B2 — The repaired ownership inference contradicts the persistence contract

**Evidence:** `brief.md:74–85, 95–101, 193–198`

A fresh acquisition establishes exclusivity at acquisition time. It does not establish that the lease remains valid at the first read. Line 85 expressly permits stale leases to read current content.

**Failure scenario**

1. A acquires epoch 1 and expires before reading.
2. B acquires epoch 2, persists an assignment and enters its runner.
3. A reads under its stale epoch. The store returns B’s current open assignment.
4. Following lines 95 and 198 literally, A classifies B’s actively owned assignment as abandoned and proposes a recovery crash.

The atomic append correctly rejects A’s write. That prevents a false durable crash, but the brief’s explicit abandonment predicate and its claimed proof are false. This matters directly to Z0’s recovery refinement.

The contract needs to establish validity at the ownership observation or qualify recovery as conditional on successful fenced persistence. Neither requires a ledger change.

### B6 — Startup can strand an exclusive lease

**Evidence:** `brief.md:159, 166, 176–184, 189–191`

The startup procedure puts `release` at step 5. Its earlier steps return results or raise exceptions. The explicit `try/finally` obligation applies only to `run_once`.

**Failure scenario:** `start` acquires a lease and encounters an existing log. It returns `StartHalted(not_empty)` at step 2. A literal implementation never reaches step 5. Every subsequent cycle receives `Busy` until expiry. The same defect arises with an invalid clock, a digest `TypeError`, or an exception during the read.

Startup needs the same unconditional release guarantee for every successfully acquired lease.

### B8 — New configuration conversion can escape the declared result contract

**Evidence:** `brief.md:120–127, 234`

The schema permits any exact integer for `cooldown_seconds`. Construction converts it through `timedelta(seconds=cooldown_seconds)`. The specified error mapping covers only `ValueError` and `TypeError`.

**Failure scenario:** An otherwise valid mapping supplies `cooldown_seconds = 86400000000000`, exactly one billion days. It passes the shape checks. `timedelta` raises `OverflowError` before `RoutingConfig` receives a value. Consequently `load_config` raises instead of returning `CoordinatorConfig | ConfigError`.

Mapping conversion overflow to `ConfigError` preserves constructor-owned domain validation and stays within the approved configuration boundary.

## SHOULD-FIX

### S2 — E9 no longer proves fencing with a matching anchor

**Evidence:** `brief.md:78–84, 237`; `repair.diff` removes the previous explicit matching-`expected` denial.

**Failure scenario:** A defective fake checks only the expected anchor and record extension, ignoring lease validity entirely. B recovers A’s assignment before A attempts its outcome. B’s recovery changes the head, so A’s append conflicts anyway. The defective fake passes this E9 scenario.

Retain a separate expired-lease append denial with an unchanged matching anchor. The existing successor-recovery scenario establishes a different property.

### S5 — E10 includes an unreachable startup regression case

**Evidence:** `brief.md:113–116, 178–181, 238`

Startup rejects every nonempty log before consulting the clock. An empty log has neither `last_at` nor an `Assigned.at` against which a startup instant could regress.

**Failure scenario:** A test seeds a prior `Started` timestamp, supplies an earlier clock and expects `StartHalted(clock_regression)`. The specified startup procedure necessarily returns `StartHalted(not_empty)` without reading the clock.

Separate invalid startup readings from chronological regression during `run_once`.

## Component composition

The remaining principal interfaces align with the accepted components.

- **Ledger:** `verify_internal` returns an integrity result, `fold` raises on invalid replay, and `append` returns an extended tuple plus facts or `Rejected` (`ledger.py:553–575, 603–650`). The repaired transaction respects those distinctions. `AnchorOk`, `Record`, `Assigned`, `OpenAssignment` and `Outcome` use the correct fields.
- **History:** Timestamped cooldown derivation must use decoded `Outcome` events from record payloads. `OutcomeFact` has no timestamp (`ledger.py:78–83, 471–493`). The repaired `_history(log, rc)` interface makes this feasible.
- **Coordinator:** The five positional arguments and `Hold.reason`/`Proposed.event` composition match `coordinator.py`. Policy holds continue to take precedence over routing validation.
- **Policy:** Crash and timeout charge attempts. Quota and authentication charge failover. Pause precedes terminal and launch decisions (`policy.py:191–200, 270–312, 314–331`).
- **Routing:** The three history classes, equal-instant return ordering, inclusive cooldown expiry and reviewer exclusion agree with `routing.py:94–123, 186–229, 260–271`.

## Acceptance-test readiness

| Test | Assessment |
|---|---|
| E1 | Ready. Coder alpha, reviewer beta, GO and subsequent `Done` follow from the components. |
| E2 | Ready. Both durable write-ahead observation and assignment-conflict denial are meaningful. |
| E3 | Ready. A first crash permits retry at A=2 and blocks at A=1. The seeded `Started` digest must correspond to each configuration. |
| E4 | Ready. Returned crash and propagated runner exception have distinct durable consequences. |
| E5 | Ready. Independent coder-retry fixtures support the stated routing outcomes. The decreasing history must otherwise be valid and nonfuture. |
| E6 | Incomplete. The literal encoding is specified, but the overflow denial is missing. The digest itself remains executable-verification work. |
| E7 | Ready. Exact-container denial precedes recovery, and valid pause permits recovery while preventing dispatch. |
| E8 | Ready. The scoped allowlist and synthetic forbidden-source controls are compatible. |
| E9 | Incomplete. Active-holder and successor recovery cases are reachable, but matching-anchor fencing and expiry before first read remain uncovered. |
| E10 | Incomplete. The cycle equality and regression cases are sound. Startup chronology needs the distinction above. |

## Z0 incorporation

- **Roles and authority:** Correctly incorporated. Codex implements and Claude independently reviews once authorised. Implementation remains unauthorised.
- **Persistence:** Real adapters are correctly deferred. The ownership contradiction remains material.
- **Recovery:** Recorded crash, attempt charging and durable replay are specified. The abandonment condition remains unsound under stale reads.
- **Clock:** The exact predicate, halt-on-regression requirement and prohibition on normalisation are incorporated.
- **Prerequisites:** All four revision and digest entries match `integration.md:11–14`. Later accepted prerequisites are expressly required. Branch ancestry was not independently verified.
- **Scope:** Fake-only execution, no component changes, no live providers, no unattended dispatch and no publication are preserved.

This is the second and final brief-review round. Under the bounded policy, the unresolved findings escalate to Z0.

VERDICT: CHANGES
