# 009e brief review round 1 — Craftsmanship (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the brief at `88ce0a0`, the 009e approval record, the 009-R2 approval record (which did not contain the cited items 7–8; the operator's input error, raised as security N1 and craftsmanship N2), the 009d brief, the four components at their pinned revisions, the integration record, FP-001 and the baseline. Commands run (audited): read-only only. Tokens: 19,424. Run 2026-12-29T00:10:43Z�2026-12-29T00:12:07Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r1/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Craftsmanship

**Round 1 · Independent static review · Codex**

The proposed increment is appropriately small in operational scope. The four ports represent genuine boundaries, the fakes belong in the adapter ring, and the accepted components can remain unchanged. The brief needs one repair before implementation. Several contracts currently require the coder to invent observable behaviour, and one acceptance criterion contradicts the proposed architecture.

## BLOCKING

### B1 — E8 makes the specified implementation impossible

**Evidence:** `brief.md:51–64, 127–134, 152`; craftsmanship baseline §§1–3.

E8 permits application imports only from components and `typing`. The application needs standard-library facilities for UTC datetimes, duration construction, SHA-256 and frozen result records. The fake clocks also need datetime facilities.

**Failure scenario:** A straightforward implementation imports `hashlib` to implement `digest` and `dataclasses` to define `Ran`. It fails E8 despite implementing the brief correctly. Avoiding those imports encourages indirect dependencies on component internals.

**Required repair:** Specify a narrow pure-standard-library allowlist for each new module, identify the ports module, and permit the necessary inward imports between application modules. Keep the prohibitions on concrete adapters and ambient I/O.

### B2 — RT-3 lacks a reproducible external contract

**Evidence:** `brief.md:129–138, 150`; craftsmanship baseline §§2–4.

The brief leaves unspecified the configuration mapping structure, permitted keys, treatment of extra keys, exact duration grammar, canonical encoding and digest representation. E6 nevertheless requires a literal digest.

**Failure scenario:** Two implementations accept identical typed configurations. One encodes cooldown as integer microseconds and the other as an ISO-8601 string. Both satisfy the stated canonical-encoding requirement but produce different digests. A log started by one implementation halts under the other.

The claim that *any* mutation makes the digest differ also exceeds the stated mechanism. A configuration mutated before `start` can have its mutated values recorded as the original digest.

**Required repair:** Fix the external schema and canonical byte encoding, including duration representation, and supply a literal acceptance vector. Scope the integrity claim to comparison with the configuration recorded at start. Retain constructor-owned domain validation and the documented in-process trust limitation.

### B3 — The persistence and result contracts omit required branches

**Evidence:** `brief.md:55–56, 106–123, 134`; `components/ledger.py:603–650`; craftsmanship baseline §3.

The accepted `ledger.append` returns either an extended log with facts or `Rejected`. The brief describes `record_of(event)` without defining how to obtain the expected anchor, advance the local log after successful persistence, or handle a rejected proposal. `start` has no declared result type or specified busy, conflict and already-started outcomes.

**Failure scenario:** A reviewer runner returns `ok` without a verdict. The ledger rejects the proposed outcome. The cycle cannot return `Ran`, and neither of its specified halt reasons describes this case. One coder might raise an exception, another might invent a halt reason, and another might incorrectly record a crash.

**Required repair:** Define the public result unions, reason vocabularies and failure contract for `start` and `run_once`. Specify how successful ledger extensions supply the record, updated log and anchor for subsequent writes. State how ledger rejection and existing-log errors are handled without duplicating ledger validation.

### B4 — Routing-history composition is underspecified and conflicts with E7

**Evidence:** `brief.md:58, 113–115, 149–151`; `components/routing.py:185–202, 218–250`.

The router deliberately replays tuple order. The brief requires a time-ordered merge without specifying equal-time precedence, preservation of control ordering or treatment of malformed controls. Policy controls are obtained after recovery, although E7 requires invalid control containers to cause no append.

**Failure scenario:** A quota outcome and `ProviderReturned` have the same timestamp. Cooldown first restores the provider. Return first produces `stale_return`. Both histories satisfy the brief's time-order requirement.

Separately, an abandoned assignment followed by a non-tuple policy-control result causes step 4 to persist a crash before step 5 raises `TypeError`, contradicting E7.

