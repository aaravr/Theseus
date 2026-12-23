**All six blockers are addressed in direction, but several remain open in the contract.** The separation of orchestration from Theseus-owned assurance is the right architectural decision.

### 1. Earlier blocking findings

| Finding | Assessment |
|---|---|
| 1. Mandatory review | **Partial.** Increment review and re-gating are restored. Require the full group gate after every group fix, preserve the verification-only exception, and require explicit disposition of every finding. |
| 2. Independence | **Partial.** Admission revalidation is present. Explicitly include discarded attempts, fixes, provider aliases, verification and reused reviews or closures in the exclusion rule. |
| 3. Interrupted attempts | **Partial.** Typed outcomes and quarantine are present. Specify durable, non-gateable interruption before hand-back export, transcript validation and crash recovery of pending hand-backs and terminal stops. |
| 4. Bounded failover | **Partial.** Cooldowns and bounds are present. Persist cooldowns, enforce deadlines, define deterministic tie-breaking and handle missing usage conservatively. Containment failures must stop execution. |
| 5. Repair accounting | **Substantially addressed.** Make gate failures and review findings explicitly share the two semantic repairs. Define when each counter advances. |
| 6. Executable roster | **Partial.** Startup validation and safe pause exist. Demonstrate actual role coverage through finalisation under each single-provider outage. |

### 2. Remaining failure paths

- **Bad admission:** Bind every receipt to the candidate, accepted base, frozen requirements, gate configuration and protected test digests. Keep gate execution and evidence generation outside candidate control.
- **Self-review:** Establish canonical provider identity from trusted execution evidence. Recompute independence across the entire relevant scope at every admission and closure.
- **Provider stall:** Recheck independent reviewer availability before every coder substitution. A replacement coder can consume the last eligible reviewer. Require a viable remaining assignment or notify and pause immediately. Uninterrupted operation requires sufficient roster redundancy.

### 3. Claude’s additions

**(a) Agree.** Use shared fixtures, including adversarial failures and restart cases. Require identical assurance decisions for identical evidence. A replacement planner may legitimately produce different increments.

**(b) Agree.** Replay deterministic gates against the captured candidate, inputs and pinned environment. Verdict divergence fails the check. One replay is a smoke test, not proof of determinism.

**(c) Agree, where applicable.** Require an exclusive, expiring stack lease and bounded health check for stack-dependent gates. An unhealthy stack is an infrastructure failure and consumes no semantic repair.

These are contract clarifications and executable tests. No additional architectural layer is needed.

GO WITH CHANGES