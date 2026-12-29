# 009e brief review round 1 — Correctness (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the brief at `88ce0a0`, the 009e approval record, the 009-R2 approval record (which did not contain the cited items 7–8; the operator's input error, raised as security N1 and craftsmanship N2), the 009d brief, the four components at their pinned revisions, the integration record, FP-001 and the baseline. Commands run (audited): read-only only. Tokens: 23,671. Run 2026-12-29T00:10:43Z�2026-12-29T00:12:07Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r1/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review · Round 1 · Correctness and readiness

**CHANGES.** The brief captures Z0’s intended scope, but it is not yet implementable without making consequential decisions about persistence, recovery, routing and configuration.

Static review only. No code or tests were executed.

## BLOCKING

### B1 — The ledger-to-store transaction is underspecified

**Evidence:** `brief.md:55, 108–123`

The cycle references `facts`, `anchor` and `record_of(event)` without establishing how they are obtained. The accepted ledger exposes:

- `fold(log) -> Facts`
- `append(log, event) -> tuple[tuple[Record, ...], Facts] | Rejected`
- `verify_internal(log) -> IntegrityOk | IntegrityError`

`ledger.append` neither persists a record nor returns an `AnchorOk`. There is no `record_of` operation.

**Failure scenario:** An implementation constructs the assignment record from the initial log, persists it, then constructs the outcome using that same log. The ledger rejects the outcome because the supplied history contains no open assignment. Alternatively, reusing the initial anchor causes every outcome persistence attempt to conflict.

**Required repair:** Specify the initial fold before accessing projected facts, construction of the expected anchor, extraction of the new record, and advancement of both log and anchor after each successful append. Define handling of `Rejected` and propagated ledger errors, including lease cleanup.

### B2 — Recovery ownership cannot be established or tested as written

**Evidence:** `brief.md:73–78, 87–98, 108, 114, 153`

The abandonment predicate requires comparing the current lease with the lease that appended `Assigned`. Neither `Assigned` nor `OpenAssignment` contains a lease identity, and the store port exposes no ownership lookup.

The exclusive acquisition contract provides a simpler sufficient argument. A newly acquired lease cannot own an assignment already present when it reads the log, provided acquisition always creates a fresh epoch. E9 nevertheless requires a same-lease recovery case that `run_once()` cannot enter through its specified interface.

**Failure scenario:** An implementer attempts to retrieve an epoch from `facts.open_assignment`, or adds an unapproved ownership field to `Assigned`. Another implementation treats every open assignment as abandoned without establishing why this is safe.

**Required repair:** Explicitly establish fresh acquisition and the ownership inference for assignments present at the initial read. Specify E9 through reachable public operations, including an active holder, a competing `Busy` acquisition, expiry and subsequent recovery. Define stale release as unable to invalidate a successor lease.

### B3 — Routing history has no deterministic, integrity-preserving merge contract

**Evidence:** `brief.md:58, 113–115, 149, 151`

The accepted router replays an exact tuple in supplied order. `ProviderReturned` requires an active cooldown, and decreasing timestamps are rejected. The brief says only to merge in time order.

**Failure scenarios:**

- A quota outcome and `ProviderReturned` share timestamp `T`. Cooldown first permits the return. Return first yields `stale_return`.
- Sorting a regressing control history silently repairs an input the router would reject.
- Consuming a generator or hostile tuple subclass during merging bypasses the exact-tuple boundary before `routing.choose` sees it.
- An unknown control lacks `.at`, so the merge raises instead of preserving a defined rejection.

**Required repair:** Define exact-container checks before consumption, source-order preservation, equal-instant precedence, malformed-input handling and the exact tuple delivered to `next_step`. Preserve the router’s validation authority.

### B4 — Recovery ordering contradicts the controls acceptance criterion

**Evidence:** `brief.md:93–97, 113–115, 151`

Policy controls are first fetched at step 5, after recovery has already appended an outcome. E7 requires non-tuple controls to raise `TypeError` with nothing appended. Its pause case also requires no append.

**Failure scenario:** The log contains an abandoned assignment and `policy_controls()` returns a list. Step 4 durably records a crash. Step 5 raises `TypeError`. The implementation followed the cycle and failed E7.

**Required repair:** Establish when both control containers are obtained and checked. Explicitly distinguish recovery writes from dispatch writes under a valid pause, preserving Z0’s requirement that abandoned assignments receive recorded crashes. Give E7 separate fixtures for these cases.

### B5 — RT-3 lacks a reproducible configuration and digest contract

**Evidence:** `brief.md:129–138, 150`

The external key structure, duration grammar, canonical encoding and digest input bytes are unspecified. E6 requires an independently established literal digest.

The claim that *any* in-process mutation causes a digest mismatch also exceeds what a single comparison at step 1 establishes.

**Failure scenario:** Two implementations encode the same cooldown as integer microseconds and an ISO-8601 string respectively. Both satisfy the prose and produce different durable configuration identities. A configuration mutated by a subsequent port call after the comparison can also reach `next_step` unchecked.

**Required repair:** Specify the accepted mapping, exact duration representation, canonical byte encoding and literal digest fixture. Align the mutation claim with the actual binding guarantee and trusted-process assumption. Preserve constructor-owned domain validation.

### B6 — Startup and failure paths are incomplete

**Evidence:** `brief.md:55–57, 102, 108–123, 134`

`start` has no result contract for success, `Busy`, nonempty history, invalid clock or append conflict. The cycle also leaves invalid runner results and ledger proposal rejection undefined.

The accepted ledger requires reviewer `ok` to carry a verdict and forbids verdicts otherwise.

