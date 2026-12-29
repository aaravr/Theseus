# 009e brief review round 3 (owner-authorised extension) — Craftsmanship (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the repaired brief at `df40fd1`, the repair diff from `5785b60`, the round-2 findings verbatim, the approval record including the extension, the 009d brief, the four pinned components, the integration record, FP-001 and the baseline. **Exposure:** the reviewer was deliberately given the round-2 findings in order to judge whether they were resolved. It was not blind to the earlier findings, and had no other prior context. Commands run (audited): read-only only. Tokens: 25,606. Run 2026-12-29T00:37:48Z�2026-12-29T00:39:04Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r3/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Craftsmanship

**Round 3 · Independent static review · Codex**

Reviewed the repaired brief, repair diff, owner authority, all three prior findings records, accepted component contracts and craftsmanship baseline. Exposure to round-2 findings was deliberate. No code or tests were executed.

## 1. Extension findings

| Directed repair | Status | Evidence and assessment |
|---|---|---|
| 1. Ownership and recovery | **RESOLVED** | `brief.md:78–147, 285, 324`. Recovery authority follows from the atomic fenced commit. The proof distinguishes a candidate from a recovered assignment. E9 covers matching-anchor fencing and the read-to-commit race. |
| 2. Lease lifecycle — craftsmanship SHOULD-FIX | **RESOLVED** | `brief.md:84–98, 149–160, 261–270, 274–280, 324`. Both operations require exactly one release attempt after successful acquisition, including early returns and exceptions. Stale release, release failure and exception chaining have explicit semantics. |
| 3. Configuration overflow — craftsmanship SHOULD-FIX | **RESOLVED** | `brief.md:188–194, 321`. The whole-second representability bounds are correct. Range checking precedes conversion, while positivity remains routing's responsibility. E6 includes both accepted extremes and oversized inputs. |
| 4. E10 — craftsmanship BLOCKING | **RESOLVED** | `brief.md:162–176, 261–270, 325`. Startup checks validity on an empty log. Both chronological regression fixtures are reachable during a cycle, with deterministic durable-state expectations. |
| 5. Configuration provenance | **RESOLVED** | `brief.md:178–209, 225–233, 263–267, 275–284, 293, 321`. The primitive snapshot removes mutable input aliases. Fresh construction revalidates nested configuration on use. The local configuration remains inaccessible to ports, justifying removal of the repeated binding check. |

All three outstanding round-2 craftsmanship findings are resolved.

## 2. Scope and craftsmanship assessment

**Scope and containment.** The repair remains within the exceptional extension. The new release markers, clock and configuration reasons, snapshot value, rebuild operation and additional acceptance fixtures directly support the five directives. The matching-anchor test is a necessary consequence of the fencing correction. The import allowlists, fake-only boundary, prohibition on real I/O and component freeze remain intact (`brief.md:17–26, 39–65, 336–338`).

**Configuration design.** `ConfigSnapshot` is a proportionate representation of the four external values. `build` provides a single reusable construction and validation path. No generic configuration framework, additional domain layer or duplicated eligibility policy is required. The accepted coordinator's RT-3 obligation is addressed consistently with `009d-brief.md:78–83`.

**Complexity.** Both public operations can meet craftsmanship-baseline §5.

- `start` can retain the acquisition, guarded sequence and unconditional cleanup within the stated limits.
- `run_once` can retain visible lease ownership while delegating loading, binding, recovery, persistence and completion to the specified helpers.
- `try/finally` adds nesting but no cyclomatic or cognitive complexity under the baseline definitions. The release failure contract uses normal Python exception propagation.
- `_persist` and the `AdvanceIncrement` constructor each have five declared parameters excluding `self`, exactly the permitted maximum (`brief.md:237, 272`).

No complexity exception appears necessary. Actual implementation metrics remain subject to code review.

**Result vocabulary.** `Released`/`NotHeld`, `invalid_clock`/`clock_regression` and `config_invalid`/`config_mismatch` distinguish materially different conditions. The separation between store markers, startup results and cycle results remains clear.

## 3. Persistence reconciliation

The reconciliation at `brief.md:327–334` agrees with the accepted contracts.

- **Ledger:** Sequence numbering, predecessor digest, genesis anchor, replay and append results agree with `components/ledger.py:553–575, 603–650`. The store adds durability and fencing without taking over event validation.
- **Recovery:** The closing outcome uses existing ledger semantics. Duplicate closure is independently rejected by `components/ledger.py:317–325`. Crash charging remains with policy.
- **Coordinator:** Exact tuple inputs, freshly constructed configuration, chronological precondition and `Hold`/`Proposed` handling agree with `components/coordinator.py:24–105`. The coordinator remains pure.
- **Containment:** The residual possibility of an expired runner continuing to act is explicitly retained for the execution-boundary increment (`brief.md:106, 131`). The repair makes no unsupported execution-safety claim.

The previously recorded security B3 test-coverage concern remains outside the extension. The repair preserves the relevant production guards and does not worsen that finding.

## 4. New findings

### NIT — File inventory omits newly introduced boundary values

**Evidence:** `brief.md:48–52, 69–73, 195–209`.

The file inventory still lists the earlier contents of `ports.py` and `config.py`. It omits `Released`, `NotHeld`, `ConfigSnapshot` and `build`.

**Failure scenario:** A coder using the inventory as a module checklist initially omits these declarations and discovers them while implementing the later contracts.

The detailed sections establish their placement sufficiently to implement them correctly. This is a documentation consistency issue.

### NIT — Recovery instruction contains a grammatical remnant

**Evidence:** `brief.md:285`.

“On success, and set `recovered` to it” contains a stray conjunction.

**Failure scenario:** A coder reading the orchestration sequence pauses to determine whether an operation was accidentally removed. The following sentence and persistence procedure establish the required state advancement unambiguously.

Neither nit affects implementability. There are no new BLOCKING or SHOULD-FIX craftsmanship findings.

**Conclusion:** The exceptional repair satisfies the five directives, preserves the previously accepted architecture and containment, and leaves a cohesive implementation path within the craftsmanship limits. This verdict concerns brief readiness only. Implementation remains subject to Z0 authorisation.

VERDICT: GO
