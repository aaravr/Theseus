# ADR 0006: decompose 008 instead of a third repair round

Date: 2026-12-26. Decided by Z0. Status: in force.

**Context.** 008 reached its repair limit: two CHANGES rounds (`docs/reviews/008-round1-codex.md`, `008-round2-codex.md`), with blocking findings unresolved.

**Decision.** Z0 authorises a revised remediation scope, and explicitly does not authorise an unrestricted third repair round.
- 008 stays `blocked`. Its exhausted repair budget, both reviews and every unresolved finding are preserved.
- The remaining work is split into three independently verifiable components:
  - 008a: runner core correctness
  - 008b: verification test integrity
  - 008c: WSL2 operational acceptance
- Every original and newly found blocking finding is mapped to a component, an executable verification and a review outcome (`docs/increments/008-decomposition.md`). No finding may disappear through restructuring.
- Work proceeds in small test-driven cycles, not one large batch.
- Reviewed unit tests and synthetic fixtures are executed only in a separately established disposable environment, by Z0. The unverified 008 runner is never trusted to establish its own isolation.
- Claude stays the coder and Codex the reviewer for this Claude-authored scope. Rotation resumes on genuinely new increments where provenance permits.
- 0A.R is complete only when all three components pass combined integration and operational acceptance. Until then, containment stays in force and PRs #1 to #4 and 007 stay unmerged.
- The decomposition stays minimal: it resolves the existing findings and establishes the independent bootstrap. It does not expand the architecture.