**Failure scenario:** A scripted reviewer returns `RunResult("ok", None)`. `ledger.append` returns `Rejected(missing_verdict, facts)`. The brief supplies no result or exception behavior, and the assignment remains open. Implementations can disagree about whether to halt, crash, raise or claim completion.

**Required repair:** Define the complete startup result contract, normal outcome field construction, invalid runner-result behavior, ledger rejection behavior and lease cleanup on exceptional exits. Preserve ledger validation rather than duplicating it.

### B7 — E8 forbids dependencies required by the brief itself

**Evidence:** `brief.md:51–58, 102, 129–134, 152`

E8 permits application imports only from components and `typing`. The specified runtime needs standard-library datetime types, SHA-256 computation and a canonical encoding implementation. The existing coordinator also imports `dataclasses` and `datetime`.

**Failure scenario:** A compliant implementation imports `hashlib` to implement the required digest and fails E8. An implementation applying the probe across the existing application ring fails on the accepted coordinator.

**Required repair:** Define the probe’s file scope and permit the required pure standard-library dependencies while retaining the prohibited I/O and provider boundaries.

## SHOULD-FIX

### S1 — Make the clock predicate exact and consistent across components

**Evidence:** `brief.md:57, 102, 112, 117, 134, 154`

Routing requires an exact `datetime`, `tzinfo is timezone.utc` and a year of at least 2000. Ledger validation accepts a somewhat broader zero-offset timezone representation.

**Failure scenario:** A named zero-offset timezone passes a generic aware-UTC check but subsequently produces `routing.Rejected(invalid_now)` instead of the promised `Halted(clock_regression)`. A pre-2000 startup instant reaches ledger rejection.

Specify the shared accepted clock representation, including startup. Add denial fixtures for noncanonical zero-offset timezones and out-of-range years. Retain the explicit prohibition on clamping and normalisation.

### S2 — Strengthen recovery and fencing evidence

**Evidence:** `brief.md:95–98, 147–148, 153`

E3 and E9 do not establish a complete recovery replay fixture. A successful recovery can immediately launch another assignment, making the next cycle’s open-assignment state ambiguous.

**Failure scenario:** An implementation retries despite the recovered crash exhausting the attempt budget. A test checking only that one crash exists can miss this.

Use an explicit attempt bound and assert the resulting policy decision, complete durable sequence and runner call log. Include a recovery append conflict followed by successful recovery, and a stale release after successor acquisition.

### S3 — Isolate cooldown ingestion from policy and role transitions

**Evidence:** `brief.md:113, 149`

E5 lacks the failover budget and intervening outcomes necessary to establish its expected routing decisions. It also omits `auth`.

**Failure scenario:** With `failover_bound=1`, the first quota produces `Wait(failover_exhausted)` before routing. If beta succeeds, the next assignment is a reviewer and alpha is excluded because it previously coded.

Use independently seeded histories or explicit retry outcomes and sufficient budgets. Cover both `quota` and `auth`, inclusive expiry, early return and the `timeout` negative control.

### S4 — Define regression and conflict postconditions against concurrent recovery

**Evidence:** `brief.md:82–83, 117–120`

The statement that an assignment stays open after an outcome conflict is unconditional.

**Failure scenario:** A lease expires during execution. Its successor records the recovery crash before the stale runner returns. The stale append conflicts, but the assignment is already closed.

Specify that the failing cycle records no outcome and that subsequent recovery depends on the durable state observed under a fresh lease.

## NIT

### N1 — Clarify lease cleanup wording

**Evidence:** `brief.md:108`

`Busy` provides no lease to release. A literal unconditional cleanup could attempt to release the sentinel. State that every successfully acquired lease is released on all exits.

### N2 — Distinguish record fidelity from payload bytes

**Evidence:** `brief.md:55, 78`

`read` returns `tuple[Record, ...]`, while the fidelity clause describes returning bytes. A payload-only implementation would discard sequence, previous digest and record digest. Specify preservation of the complete records, including their exact payload bytes.

## Acceptance-test readiness

| Test | Assessment |
|---|---|
| E1 | Adequate lifecycle and held-cycle denial once startup is defined. |
| E2 | Adequate write-ahead pair. Assert the actual stored assignment as well as length. |
| E3 | Incomplete recovery and attempt-budget oracle. |
| E4 | Useful pair. Requires explicit subsequent recovery evidence. |
| E5 | Underdetermined policy and routing fixtures. |
| E6 | Literal oracle cannot be established from the current encoding specification. |
| E7 | Contradicts recovery ordering. |
| E8 | Positive control conflicts with required imports. |
| E9 | Same-lease case unreachable through the specified cycle. |
| E10 | Sound core pair. Expand exact-instant denial coverage. |

## Z0 incorporation

- **Roles:** Correctly incorporated.
- **Persistence:** Real adapter correctly deferred. The contract needs the transaction and ownership clarifications above.
- **Recovery:** Required crash and idempotency intent present. Operational ownership and replay evidence remain incomplete.
- **Clock:** Halt-on-regression and prohibition on normalisation are explicit.
- **Prerequisites:** The four pinned revisions and digests match `integration.md` for `b992627`. Later accepted prerequisite incorporation is expressly required. Branch ancestry was not independently verified.
- **Scope:** Fake-only runtime, no live execution, unattended dispatch or publication, and no component changes are preserved. Implementation remains unauthorised.

The repairs are confined to the brief, its port contracts and acceptance evidence. No expansion into real adapters or changes to accepted components is required.

VERDICT: CHANGES
