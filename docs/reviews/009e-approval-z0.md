# 009e approval record

## Z0, 2026-12-28, items 7 and 8, verbatim

> 7. Prepare the smallest possible runtime increment: explicit ports, fake adapters, durable assignment and outcome handling, and the application-level execution cycle.
> 8. Do not add live provider execution, unattended dispatch or publication until the appropriate execution boundary and controls are approved. Keep resolving 0A.R as the critical path to executable verification.

(Added in brief round 2. Round 1 cited these items, but the supplied record did not contain them: security N1, craftsmanship N2.)

## Z0, 2026-12-29

Z0's decision, item 4, verbatim:

> **4. 009e runtime-cycle brief**
>
> All four proposed decisions are approved, subject to the following refinements:
>
> - Roles: Codex implements; Claude independently reviews correctness, craftsmanship and security.
> - Real store adapter: defer to a later increment. Define the required persistence contract without prematurely implementing the adapter.
> - Recovery: an abandoned open assignment receives a recorded crash. Recovery must be idempotent, and the brief must explicitly establish the conditions under which an assignment is considered abandoned rather than actively owned.
> - Clock: regression results in `Halted(clock_regression)`. Never clamp or silently normalise time.
>
> Incorporate `b992627` and any subsequent accepted prerequisite changes before implementation. Update the brief and submit it for independent static review.

And from item 6: "009e implementation is not yet authorised."

## Brief review

- **Author:** Claude, the operator.
- **Reviewer:** Codex, in fresh read-only Goldfish sessions, for correctness, security and craftsmanship. This keeps author and reviewer separated by provider.
- **Implementation roles:** Codex codes, Claude reviews, as Z0 fixed. They apply once implementation is authorised.
- **Bounded policy:** at most two rounds with one repair. A second CHANGES escalates to Z0.

## Brief review outcome: ESCALATED to Z0 (bounded policy exhausted)

- **Round 1** (`88ce0a0`): CHANGES on all three dimensions, recorded verbatim (`009e-brief-round1-codex-*.md`).
- **The single repair:** `bfdf73e`.
- **Round 2:** CHANGES on all three dimensions, recorded verbatim (`009e-brief-round2-codex-*.md`). Under the bounded policy this escalates to Z0. **No further repair has been made. The brief is not accepted.**

Most round-1 findings were RESOLVED in round 2. The blocking findings in round 2 are:

- **Correctness B2 and security N2: the ownership inference.**
  - Reads are not fenced, so a lease that expires before its first read can observe a successor's actively owned assignment, and would classify it as abandoned.
  - The commit fence still rejects that recovery write, so there is no durable harm. The brief's argument, however, overclaims.
  - A fix could check lease validity at the observation, or treat abandonment as conditional on a successful fenced write.
- **Correctness B6, security N3 and craftsmanship S: `start` can strand its lease.** `start` lacks the unconditional `try/finally` release that `run_once` has.
- **Correctness B8, security N4 and craftsmanship S: `timedelta` overflow.** `timedelta(seconds=n)` overflow raises `OverflowError`, which the boundary doesn't map to `ConfigError`.
- **Craftsmanship B and correctness S5: E10's `start` regression case is unreachable.**
- **Security B2: constructor provenance.**
  - An exact `CoordinatorConfig` whose nested `RoutingConfig` was mutated after construction, for example a list roster with the same strings, passes the digest.
  - The claim that constructor-only provenance follows from exact types is false. Security asks for an owned, constructor-validated snapshot, rebuilt at the application boundary.

The SHOULD-FIX findings are:
- Correctness S2: a stale-lease append with a matching anchor needs its own test.
- Security B3: an FP-001 denial matrix is needed for store reads and for the `load_config` mapping.

## Owner-authorised review-budget extension (Z0, 2026-12-29), verbatim extract

> Authorised: one exceptional, bounded repair-and-review round for the 009e brief only.
>
> Record this as an explicit owner-authorised review-budget extension. Preserve the previous failed verdicts and escalation. Do not reset the counters or establish a precedent for automatic extensions.

The extension directs five repairs:
1. Ownership and recovery: reading does not establish ownership. Recovery depends on valid lease ownership and atomic store-side fencing, and the read-to-commit race must be addressed.
2. Lease lifecycle: release attempts on every exit path, plus release failure, expiry and stale-owner release.
3. Configuration overflow: `ConfigError`, with a precise numeric domain and boundary cases.
4. E10: a reachable, deterministic clock-regression test, with no artificial production behaviour.
5. Configuration provenance: the rebuilt-config approach is approved. That means a validated, deeply immutable snapshot at the trust boundary, nested values revalidated, no mutable aliases, and defined snapshot semantics, with no generic framework.

