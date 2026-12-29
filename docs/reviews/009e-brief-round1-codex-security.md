# 009e brief review round 1 — Security (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the brief at `88ce0a0`, the 009e approval record, the 009-R2 approval record (which did not contain the cited items 7–8; the operator's input error, raised as security N1 and craftsmanship N2), the 009d brief, the four components at their pinned revisions, the integration record, FP-001 and the baseline. Commands run (audited): read-only only. Tokens: 19,555. Run 2026-12-29T00:10:43Z�2026-12-29T00:12:07Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r1/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Security, round 1

**Three blocking findings.** The proposed design has sound write-ahead intent, but the persistence contract, configuration binding and collection boundaries need tightening before implementation.

Static review only. No code or tests were executed.

## BLOCKING

### B1 — Lease fencing and append preconditions are not explicitly atomic

**Evidence:** `brief.md:70–78, 87–98, 116–120, 153`.

The contract requires atomic append, current-lease checking and head comparison, but does not explicitly require all three to constitute one indivisible operation relative to lease acquisition, expiration and competing appends.

**Failure scenario:** A holder checks its lease and expected head, then stalls. Its lease expires. A successor acquires the lease and records a recovery crash. The original holder resumes and commits its previously checked outcome. Atomic record writes alone do not prevent this interleaving.

There is also no explicit requirement that releasing an expired lease cannot invalidate its successor.

**Required repair:** Specify a single atomic commit point covering current lease identity, expected length/head and record insertion. Require fresh, store-scoped lease identities, irrevocable invalidation and release conditional on matching ownership. Define acquisition as granting a fresh lease, so an assignment already present on acquisition necessarily predates that lease. Extend E9 with an interleaved stale-writer and stale-release case.

### B2 — RT-3 claims stronger integrity than the specified binding provides

**Evidence:** `brief.md:109–115, 129–138, 150`.

The cycle hashes a caller-supplied configuration, subsequently invokes external ports, and then uses that configuration again. Neither the construction provenance nor the stability of the checked values follows from digest equality.

**Failure scenario:** A valid configuration matches `Started.config_digest`. A control-source callback changes the shared roster or attempt bound after the check. `next_step` uses different values from those hashed. The cycle can launch under an unrecorded configuration despite line 137 promising a halt.

Furthermore, `start` accepts an already typed configuration without specifying how it satisfies the constructor-only requirement. The canonical encoding and duration representation are unspecified, so independently conforming implementations can produce incompatible digests.

**Required repair:** Define one owned, constructor-validated configuration snapshot for binding and use, including at `start`. Specify the exact external schema, duration grammar and deterministic digest encoding, preserving all typed values without precision loss. Limit the claim to detecting differing encoded values at the binding check under explicit trusted-process and trusted-store assumptions. Retain the existing disclaimer about arbitrary in-process code. Extend E6 accordingly.

### B3 — FP-001 is not enforced before every collection read or durable recovery

**Evidence:** `brief.md:55–58, 109–115, 129–131, 151`.

The port annotations and E7 do not establish the required first-read guards. Routing controls are merged before the router receives them. Policy controls are obtained only **after** recovery has already been permitted to append.

**Failure scenarios:**

- A hostile routing tuple subclass hides a quarantine during merging. The resulting ordinary tuple passes the router’s exact-type guard and permits the quarantined provider.
- A store supplies a tuple subclass that presents different records during digest inspection and ledger replay. The ledger guard cannot protect earlier application-level reads.
- An abandoned assignment exists and `policy_controls()` returns a generator. Recovery appends a crash before the coordinator raises `TypeError`, contradicting E7’s no-append guarantee.

**Required repair:** Require exact-tuple checks before any inspection, indexing, iteration, truth testing or merging of each store read and both control collections. Obtain and validate both control snapshots before recovery writes, and reuse those snapshots. Specify the permitted concrete mapping/list inputs and single-snapshot procedure for `load_config`, excluding hostile subclasses before traversal. Add FP-001’s generator, iterator, list and instrumented tuple-subclass denial cases at applicable boundaries, including an open-assignment case.

