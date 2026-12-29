# 009e brief review round 2 — Security (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the repaired brief at `bfdf73e`, the repair diff from `88ce0a0`, the round-1 findings verbatim, the 009e approval record (with items 7–8), the 009d brief, the four pinned components, the integration record, FP-001 and the baseline. Commands run (audited): read-only only. Tokens: 24,921. Run 2026-12-29T00:15:31Z�2026-12-29T00:16:39Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r2/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Security, round 2

**CHANGES — escalate to Z0.** The repair materially improves fencing, write-ahead ordering and clock handling. RT-3 remains unresolved, and the repaired ownership inference makes an invalid assumption about stale reads.

Static review only. No code or tests were executed.

## Round-1 findings

| Finding | Status | Evidence |
|---|---|---|
| B1 — Atomic fencing | **RESOLVED** | `brief.md:73–85, 237` establishes fresh epochs, indivisible lease/head/extension checks and insertion, irrevocable invalidation, conditional release and stale-writer coverage. |
| B2 — Configuration integrity | **NOT RESOLVED** | `brief.md:120–147, 184, 196–206, 234` specifies deterministic encoding and a final binding check, but still accepts caller-owned configuration without reconstructing a validated snapshot. Line 184 incorrectly asserts constructor provenance. |
| B3 — FP-001 | **NOT RESOLVED** | `brief.md:125, 158–162, 179, 195` repairs the runtime guards and ordering. However, E6–E7 (`234–235`) omit the required hostile store-read regression cases and comprehensive configuration-boundary denial evidence. |
| S1 — Clock predicate | **RESOLVED** | `brief.md:104–116, 180, 197, 210, 238` specifies the exact routing predicate, comparison order, equality and regression handling at every reading. |
| S2 — Outcome construction | **RESOLVED** | `brief.md:150–156, 174, 207–221` specifies acknowledged extensions, assignment-bound outcomes, rejection handling and success only after persistence. |
| S3 — Equal-time routing | **RESOLVED** | `brief.md:199–205, 233` preserves source order, defines tie precedence and leaves malformed and decreasing histories for routing rejection. |
| S4 — Import boundary | **RESOLVED** | `brief.md:30–35, 47–56, 236, 242` provides narrow module allowlists and retains the execution, I/O and legacy-coordinator exclusions. |
| N1 — Approval provenance | **RESOLVED** | `approval.md` now supplies the cited 2026-12-28 items 7–8 and the applicable 2026-12-29 decisions. |

## Outstanding round-1 findings

### BLOCKING — B2: RT-3 still confuses exact type with validated provenance

**Evidence:** `brief.md:129–147, 176–184, 196–206, 234`; `components/coordinator.py:23–46`; `009d-brief.md:80–83`.

The canonical encoding and final check address the original callback mutation scenario for differing encoded values. They do not establish that the configuration being consumed satisfies the accepted constructors’ invariants.

**Failure scenario:** An exact `CoordinatorConfig` contains an exact `RoutingConfig` whose roster was replaced after construction with a list containing the same provider strings. The specified digest encodes the same JSON array. Both binding checks pass, although `RoutingConfig` would reject that roster on construction. The router trusts its configuration.

This is precisely the residual identified by 009d. The trusted-process assumption reasonably excludes arbitrary hostile in-process execution, but it cannot establish the affirmative constructor-provenance claim at line 184. That claim also contradicts line 144.

The original requirement for an owned, constructor-validated configuration snapshot at the application boundary remains unmet. E6 does not demonstrate rejection of invalid typed configuration or stability across intervening port calls.

### SHOULD-FIX — B3: FP-001 regression coverage remains incomplete

**Evidence:** `brief.md:120–125, 158–162, 179, 195, 234–235`; `FP-001.md`, remedy 3.

The production ordering is substantially repaired. The acceptance evidence is incomplete.

**Failure scenario:** An implementation inspects the store result for emptiness before enforcing its exact tuple check. A hostile tuple subclass hides an existing log during `start`. Every specified E7 control-container test can still pass. The ledger’s own guard cannot protect the earlier inspection.

Neither store-read entry point has the required generator, iterator, list and instrumented tuple-subclass denial matrix. E6 also lacks hostile mapping rejection and evidence that rejected configuration containers remain unread.

## New findings introduced by the repair

### SHOULD-FIX — N2: Unfenced reads invalidate the unconditional abandonment inference

**Evidence:** `brief.md:74–85, 93–101, 193–198, 237`.

Line 85 explicitly permits a stale lease to read current content. Line 95 nevertheless asserts that every assignment observed on first read necessarily predates acquisition.

**Failure scenario:**

1. A acquires epoch 1 and stalls before reading.
2. A expires.
3. B acquires epoch 2, durably appends `Assigned` and enters its runner.
4. A resumes and reads B’s actively owned assignment.
5. Following line 95, A classifies it as abandoned and attempts recovery.

The atomic append fence correctly rejects A’s recovery. Consequently, this interleaving cannot durably close B’s assignment or double-charge it under the specified store contract. The defect is the ownership argument and classification, which overstate what acquisition proves.

The abandonment inference is valid conditional on continued lease validity. The brief should distinguish that condition from the unconditional safety supplied by commit-time fencing.

### SHOULD-FIX — N3: `start` can retain a lease on early exit

**Evidence:** `brief.md:176–189`.

The repair explicitly requires `try/finally` for `run_once`, while `start` specifies release only as its final sequential step.

**Failure scenario:** `start` acquires a lease, reads a nonempty store and immediately returns `StartHalted(not_empty)`. A literal implementation skips step 5. Subsequent legitimate cycles receive `Busy` until expiry. An invalid configuration raising `TypeError` during digest construction creates the same problem.

All successfully acquired startup leases require cleanup on every return and exception path.

### SHOULD-FIX — N4: The new duration grammar permits an uncaught conversion failure

**Evidence:** `brief.md:120–127, 234`.

The schema accepts arbitrary exact integers. Its construction error mapping names `ValueError` and `TypeError`, but constructing a `timedelta` from an excessively large integer can raise `OverflowError`.

**Failure scenario:** An otherwise valid external configuration supplies `cooldown_seconds = 10**30`. Conversion fails before `RoutingConfig` can validate the duration, escaping the advertised `CoordinatorConfig | ConfigError` boundary.

This is a fail-closed availability defect. Mapping the conversion failure requires no additional domain rule.

## Security conclusion

The repaired atomic commit contract prevents stale durable writes and duplicate recovery charges. Assignment acknowledgement precedes runner invocation, recovery never manufactures success, and outcome acknowledgement precedes `Ran`. The clock rule and fake-only execution boundary are appropriate.

The residual risk of a real runner continuing after lease loss is honestly acknowledged at line 91 and appropriately deferred. No live adapter, additional execution authority or accepted-component change is warranted.

The unresolved RT-3 claim prevents security approval. Under the bounded review policy, this result escalates to Z0. Implementation remains unauthorised.

VERDICT: CHANGES