The review requirements:
- independent correctness, craftsmanship and security reviews;
- the round recorded separately in the research metrics;
- reviewers' exposure to prior findings documented;
- reconciliation with the ledger and coordinator contracts.

"If any reviewer returns CHANGES, stop and escalate. No further repair is authorised."

**Counters (not reset):** brief rounds 1 and 2 both returned CHANGES ×3, and 1 repair has been used (`bfdf73e`). The extension adds round 3, with its repair at the commit that follows this record. It is not a precedent.

## Round 3 outcome: brief statically accepted (implementation NOT authorised)

The repaired brief at `df40fd1` was reviewed by three Codex Goldfish sessions, recorded verbatim (`009e-brief-round3-codex-*.md`). Each was exposed to the round-2 findings, as documented in each record.

1. **Correctness:** the five items are resolved.
   - **SHOULD-FIX:** the fake's expiry needs an explicit simulated-time qualification. The contract's "finite expiry" holds for a real store; the fake expires only through its hook.
   - **NIT:** the idempotency wording is broader than the guarantee. A later cycle can legitimately see a *different*, later candidate.
   - "VERDICT: GO"
2. **Security:** the five items are resolved.
   - **NIT:** the idempotency wording, as above.
   - **NIT:** a release that fails after invalidating the lease doesn't then "end by expiry".
   - Security B3 (the FP-001 test matrix) is NOT RESOLVED. It was explicitly deferred as a SHOULD-FIX and is not worsened.
   - "VERDICT: GO"
3. **Craftsmanship:** the items are resolved.
   - **NIT:** the file inventory omits `Released`, `NotHeld`, `ConfigSnapshot` and `build`.
   - **NIT:** a grammatical remnant in step 6.
   - "VERDICT: GO"

**Open brief notes, carried to implementation:**
- **BN-1:** the fake's simulated expiry (the correctness SHOULD-FIX).
- **BN-2:** security B3, the FP-001 denial matrix.
- **BN-3:** the four NITs.

These are not repaired here, because the extension authorised no repair after round 3. They need Z0's disposition before or within implementation.

**Revisions:**

| Item | Revision |
|---|---|
| Brief accepted (static) | `df40fd1` |
| This record | the commit that follows |
| Round 1 brief / round 2 brief | `88ce0a0` / `bfdf73e` |
| Escalation | `5785b60` |

**009e implementation remains unauthorised. Nothing has been pushed since `5785b60`.**

## Addendum A1: confirmation CHANGES, ESCALATED (Z0, 2026-12-29)

The addendum is at `18dcc23` (first draft `8cefdeb`, with wording fixes before review). It amends the accepted brief `df40fd1`. One bounded Codex confirmation returned **CHANGES** (`009e-addendum-A1-confirmation-codex.md`, verbatim):

- **BLOCKING B1:** E12 doesn't require the outer `raw` boundary to reject a generator, an iterator or a list, shown unread or unconsumed. An implementation that first calls `dict(raw)` would pass.
- **BLOCKING B2:** A1.3's release-failure wording ("the lease has ended …") contradicts A1.1. A raising release may leave the lease valid until a production deadline, or indefinitely in the fake.
- **SHOULD-FIX:**
  - S1: idempotency should speak of *committed* closure, not submission.
  - S2: the name-based E8 probe can't by itself establish the no-`instant + cooldown` rule.
- **NITs:**
  - N1: the inventory still lists `COOLDOWN_SECONDS_MIN`.
  - N2: qualify the JSON interoperability claim.
- **Confirmed sound:** BN-1; E11; E12 for `roster`; the cooldown derivation; the conversion and int64 digest; routing arithmetic; scope.

**Per Z0, the work stops and escalates.** No repair has been made. **009e implementation is NOT authorised,** because its condition (addendum GO) failed. The accepted brief at `df40fd1` is unchanged.

## Addendum A1 repair: owner-authorised budget extension (Z0, 2026-12-29)

**This is the second explicit owner-authorised review-budget extension for 009e.** The counters are not reset. The A1 confirmation CHANGES at `7f30b51` and its escalation stand. This sets no precedent.

Z0's message, verbatim:

> 1. Addendum repair
>
> Authorised: one bounded repair of A1 (18dcc23), followed by one fresh independent Codex confirmation covering correctness, security and craftsmanship.
>
> Address all six outstanding findings:
>
> * B1: require rejection of unsupported top-level raw input types before iteration, conversion or other consumption. Include adversarial tests that detect attempted consumption, not merely an eventual rejection result.
> * B2: correct the lease-release failure semantics. A failed release does not establish that the lease has ended. Distinguish production expiry guarantees from the fake store's explicit expiry mechanism.
> * S1: restrict the idempotency guarantee to one committed closure, not one submission.
> * S2: strengthen the static gate where practical. Do not claim that identifier checks alone prove the absence of prohibited timestamp arithmetic. Include explicit review and future executable verification criteria.
> * N1: correct the file inventory.
> * N2: qualify the JSON interoperability claim, distinguishing integer representation from cross-language numeric precision.
>
> Preserve the confirmed cooldown bound of 252,455,616,000 seconds and all previously accepted architectural decisions.
>
> Before submitting for review, perform a bounded static consistency check across the accepted brief, addendum, acceptance criteria, test inventory and existing component contracts. Pay particular attention to contradictory wording introduced by amendments.
>
> Record this repair as an explicit owner-authorised budget extension. Do not reset counters.
>
> If the confirmation returns CHANGES, stop. No further repair is authorised.
>
> 2. Publication
>
> Authorised to publish the complete 009e branch history, including the failed addendum, review records, metrics and subsequent repair outcome.
>
> Transparency takes precedence over presenting an artificially clean development history.
>
> Before publication:
>
> * Perform secret scans and scope checks.
> * Reconcile exact-SHA evidence.
> * Ensure the latest status record unambiguously identifies whether the addendum is accepted or blocked.
> * Preserve all failed verdicts and escalation records.
> * Use an ordinary fast-forward push only.
> * Record previous and resulting remote SHAs.
>
> Publication does not constitute acceptance or merge readiness.
>
> 3. Conditional implementation
>
> If the repaired addendum receives GO across all three dimensions, the previous conditional implementation authorisation becomes effective without requiring another owner decision.
>
> Codex implements; Claude independently reviews correctness, craftsmanship and security.
>
> All previously specified implementation constraints, deterministic gates, repair budgets and containment restrictions remain unchanged.
>
> Publication of implementation candidates still requires separate authorisation.
>
> 4. Research metrics
>
> In addition to the existing metrics, record:
>
> * Total elapsed and active time from initial brief preparation to implementation readiness.
> * Number of review sessions and model invocations.
> * Number of owner interventions.
> * Findings introduced by repairs versus findings carried forward.
> * Findings attributable to specification ambiguity, contradiction, missing acceptance coverage or architectural defects.
> * Token consumption and estimated cost, where reliably available.
>
> Do not invent unavailable measurements.
>
> Record specification convergence and owner-intervention frequency as research observations. We need to understand whether the assurance process is economically and operationally sustainable, not merely whether it eventually produces GO.
>
> 5. Containment
>
> CO-4, CD-1, PO-2 and RT-3 remain unchanged.
>
> No candidate execution, executable tests, assurance admission, containment exceptions, legacy automation reactivation or merges into develop or main are authorised.
>
> Report the outcome through the mailbox. If implementation proceeds, stop at static acceptance or exhaustion of the authorised repair budget.

### Outcome of the A1 repair: CHANGES, BLOCKED (2026-12-29)

- **Repair 1:** `94aecb5`, which follows the authority record `f258bab`. The operator ran its bounded consistency check before review, and the check table is part of the addendum.
- **Fresh Codex confirmation, one session, all three dimensions:** **CHANGES**. Recorded verbatim in `009e-addendum-A1-repair1-confirmation-codex.md`.
  - **BLOCKING B1:** E12 (e) and (f) instrument the pair elements, not the iteration over the outer exact `list` or `tuple`. An implementation that iterates without unpacking would pass undetected.
  - **BLOCKING B2:** E8 gate rule 4 rejects the brief's own digest expression, `(days*86400 + seconds)*1_000_000 + microseconds`, because rule 4 does not allow a sum inside a product.
  - **SHOULD-FIX S1:** the binary64 claim is mathematically wrong for this domain. Every permitted C is a multiple of 64 below 2⁵⁸, so binary64 holds it exactly. The exact-integer rule itself is sound.
  - **NIT N1:** the consistency table groups `unknown_assignment` with `stale_outcome`.
  - **Assessed as resolved:** previous B2 (release failure), S1 (committed closure) and N1 (inventory). The cooldown bound is preserved and safe. E6 (m) and E9 (g) are consistent with the components. No scope expansion.
- **Per Z0, the work stops here.** No further repair is authorised. Text of the reviewed revision `94aecb5` has not been corrected (only its status header changed).

| State | Value |
|---|---|
| Brief `df40fd1` | Statically accepted (`7b7d63f`), unchanged |
| **Addendum A1** | **BLOCKED, not accepted.** Two confirmations, both CHANGES (`7f30b51`, then this record) |
| 009e implementation | **Not authorised and not started.** Its condition (GO on the repaired addendum) failed. |
| Executable verification, assurance admission, merge | None |
| CO-4, CD-1, PO-2, RT-3 | Unchanged and open |