**Required repair:** Specify one deterministic merge contract, including ties and preservation of supplied control order. Capture and check both control containers before recovery if E7's no-append guarantee is retained. Leave eligibility and control validity decisions with the accepted components.

## SHOULD-FIX

### S1 — `run_once` needs explicit cohesive decomposition

**Evidence:** `brief.md:102–125`; craftsmanship baseline §§4–5.

**The step list does not fit one literal function within the complexity maximum.** Even excluding history construction and ledger rejection handling, a direct implementation has the following conservative McCabe estimate.

| Decision | Increment |
|---|---:|
| Function entry | 1 |
| Busy, empty log, digest mismatch | 3 |
| Initial clock failure | 1 |
| Recovery needed and recovery conflict | 2 |
| Coordinator hold | 1 |
| Assignment conflict | 1 |
| Runner exception | 1 |
| Final clock failure and outcome conflict | 2 |
| **Total** | **12** |

The maximum is 8. Additional validation and history iteration increase it further.

**Failure scenario:** A coder translates steps 0–8 directly into a lease-protected `try/finally`. The implementation follows the numbered algorithm yet exceeds §5 before completing all required error handling.

**Repair:** State that the list specifies orchestration order. Require cohesive helpers for loading and binding durable state, recovery, history composition, checked persistence, and runner completion. Keep lease ownership and high-level sequencing visible in `run_once`. No new framework or port is needed.

### S2 — E9 describes an unreachable cycle entry state

**Evidence:** `brief.md:73–77, 87–93, 108, 153`.

`run_once` always acquires a lease. Acquisition returns `Busy` while another lease remains valid. There is no operation through which `run_once` can resume using the lease that originally wrote an existing open assignment.

**Failure scenario:** A coder introduces lease injection, reentrant acquisition or additional ownership metadata solely to satisfy E9's same-lease cycle test. This enlarges the increment and may undermine the exclusive-acquisition contract.

**Repair:** Express active ownership through an existing valid lease and a competing cycle receiving `Busy`. Test abandonment after release or expiry and exactly-once recovery through subsequent cycles. No additional ownership mechanism is necessary under the current acquisition model.

### S3 — Runner exception handling conflicts with the baseline

**Evidence:** `brief.md:56, 62, 117, 148`; craftsmanship baseline §3.

The brief requires an application-level catch of any runner exception. The baseline prohibits broad exception handling outside an adapter boundary and reserves exceptions for programming errors and broken invariants.

**Failure scenario:** A `TypeError` caused by a defective scripted runner is silently converted into a durable crash and charged against the increment's attempt budget.

**Repair:** Identify the precise runner boundary responsible for translating failures, specify the exception contract and align E4 with it. Keep unexpected application defects distinguishable from expected execution failures.

## NIT

### N1 — Placement and naming of port types could be clearer

**Evidence:** `brief.md:51–60, 104–106`.

The heading places ports in the application ring, while baseline §1 distinguishes the ports ring from application use cases. No file is named for the protocols or their shared transport types.

**Failure scenario:** A coder places `Lease`, `RunResult` and the protocols in `cycle.py`, forcing fakes to import the use-case module and making the intended dependency probe difficult to express.

**Repair:** Name the ports module and assign its protocols and shared boundary values explicitly. It can reside under the application package while retaining inward-only dependencies.

### N2 — Approval attribution cannot be independently verified from the supplied copy

**Evidence:** `brief.md:10, 31`; `approval-2026-12-28.md`.

The supplied December 28 record quotes items 2–5 and 9. Items 7–8 are absent.

**Failure scenario:** A later reviewer following the brief's authority reference cannot verify the quoted scope against that file.

**Repair:** Point to the complete approval record or include the missing excerpt. I assessed minimality against the item 7 wording supplied in the brief and the user's stated item 8 restrictions.

## Scope assessment

The proposed fake-only runtime cycle, exclusive acquisition, write-ahead assignment, recovery and configuration binding are coherent with the stated authority. I found no justification for adding a real store, scheduler, live runner, entry point, new domain abstraction or component modification. The repair should clarify existing contracts and remove contradictory acceptance requirements while preserving that scope.

VERDICT: CHANGES
