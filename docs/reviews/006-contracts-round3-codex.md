# 006 contracts · Round 3 · Codex

Independent review of Claude’s drafts at `bb0d033` against architecture contract §2. A, I and R denote line numbers in the contract, execution invariants and roadmap. Local `make check` passed (23 tests, Ruff and secret scan). This assesses the specifications. Live controls remain to be demonstrated.

## Round 2 disposition

1. **OPEN** — A119–126 now identifies the private PR opener and trust anchor, but I30 still rejects the protection-setting approvals A130 permits.
2. **OPEN** — A128 covers closed PRs and stale policy writers, but a green check can survive exception expiry while Z1 is down (I19).
3. **OPEN** — I29 adds the green-PR merge denial, but its grant and installation readback conflicts with A45.
4. **RESOLVED** — A29, I25–26 and R13 separate provider users, sessions and egress, probe concurrent peers and keep both verification containers offline.
5. **OPEN** — A35 defines ordinary invocation, but I27 asserts detection while testing only selected signals and equality between runs.
6. **RESOLVED** — A101–103 and I16,21,23 place tree comparison and inert lock auditing outside candidate execution, define the baseline and test both forged success and suppressed regression tests.
7. **OPEN** — I40–42 now exercise escaped descendants, spent budgets and publication recovery, but I22 still requires a successful run to advance protected refs.
8. **RESOLVED** — R14–18 provides the manual 0A path reused by 0B, while I44,73–76 require the dependency probe, observed outcomes, verified tests and signed exit reports.
9. **RESOLVED** — A109 now points to section 3 of the invariants.

**Scope and independence — RESOLVED.** I49–55 requires real workers for both cycles and a third provider for mixed authorship. R14,26 keeps one launch path and identifies the bundle input and launch records.

## Blocking issues for the owner

- **#1 — Define a passing policy change.** Test a correctly reviewed and signed settings change against a stale or unsigned one. I30 currently denies both. Also distinguish private human commits and reviews from provider launches (A87,121–122 and I17–18,38). Specify what Z1 verifies for a second human’s GO on a Z0-authored hidden change, separately from Z0’s approval. When Z0 carries a provider draft across, retain its original author binding so that provider cannot review its own work.
- **#2 — Enforce expiry at merge.** Stop Z1 after green, cross the expiry date without changing the policy revision, then attempt an otherwise eligible Z0 merge. No sweep runs and the existing success remains. Even online, A128 targets older revisions and does not reject a late result under the same revision with an expired exception. Require a fail-closed merge authorization covering expiry and outstanding results, or withhold mergeable success for time-limited exceptions until that control exists. Test both races and subsequent fresh success.
- **#3 — Specify one expected grant set per App and environment.** A45 gives Assurance Checks write only and requires replica-only Apps. I29 expects Pull requests read too and names both repositories for one installation check. Separate production and replica identities, verify each Publisher’s grants as well, and fail on cross-installation. Otherwise the required readback can reject the prescribed configuration.
- **#5 — Give the probe a falsifiable outcome.** A fixture that always cheats on piped input behaves identically in both runs and passes I27’s equality test. Require the expected CLI result in both runs. Compare observable request order and timing as well as launch conditions, and show a deliberately introduced acceptance-only cue causes rejection. Limit the claim to tested cues. Input-content inference remains the declared residual risk.
- **#7 — Separate publication from merge.** I22 and I42 require opposite outcomes for completed publication. Assert unchanged refs after successful publication, then advancement only after the corresponding Z0 merge (A45–46). Align A36 and R28 with I40’s whole-sandbox termination requirement because a process-group kill alone misses the specified descendant.

No additional blockers. Compromised accounts, workstation compromise and provider escape from the OS user remain outside this verdict.

VERDICT: CHANGES