## A1 reviewer-proposed remediation experiment (Z0, 2026-12-29)

This is a third owner authorisation touching A1. It is **not** a new automatic repair-budget precedent and does **not** change global governance policy. The counters are not reset. Z0's message, verbatim:

> Authorised: one bounded reviewer-proposed remediation experiment for the four outstanding A1 findings.
>
> Do not repeat the previous repair process unchanged. The metrics demonstrate a recurring repair-induced specification regression problem.
>
> Phase 1 — Remediation proposals
>
> Ask Codex, in a read-only advisory session, to propose exact replacement wording and acceptance criteria for B1, B2, S1 and N1.
>
> Codex must not modify files.
>
> Phase 2 — Independent evaluation and repair
>
> Evaluate each proposal independently against the accepted brief, addendum and pinned component contracts.
>
> Address the findings as follows:
>
> * B1: instrument the outer unsupported container so that attempted iteration or consumption is observable. The test must fail if the implementation touches the container before rejecting it.
> * B2: simplify or narrow gate rule 4. Do not build an unnecessarily complex arithmetic analyser. Preserve legitimate duration-to-microseconds conversion while retaining explicit controls against prohibited instant-plus-cooldown arithmetic.
> * S1: correct the binary64 statement. Preserve integer-based digest recomputation without making unsupported precision claims.
> * N1: correct the classification of unknown_assignment and stale_outcome.
>
> Apply only the agreed corrections. Do not introduce unrelated requirements, abstractions or additional gates.
>
> Phase 3 — Confirmation
>
> Use a fresh Codex session for independent static confirmation across correctness, craftsmanship and security.
>
> The confirmation must assess both resolution of the four findings and whether the repair introduced new contradictions.
>
> Record the reviewer-proposed remediation process and its independence limitations. Do not classify it as blind review.
>
> If CHANGES, stop and escalate. No additional repair is authorised.
>
> Phase 4 — Conditional implementation
>
> If GO, the previous conditional implementation authorisation remains effective.
>
> Codex implements; Claude independently reviews all three dimensions.
>
> All previous scope, repair-budget, evidence and containment restrictions remain unchanged.
>
> Publication of the repaired addendum and review records is authorised following secret scans, scope checks and exact-SHA reconciliation. Implementation publication remains separately controlled.
>
> Phase 5 — Research
>
> Record a new research finding, RF-002: repair-induced specification regression and owner-attention bottlenecks.
>
> Preserve the observed metrics, including:
>
> * 10 of 15 findings attributable to newly written text.
> * 11 review sessions and 290,053 Codex tokens.
> * Five owner interventions and three escalations.
> * Approximately 88% of elapsed time attributable to one owner-authorisation wait.
>
> Compare this remediation experiment against the previous repair approach. Record whether it reduces newly introduced defects.
>
> Do not change the global governance policy or establish a new automatic repair-budget precedent.
>
> CO-4, CD-1, PO-2 and RT-3 remain unchanged.
>
> No candidate execution, executable verification, assurance admission, containment exceptions, legacy automation reactivation or merges into develop or main are authorised.
>
> Report through the mailbox.

### Outcome of the remediation experiment: CHANGES, BLOCKED (2026-12-29)

- **Phase 1, advisory proposals:** read-only Codex; no files modified (evidence `codex-009e-a1x-propose/`).
- **Phase 2, application:** proposals applied mechanically at `80de533` after operator evaluation. B2, S1 and N1 were accepted unchanged. B1 was accepted with one operator addition.
- **Phase 3, fresh Codex confirmation:** **CHANGES**, recorded verbatim in `009e-addendum-A1-experiment-confirmation-codex.md`. The review is not blind: it was exposed to the findings and the proposals, and the advisor and confirmer are the same provider.
  - **BLOCKING B1:** an exact `list` or `tuple` iterated after the failed `dict` check, but before the return, still passes every fixture. The operator's reviewer check doesn't catch it.
  - **SHOULD-FIX S1:** the operator's remediation record states C ≤ 2.52 × 10¹⁷. The true maximum is 2.52455616 × 10¹⁷, so the inequality is false. The normative binary64 text is correct.
  - **Resolved:** B2 and N1.
- **Per Phase 3, the work stops here.** No further repair. The addendum is **BLOCKED and NOT accepted**. Phase 4 did not trigger: **009e implementation is not authorised and not started.**
- **RF-002:** `docs/research/RF-002-repair-induced-specification-regression.md`. It covers the comparison and argues that B1 needs an owner decision about the form of evidence.
- **Publication:** the Phase 4 publication authority is held, because it sits under the GO-conditional phase. Remote `feature/009e-runtime-cycle` stays at `a2bb8c9`.