## SHOULD-FIX

### S1 — The clock acceptance predicate is insufficiently precise

**Evidence:** `brief.md:57, 100–102, 112, 117–119, 134, 154`.

“Exact aware UTC” does not unambiguously specify the intersection of the accepted component predicates. Routing requires exact `datetime`, `tzinfo is timezone.utc` and year 2000–9999 (`components/routing.py:155–160`). The ledger accepts a broader timezone representation (`components/ledger.py:180–187`).

**Failure scenario:** A named zero-offset timezone passes an offset-based runtime check but produces a routing rejection instead of `Halted(clock_regression)`. A pre-2000 reading at `start` can likewise reach ledger rejection.

Specify the common exact predicate, checking types before invoking timezone behaviour or comparing instants. Apply it explicitly to `start`, recovery and both cycle readings. Add denial cases for datetime subclasses, custom timezone objects, named zero-offset timezones and out-of-range years.

### S2 — Outcome construction and rejection handling are underspecified

**Evidence:** `brief.md:56, 116–123, 147–148`.

The accepted `ledger.append` returns either an extended log with facts or `Rejected`. The brief does not define the rejected-result path or explicitly state how the post-assignment log and anchor become the basis for outcome persistence.

**Failure scenario:** A scripted reviewer returns `ok` without a verdict. The ledger rejects the outcome. Alternatively, constructing the outcome against the original read log produces a rejection because that log lacks the newly appended assignment. Neither case has a specified cycle result.

Require successful ledger construction and acknowledged durable assignment append before invoking the runner. Construct the outcome from the acknowledged extension, bind its identity to the assigned event, and define fail-closed handling of invalid runner results and ledger rejections. `Ran` must require acknowledged outcome persistence.

### S3 — Routing-history merge lacks deterministic equal-time semantics

**Evidence:** `brief.md:93, 113–115, 149, 154`.

Equal timestamps are explicitly permitted. Routing replay is order-sensitive.

**Failure scenario:** A quota outcome and `ProviderReturned` share an instant. Applying the return before the cooldown produces `stale_return`; applying it afterwards immediately restores eligibility. Both orders satisfy “merged in time order.”

Specify deterministic tie ordering, preserve source ordering, and prevent malformed or out-of-order external controls from being silently repaired through sorting. Add an equal-instant acceptance case.

### S4 — E8’s import restriction conflicts with required functionality

**Evidence:** `brief.md:51–58, 130–134, 152`.

The application-only allowlist of components and `typing` excludes the standard-library facilities needed for digest construction, datetime validation and typed result definitions.

**Failure scenario:** An implementation using `hashlib.sha256` fails its own mandatory boundary probe. A broad relaxation to permit arbitrary standard-library imports would admit prohibited I/O capabilities.

Specify a narrow positive allowlist of required pure modules and port dependencies. Retain explicit exclusion of live adapters, real I/O and `theseus.coordinator`.

## NIT

### N1 — The supplied earlier approval does not contain the cited items

**Evidence:** `brief.md:10, 30–34`.

The supplied `approval-2026-12-28.md` quotes items 2–5 and 9, but not items 7–8. The runtime scope and prohibitions are consistent with the user-supplied authority, but the quoted provenance cannot be independently verified from that file.

**Failure scenario:** A later reviewer relying solely on the cited approval cannot establish the complete scope restriction. Correct the evidence reference or include the missing extract.

## Security conclusions

- The intended write-ahead sequence correctly places assignment persistence before runner invocation.
- Recovery records a crash without inferring success. The accepted ledger prevents a second outcome closing an already closed assignment, provided the persistence contract enforces the required atomicity.
- The residual risk of a stale real runner continuing to act is explicitly acknowledged and appropriately deferred.
- The fake-only scope, prohibition of unattended dispatch and publication, and preservation of accepted components are appropriate. No real adapter or additional execution authority is needed to repair these findings.

The three blocking issues can be addressed within the authorised brief repair. Implementation remains unauthorised.

VERDICT: CHANGES