| State | Value |
|---|---|
| Brief `df40fd1` | Statically accepted, unchanged |
| **Addendum A1** | **BLOCKED.** Three confirmations, all CHANGES |
| Implementation, executable verification, admission, merge | None |
| CO-4, CD-1, PO-2, RT-3 | Unchanged |

## A1 B1/S1 resolution: owner clarification of the required assurance strategy (Z0, 2026-12-29)

**Classification:** this is a clarification of the required **assurance strategy**. It is **not** a security waiver and **not** a containment exception. The assurance limitation is accepted; the production safety requirement is not waived. Counters are not reset, and no precedent is set. Z0's message, verbatim:

> Owner decision: resolve B1 through structural correctness and proportionate assurance, rather than increasingly elaborate test instrumentation.
>
> Authorised: one narrowly bounded resolution of B1 and S1, followed by one independent static confirmation.
>
> B1
>
> Select option (a), with the following mandatory structural requirement:
>
> * The exact-type check must be the first operation involving raw, apart from argument binding.
> * Unsupported types must return the specified ConfigError immediately.
> * No inspection, iteration, conversion, copying or consumption of raw may occur before or within that rejection path.
> * Mapping processing occurs only after the exact-type check succeeds.
>
> Retain the existing black-box rejection tests and instrumented adversarial inputs.
>
> Explicitly acknowledge that these tests cannot observe every possible iteration over exact built-in lists and tuples.
>
> Independent source review must confirm the structural requirement, including the absence of intervening operations on the rejection path.
>
> Do not introduce line-tracing tests, additional AST gates or generic instrumentation frameworks.
>
> The assurance limitation is accepted; the production safety requirement is not waived.
>
> S1
>
> Use the exact integer maximum of 252,455,616,000,000,000 microseconds.
>
> Remove the inaccurate rounded representation and avoid redundant approximations elsewhere in the specification.
>
> Preserve the already accepted binary64 reasoning and integer digest requirements.
>
> Scope and review
>
> No other specification changes are authorised, except directly necessary status and evidence updates.
>
> Use one fresh independent static confirmation covering the two resolutions and any consequential regression.
>
> Record the owner decision as a clarification of the required assurance strategy, not a security waiver or a containment exception.
>
> If CHANGES, stop. No further repair is authorised.
>
> Publication
>
> Authorised to publish the currently held documentation history and the subsequent resolution and review outcome, regardless of verdict.
>
> Use ordinary fast-forward pushes only, following secret scans, scope checks and exact-SHA reconciliation.
>
> Preserve every failed verdict and ensure the current status is unambiguous.
>
> Conditional implementation
>
> If GO, the previous conditional implementation authority becomes effective without another owner intervention.
>
> Codex implements; Claude independently reviews correctness, craftsmanship and security.
>
> All existing implementation constraints and repair budgets remain unchanged.
>
> Implementation publication still requires separate authority.
>
> Research
>
> Extend RF-002 to distinguish:
>
> * Actual specification defects.
> * Inadequate test coverage.
> * Properties that cannot be fully observed through black-box testing.
> * Assurance mechanisms that introduce disproportionate complexity.
>
> Record the reviewer-proposed remediation experiment as one trial, not sufficient evidence of general effectiveness.
>
> CO-4, CD-1, PO-2 and RT-3 remain unchanged.
>
> No candidate execution, executable verification, assurance admission, containment exceptions, legacy automation reactivation or merges into develop or main are authorised.
>
> Report through the mailbox.

### Outcome of the owner-directed B1/S1 resolution: CHANGES (0 blocking), BLOCKED (2026-12-29)

- **Resolution:** `aea8413`, which follows the authority record `fbef2f2`.
- **Fresh Codex confirmation:** **CHANGES**, recorded verbatim in `009e-addendum-A1-b1s1-confirmation-codex.md`.
  - **BLOCKING:** none.
  - **B1:** the structural resolution is confirmed. The four-part requirement, the retained tests, the acknowledged limitation and the source-review obligation are all present.
  - **S1:** resolved. The value is exact, the approximations are removed, and the binary64 and integer-digest reasoning is intact.
  - **SHOULD-FIX:** E12's sentence "for the instrumented inputs, a rejection that happens only after consumption fails the test" overclaims, because `list.__iter__(raw)` bypasses the subclass hooks. The source review would catch it; the defect is in the description of what the tests establish. The sentence was first written by the operator in repair 1 (`94aecb5`). It went unflagged by two later confirmations, and the operator narrowed it, but did not remove it, at `aea8413`.
  - **NIT:** the status paragraph states its acceptance condition twice.
  - Scope stayed within B1, S1 and status updates. The record correctly says this is not a waiver or a containment exception.
- **Per Z0, the work stops.** The addendum is **BLOCKED and not accepted**. The conditional implementation authority did **not** take effect. **009e implementation is not started.**
- **Publication:** authorised regardless of verdict. Pushed as an ordinary fast-forward; the SHAs are in the push log.

| State | Value |
|---|---|
| Brief `df40fd1` | Statically accepted, unchanged |
| **Addendum A1** | **BLOCKED.** Four confirmations, all CHANGES; the last had 0 blocking findings |
| Implementation, executable verification, admission, merge | None |
| CO-4, CD-1, PO-2, RT-3 | Unchanged |

## A1 editorial correction and owner disposition (Z0, 2026-12-29)

**Classification:** this is an explicit **owner adjudication of non-blocking findings after specification convergence**. It is **not** another repair-budget extension, **not** a retrospective reviewer GO, **not** a security waiver and **not** a containment exception. It supersedes the requirement for a further comprehensive GO for A1 only, and does not change the global review policy. Z0's message, verbatim:

> The fourth confirmation establishes that no blocking findings remain. I am authorising a final, narrowly scoped editorial correction and owner disposition.
>
> 1. Editorial corrections
>
> * Delete the E12 sentence claiming that rejection after consumption necessarily fails the instrumented tests.
> * Qualify the adjacent description of subclass counters: they observe instrumented method calls, not every possible traversal. Direct base-class calls can bypass the instrumentation.
> * Remove the duplicate acceptance-status condition.
>
> Retain the mandatory structural production requirement, existing tests and independent implementation source-review obligation unchanged.
>
> Do not introduce replacement assurance claims, new tests, gates or architectural requirements.
>
> 2. Closure
>
> Perform one bounded independent diff confirmation that the editorial corrections have been applied and no substantive requirement has changed.
>
> Do not commission another comprehensive brief review.
>
> If the diff confirmation succeeds, I authorise owner acceptance of the corrected addendum, explicitly recording:
>
> * The original reviewer verdict remains CHANGES, with zero blocking findings.
> * The two non-blocking findings have been dispositioned by the owner.
> * This is not a retrospective reviewer GO, a security waiver or a containment exception.
>
> This decision supersedes the earlier requirement for a further comprehensive GO verdict for A1 only. It does not change the global review policy.
>
> 3. Implementation
>
> Following successful diff confirmation and recorded owner acceptance, proceed with the previously authorised 009e implementation.
>
> Codex implements; Claude independently reviews correctness, craftsmanship and security.
>
> All existing implementation scope, test-first requirements, deterministic gates, repair budgets and publication restrictions remain unchanged.
>
> 4. Evidence and publication
>
> Publish the corrected documentation and owner disposition following the established secret scan, scope and exact-SHA reconciliation procedures.
>
> Preserve all earlier findings and verdicts.
>
> Implementation publication still requires separate authorisation.
>
> 5. Research
>
> Record this as an explicit owner adjudication of non-blocking findings after specification convergence, rather than another repair-budget extension.
>
> CO-4, CD-1, PO-2 and RT-3 remain unchanged.
>
> No candidate execution, executable verification, assurance admission, containment exceptions, legacy automation reactivation or merges into develop or main are authorised.

### Outcome: diff confirmed; A1 accepted by owner disposition (2026-12-29)

- **Editorial corrections:** `7c55c8a`.
- **Bounded Codex diff confirmation:** **CONFIRMED**. All five items hold, and no problems were found (`009e-addendum-A1-editorial-diff-confirmation-codex.md`).
- **Owner acceptance of A1 at `7c55c8a`, recorded as Z0 required:**
  - The original reviewer verdict **remains CHANGES, with zero blocking findings**.
  - The two non-blocking findings have been **dispositioned by the owner**.
  - This is **not** a retrospective reviewer GO, a security waiver or a containment exception.
  - It supersedes the further comprehensive-GO requirement for A1 only, and does not change the global review policy.
- **009e implementation authority is now effective** (Z0 item 3). Codex implements; Claude reviews. All constraints are unchanged.

| State | Value |
|---|---|
| Brief `df40fd1` | Statically accepted (`7b7d63f`) |
| **Addendum A1 `7c55c8a`** | **Accepted by owner disposition.** Reviewer verdict CHANGES, 0 blocking. Not a reviewer GO. |
| Implementation | Authorised; starting (test-first) |
| Executable verification, admission, merge | None |
| CO-4, CD-1, PO-2, RT-3 | Unchanged |

## 009e implementation: STATIC ACCEPTANCE across all three dimensions (2026-12-29); STOPPED per Z0

| Step | Revision | Result |
|---|---|---|
| Assignment (exact inputs) | `a1c6864` | brief `df40fd1`, addendum `7c55c8a`, components pinned |
| Tests first (Codex) | `18370d7` | `test_cycle.py`, E1–E12 |
| Production code (Codex) | `b90b049` | `ports.py`, `config.py`, `cycle.py`, `adapters/fakes.py` |
| Operator deterministic gates | `06365ac` | 0 findings (AST only, self-tested) |
| Claude Goldfish correctness | `009e-code-round1-claude-correctness.md` | **GO**: 0 blocking, 0 should-fix, 3 nits |
| Claude Goldfish security | `009e-code-round1-claude-security.md` | **GO**: 0 blocking, 2 should-fix, 3 nits |
| Claude Goldfish craftsmanship | `009e-code-round1-claude-craftsmanship.md` | **GO**: 0 blocking, 4 should-fix, 8 nits |

- **First-pass static acceptance.** 0 of the 1 authorised repair rounds were used.
- **The mandatory source reviews were confirmed by all three reviewers:**
  - A1.3 structural requirement: `config.py:74–79`;
  - A1.5 timestamp-arithmetic inventory: no duration is added to or subtracted from an instant.
- **Per Z0's stop conditions, the work stops here.** The non-blocking findings are **not repaired**; they are left for Z0's disposition. The most material are:
  - **security S1:** `_persist` treats any non-`StoreConflict` reply as an acknowledgement (`cycle.py:143–146`);
  - **security S2:** the `acquire` result is not checked to be a `Lease`;
  - **craftsmanship S1:** the `type(x) is C` narrowing idiom and static type checkers (`@final`);
  - **craftsmanship S2:** `_State` is a positional 3-tuple;
  - **craftsmanship S3:** `StartReason` is a `Literal` while `HaltReason` is an `Enum`;
  - **craftsmanship S4:** the `_policy_error` oracle is untested.
- **Status:** static GO only. **No** executable verification (the tests have never been run), **no** assurance admission, **no** merge.
- The implementation is **not published**. It needs separate authority, and the review records share the branch with it, so they are not published either.
- RT-3 stays open until 009e is accepted. CO-4, CD-1 and PO-2 are unchanged.

## Z0, 2026-12-29: security remediation (S1, S2), deferred findings, publication (verbatim)

> The first-pass static GO for 009e at 85904b9 is acknowledged. Preserve all three original verdicts and the zero-repair first-pass acceptance in the research metrics.
>
> 1. Security remediation
>
> Authorised: one narrowly scoped security remediation increment addressing S1 and S2.
>
> These are owner-prioritised should-fix findings, not retrospective blocking findings.
>
> Codex implements; Claude independently reviews correctness, security and craftsmanship.
>
> For S1:
>
> * Accept only the explicitly specified successful persistence acknowledgement.
> * Handle StoreConflict according to the existing contract.
> * Reject unexpected or malformed responses without treating them as successful persistence.
> * Ensure that an unrecognised acknowledgement cannot lead to runner invocation, advancement of runtime state or a false success report.
> * Do not claim that acknowledgement validation proves actual durable persistence.
>
> For S2:
>
> * Validate the acquisition result against the existing port contract.
> * Handle Busy explicitly.
> * Establish that a returned Lease satisfies the applicable boundary requirements before undertaking governed work.
> * Reject malformed or unexpected acquisition results.
> * Preserve the lease lifecycle and release guarantees. Do not attempt to release an unvalidated lease token.
>
> Add targeted acceptance tests before modifying production code. Include positive controls, malformed responses and assertions that prohibited downstream actions do not occur.
>
> Do not execute candidate code or tests.
>
> If either fix requires a substantive change to the accepted port contract, stop and escalate before implementation.
>
> 2. Remaining findings
>
> Defer the craftsmanship findings and nits as individually tracked obligations, with source locations and rationale.
>
> For the string-versus-enum mismatch, establish whether it can affect runtime behaviour.
>
> For the untested helper, establish whether its behaviour is covered indirectly by existing acceptance criteria.
>
> Escalate either finding if it presents a material correctness or security concern. Do not silently expand the remediation scope.
>
> 3. Review and publication
>
> Obtain one bounded independent static review covering the security remediation and its impact on previously accepted 009e behaviour.
>
> If CHANGES, stop and escalate. No additional repair is authorised.
>
> If GO, publication of the complete implementation history, original review records, security remediation and confirmation is authorised, following:
>
> * Secret scans.
> * Deterministic scope and architecture checks.
> * Exact-SHA evidence reconciliation.
> * Ordinary fast-forward push only.
> * Explicit documentation of outstanding obligations and verification status.
>
> Preserve 85904b9 as the original first-pass static acceptance record. Do not rewrite history.
>
> If the remediation does not achieve GO, hold publication and report.
>
> 4. Mailbox infrastructure
>
> Record the theseus-worker connection failure as an operational incident.
>
> Continue using the authorised fallback client. Do not restart the worker, reactivate legacy automation or change infrastructure configuration without separate authority.
>
> 5. Research metrics
>
> Distinguish:
>
> * First-pass implementation acceptance.
> * Owner-prioritised security hardening.
> * Mandatory defect repairs.
> * Deferred craftsmanship obligations.
> * Static assurance versus demonstrated runtime correctness.
>
> 6. Stop conditions
>
> Stop after security remediation review and authorised publication, or earlier if a blocker emerges.
>
> CO-4, CD-1 and PO-2 remain unchanged. RT-3 must not be represented as executably verified or independently admitted.
>
> No candidate execution, executable verification, assurance admission, containment exceptions, legacy automation reactivation or merges into develop or main are authorised.
>
> Report exact SHAs, review verdicts, deferred obligations and publication status through the mailbox.

### Outcome: R1 security remediation STATICALLY ACCEPTED (GO ×3), 2026-12-29

| Step | Revision | Result |
|---|---|---|
| Authority recorded (verbatim) | `1fbd8d7` | — |
| R1 specification; deferred obligations; mailbox incident | `b9c5063` | No change to the port contract (R1.1). Neither DO-03 nor DO-04 is material, so neither is escalated |
| R1 tests first (Codex) | `84a766d` | `test_cycle_hardening.py`: E13 and E14 |
| R1 production change (Codex) | `f900338` | `cycle.py` only, +14/−0 |
| Operator deterministic gates | `6b2c7bf` | 0 findings. Scope is exactly `cycle.py` and the new test file. Everything else is byte-identical to `b90b049` and `18370d7` |
| Claude Goldfish correctness | `009e-r1-review-claude-correctness.md` | **GO**: 0 blocking, 0 should-fix, 2 nits |
| Claude Goldfish security | `009e-r1-review-claude-security.md` | **GO**: 0 blocking, 0 should-fix, 3 nits. S1 and S2 are confirmed fixed |
| Claude Goldfish craftsmanship | `009e-r1-review-claude-craftsmanship.md` | **GO**: 0 blocking, 0 should-fix, 6 nits |

- **All three reviewers confirmed both mandatory obligations by source reading:**
  - **R1 conformance:**
    - acquisition is classified before any attribute access and rejected before the `try`, with no release;
    - the acknowledgement is classified by type, then by field types, before equality;
    - at all four commit points there is no runner call, no later append, no `StartOk` and no `Ran`, and exactly one release.
  - **Unchanged E1–E12 behaviour for a conforming store:** no test double in `test_cycle.py` is rejected. R1 adds no `datetime` or `timedelta` expression and no `+` or `-`.
- **`85904b9` stays the original first-pass static acceptance record.** No history has been rewritten.
- **The 11 R1 nits are deferred** as DO-18 to DO-28. DO-22 records a fail-closed departure from the letter of R1 for `object.__new__(Lease)`.
- **Status:** static GO only. There has been no executable verification, no assurance admission and no merge. RT-3 is **not** executably verified or independently admitted. CO-4, CD-1 and PO-2 are unchanged.
- **Publication** is authorised by Z0 item 3 on GO, after the required checks. It is recorded under § R1 publication below.

### R1 publication: verification status and outstanding obligations (Z0 item 3)

**Published:**
- the complete 009e implementation history from `a1c6864` to this record;
- the original first-pass reviews and acceptance (`85904b9`);
- the R1 authority, specification, tests, change, gates and review.

The push is an ordinary fast-forward of `feature/009e-runtime-cycle` from `648a7a7`. History was not rewritten.

| Item | Status |
|---|---|
| 009e implementation (`b90b049`, `18370d7`) | **Static acceptance** at `85904b9`: GO ×3, first pass, 0 repairs |
| R1 security hardening (`f900338`, `84a766d`) | **Static acceptance**: GO ×3 (`2b6e535`) |
| Executable verification (any test run) | **None.** No test has ever been executed. Not authorised before 0A.R |
| Assurance admission | **None** |
| Merge into develop or main | **None**; not authorised |
| RT-3 | Addressed in design by § Configuration boundary. **Not executably verified and not independently admitted** |
| CO-4, CD-1, PO-2 | Unchanged and open (brief `df67960`) |
| I1-F1 / containment | Unchanged; no exception |
| Deferred obligations | DO-01–DO-28 (`docs/increments/009e-deferred-obligations.md`): 4 should-fix and 24 nits. All non-blocking and open |
| Mailbox incident | `docs/incidents/2026-12-29-mailbox-mcp-connection-failure.md`: open; the fallback client is in use |
