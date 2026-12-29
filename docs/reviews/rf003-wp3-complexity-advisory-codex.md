# RF-003: WP3 complexity advisory, Codex Goldfish (verbatim)

- **Assessor:** Codex (`codex exec -s read-only`), a fresh, stateless, read-only advisory session in the worktree at `48ef25b` (WP2/WP3 frozen). The author of WP3 (Claude, operator) is a different provider.
- **Nature:** an **advisory assessment, not a review verdict.** It changes no earlier verdict. Every WP2/WP3 verdict remains CHANGES.
- **Authority:** Z0 reassessment §2.
- **Exposure:** the prompt (sha256 `5d859390e9f9aa4e6902d3ffb063a6a331591e04ad772b8d6a3279387aab6865`, kept in the evidence store) quoted Z0's instruction verbatim and named the WP3 files, the reviews and the accepted-architecture sources. No operator conclusions were given.
- **Command audit:** read-only commands only (`cat`, `sed`, `grep`, `ls`, `wc`, `find`, read-only `git`). No repository file, container, package manager or network operation was executed.
- **Tokens used:** 58,786.

The assessment follows verbatim.

---

# RF-003 — Advisory assessment of WP3 complexity

**Assessment basis:** `docs/0ar-interim-preparation` at `48ef25bc5b9343ef7a03e45d7726a461635810a4`

**Frozen candidate:** `baae83df5c3053b7330440fa037d6363080825b3`

**Scope:** Independent, static, read-only advice. No repository code, tests, containers or verification procedures were executed. No files were changed.

## Executive assessment

**None of the seven new tools is intrinsically necessary for one bounded interim functional run. All seven address requirements that must be preserved, although some implement substantially more machinery than this objective requires.**

I recommend replacing four tools with established tooling and three with independently reviewed manual procedures supported by established tooling. Retain the frozen inputs, exact inventory requirement, independent controls, containment requirements and protected evidence requirements.

The largest useful reduction is to avoid maintaining a second implementation of pytest's parameter-ID generation, a bespoke JUnit verdict engine and a general-purpose archive ingestion protocol.

The principal difficulty is that removing implementation complexity does not remove assurance work. In particular, exact reconciliation, independent source binding, safe output collection and authenticated handoff still require explicit checks. A manual procedure that merely asks someone to inspect a successful pytest summary would be a substantial regression.

**There is no presently established safe execution route.** WP2's confirmation findings remain independently blocking. The procedure below describes the minimum acceptable design for a future authorised run, conditional on resolving those findings.

This is an advisory assessment, not a review verdict, repair, execution authorisation or acceptance decision.

---

## 1. Necessity of the seven WP3 tools

The requirement references below use revision 2 of [the interim README](docs/verification/interim/README.md), together with the accepted 008 requirements. R1–R14 describe the proposed portable controls. They do not independently establish that revision 2 has been accepted.

| Tool | Mandatory requirement satisfied | Concrete failure addressed | Can established tooling or reviewed manual procedure satisfy it? | Assurance claims lost by removal | Remaining security and correctness risks | Recommendation and reason |
|---|---|---|---|---|---|---|
| `tools/derive_node_ids.py` | R3, V-04(a). Independently reviewed, exact expected node IDs, cases and subcases before execution. | An omitted or substituted parameter case passes a function-count or total-count comparison. | **Yes.** Independently review the existing inventory against the eight frozen test modules and pytest's pinned collection semantics. Use contained pytest collection as an additional comparison. | Automated static regeneration without importing candidate code. The present implementation cannot reliably claim pytest-equivalent derivation. | Manual transcription errors, overlooked parameter combinations, collection manipulation, version-dependent IDs and circular reliance on candidate-generated collection. | **Replace with reviewed manual step.** A frozen, single-candidate inventory does not justify maintaining a partial pytest interpreter. |
| `tools/reconcile.py` and `reconcile-fixtures.json` | R3–R5, R9, R13, V-04(a–e). Exact outcome reconciliation, meaningful controls and prevention of false success. | Missing tests, duplicated cases, skips, setup errors, inconsistent counters or a malformed outcome being reported as passed. | **Yes, conditionally.** Use an established, securely configured XML processor, reviewed restrictive format checks, exact sorted comparisons and independent human classification. Retain positive and negative rehearsal cases. | A single executable verdict, repeatable automated classification and the existing self-test interface. Those claims are currently compromised by B2 and B3. | XML parser exposure, unrecognised structures, ambiguous escaping, incorrect mappings, human oversight and consistent fabrication by candidate code. | **Replace with reviewed manual step.** For one run, mechanical comparison plus independent classification is preferable to accepting a newly written verdict engine. Preserve its test objectives. |
| `tools/check_output.sh` | R7, R14. Launcher-controlled collection of exactly one bounded, regular, single-link, launcher-owned JUnit file after termination. | A FIFO blocks collection, a link redirects reads, additional files enter evidence, or output is incomplete or unreadable. | **Yes.** Use `find`, `stat`, `sha256sum` and direct comparison against a fixed expected entry, after verified termination and ownership recovery. | A single automated gate and its standardised diagnostic. | Concurrent writers, mount substitution, unexpected paths, UID mapping errors, inaccessible files and premature reads. | **Replace with established tooling.** The required invariant covers one fixed filename. The environment-specific ownership and termination mechanisms remain essential. |
| `tools/check_wheels.sh` | R8, ADR 0004. Exact approved wheelhouse, individually verified immediately before offline build. | A substituted, missing, duplicated or additional wheel reaches the build context. | **Yes.** Freeze five exact filenames and SHA-256 values independently from the approved lock. Check exact directory membership and file metadata, then use `sha256sum --check --strict` and hash-enforced offline installation. | General lock scanning and automatic wheel-count checking. | Wrong resolver target, incorrect approved lock, filename/hash mismatches, changes after checking, compromised build environment and incorrect image selection. | **Replace with established tooling.** Five fixed wheels favour an explicit reviewed manifest over a bespoke lock parser. |
| `tools/seal.sh` | R6, R10–R11. Complete protected record, anchored successful and failed attempts, tamper detection. | Unhashed evidence, omitted identity files, overwritten failure history or a rejected output preventing creation of a STOPPED record. | **Yes, conditionally.** Use a predefined evidence inventory, protected launcher storage, explicit status records, `sha256sum`, independent membership checks and Z0's external anchor. Keep quarantine separate. | One-command recursive sealing and automatic status creation. | Incomplete manifests, incorrect status, omitted files, loss before anchoring, same-UID rewriting, inaccessible guest evidence and failed sealing. | **Replace with established tooling.** A fixed record layout makes recursive discovery unnecessary. Separate failure retention is indispensable. |
| `tools/verify_handoff.py` | R12–R13, V-04(g), relevant V-07 requirements. Authenticate the actual payload, its identity and completeness before interpretation. | A genuine checksum list accompanies substituted XML, an incomplete COMPLETE record, or outputs from another run. | **Yes, conditionally.** Prefer a fixed, bounded set of individually transferred files through an independently approved transfer mechanism. Verify the external anchor, expected inventory, metadata and every digest before interpreting contents. | General tar-member validation and controlled extraction. These cease to be needed if no archive is accepted. | Hostile guest media, path handling, wrong-source capture, mixed records, unchecked extras, resource exhaustion and unsafe ingestion. | **Replace with reviewed manual step.** Eliminate the archive protocol for this run. Safe guest-to-host transfer remains an unresolved prerequisite. |
| Rewritten `verify_export.sh` | R1–R2, V-02, 008 isolation plan §2. Independently bind actual execution inputs to approved Git objects. | An exporter certifies its own incorrect output, an unexpected commit is used, or on-disk content or modes differ from review. | **Yes.** Use isolated Git object inspection, independent pinned manifests, `git cat-file`, `git hash-object --no-filters`, `find`, `stat`, `cmp` and exact enumeration. | General automated verification of arbitrary exported subtrees. | Bootstrap trust, unsafe paths, replacement objects, local Git configuration, extra directories, incorrect modes and post-verification changes. | **Replace with established tooling.** A fixed 16-file candidate subtree and a separately pinned preparation are small enough for an independently witnessed comparison. |

### Overall disposition

| Recommendation | Number |
|---|---:|
| Keep as currently implemented | 0 |
| Replace with established tooling | 4 |
| Replace with independently reviewed manual step | 3 |
| Remove the underlying requirement | 0 |

The seven executable files contain **1,171 lines**, with another 209 lines of reconciliation fixtures. Reducing this implementation surface is reasonable for a one-off objective. That figure does not measure the assurance value of the controls or prove that a manual procedure will be cheaper to review.

The existing tools, fixtures, findings and failed preparations should remain in history. Removal here means removal from the proposed execution dependency chain.

---

## 2. Smallest safe execution and evidence-collection procedure

### 2.1 Governing distinction

Three different things currently overlap in WP3:

1. Requirements imposed by accepted architecture and owner decisions.
2. Additional safeguards adopted for this particular interim run.
3. Implementation choices made by the operator.

Exact inventory belongs to the first category. Cross-checking JUnit, stdout, counters and launcher-observed status is also an explicit safeguard in revision 2 and should be retained. Implementing those comparisons in a custom Python program is a choice in the third category.

The simplified procedure preserves the first two categories while reducing the third.

The design follows:

- [008 isolation boundary §§1–5](docs/increments/008-isolation-boundary.md).
- `origin/feature/008-verification-obligations:docs/increments/008-decomposition.md`, particularly §§3, 4 and 8.
- ADR 0004 and ADR 0007 on that branch.
- [Readiness assessment §§7–9 and 11](docs/assessments/0ar-readiness-2026-12-29.md).
- [Z0's bounded-repair authority](docs/hygiene/z0-authority-2026-12-29-repairs.md).

The 008 runner drafts supply useful designs. Their existing blocked review status prevents treating those implementations as approved trusted software.

### 2.2 Prerequisites that cannot be simplified away

The following are **entry conditions**, not work that this advisory has completed.

| Entry condition | Required state |
|---|---|
| Owner authority | Fresh, explicit authority covering preparation changes, any rehearsal, collection and the candidate invocation. The current authority prohibits execution and further repair. |
| Environment selection | Dedicated isolated Linux VM, or another explicitly approved route satisfying the existing routing and containment requirements. No return to the WSL development distribution. |
| Criterion 4 | Resolved through its separately authorised, reviewed and demonstrated process. |
| VM procedure | Applicable outstanding VM-procedure findings addressed individually. Independent approval of the empirically demonstrated procedure wherever required. An interim procedure cannot be presented as partial criterion-5 satisfaction. |
| Host integrity | Writable trusted Git metadata defect safely resolved and effective protection independently established. R-A1 as currently written is unsuitable. |
| Hypervisor channels | I1-F1/VSOCK and every relevant host-guest path resolved consistently with Z0's refusal of escape residuals. |
| Sealed baseline | Complete, reproducible, independently verified environment encompassing the execution image, tools, configuration, users, dependencies and effective isolation. |
| Evidence transfer | Independently approved, bounded, safe guest-to-host transfer and ingestion, together with externally retained failure evidence. The ADR 0009 hold on privileged workstation ingestion scripts remains in effect. |
| Runtime controls | Pinned runtime, independently checked invocation, containment probes, effective resource limits, deadline supervision, termination and output ownership recovery. |
| Preparation | Independently reviewed and owner-approved preparation revision, corrected exact inventory, evidence checklist and comparison procedure. |

**If any entry condition remains unmet, the safe procedure terminates before candidate execution.**

This includes `pytest --collect-only`, which imports candidate modules and is therefore candidate execution.

### 2.3 Preparation — freeze a single run specification

Use one reviewed run specification for this candidate. It should contain literal expected values and exact commands wherever they can already be known.

#### A. Freeze the inputs

The candidate identities are:

| Input | Expected value |
|---|---|
| Commit | `baae83df5c3053b7330440fa037d6363080825b3` |
| Tree | `5728467d59dd21fdb5ef8f3060bbe2b1640e6c49` |
| `drafts/assurance` subtree | `c7daa15a60106be8ef14fb0baff9f06d60edf0c5` |
| Candidate files | 16 regular Git blobs, mode `100644` |
| Test modules | 8 |
| Test functions | 181 |
| Expected cases | 646, subject to exact independent inventory confirmation |
| Python target | CPython 3.12, linux/amd64 |
| pytest | 8.4.1 |
| Wheelhouse | Five approved wheels, individually hash-pinned |

I independently resolved the candidate tree and subtree using read-only Git inspection. The test population is supported by the previous static inventory reviews. I have not independently executed collection.

The approved preparation revision must be pinned separately, including all applicable policy, controls, configuration, lock and expected-result files. The frozen assessment revision `48ef25b` is not thereby an approved preparation revision.

#### B. Establish the expected inventory independently

Retain `expected-node-ids-baae83d.txt` as historical preparation evidence. Its present hash cannot be used as the approved expectation.

The confirmation review identifies five incorrect entries:

| Existing parameter portion | Expected replacement identified by confirmation |
|---|---|
| `log1` | `<genexpr>` |
| `value1-attempt_bound` | `2-attempt_bound` |
| `value1-cooldown_seconds` | `2-cooldown_seconds` |
| `value1-failover_bound` | `2-failover_bound` |
| `bad4` | `1` |

Under future authority, an independent reviewer should verify those corrections and the remainder of the inventory against the frozen source and pinned pytest semantics. Freeze the resulting complete list and its new SHA-256 before any candidate execution.

Also freeze a corresponding list of the exact expected JUnit `(classname, name)` pairs, verifying that the mapping is unique and preserves all parameter portions, including empty strings and escaped values.

The inventory review must account for:

- All eight modules and every test function.
- Parameter values, combinations and explicit IDs.
- Duplicate-ID disambiguation.
- Expected pytest root-relative paths.
- Stable case and subcase identity.
- XML decoding of names, including `<genexpr>`.

A reviewer need not write another general-purpose pytest implementation to do this for one immutable candidate.

**Do not generate the expectation solely from `--collect-only`.** That would permit a defective or manipulated collection to define its own expected population.

For the smallest run, an independently established static inventory can be compared directly with actual JUnit cases. A separate contained `--collect-only` invocation is useful when independent preflight confirmation is needed. If used, it must occur after the expectation is frozen, receive the full execution protections and be reconciled separately. It cannot silently revise the expectation.

#### C. Prepare the offline execution image once

Follow ADR 0004's mechanism:

1. Establish the approved resolver inputs, target platform, cutoff and resolver identity on a trusted machine.
2. Independently reproduce and compare the complete dependency lock.
3. Freeze an explicit five-entry wheel manifest containing exact approved filenames and SHA-256 values.
4. Confirm exact membership, regular-file type, single-link status and unique expected digests in the actual build context.
5. Verify every wheel with established checksum tooling immediately before building.
6. Build from the approved Git-object versions of the Containerfile and lock, with no network, no pulls, no candidate context, no credentials, no index and no source builds.
7. Verify the pinned Python base index and linux/amd64 child manifest, the resulting full image ID and the protected mapping between build inputs and image.
8. Incorporate the verified execution environment into the accepted sealed baseline.

The current lock specifies `pytest==8.4.1`, `iniconfig==2.1.0`, `packaging==25.0`, `pluggy==1.6.0` and `pygments==2.19.2`. A fixed manifest is adequate for this particular set.

The 008 draft `image/build.sh` is relevant design evidence. Its existing wheelhouse checks do not themselves establish the stricter exact five-file invariant.

A per-run OCI import into D2 remains unresolved under WP2 B4. The simplification should favour a complete verified baseline sealed once and restored cleanly, as ADR 0007 requires.

#### D. Freeze the evidence checklist and decision rules

Before execution, specify:

- The unique run identifier.
- Every mandatory record filename.
- The permitted file types, owners, sizes and directory entries.
- The precise inputs expected for every invocation.
- The expected control identities, phases, messages and outcomes.
- The permitted candidate outcome classifications.
- Separate COMPLETE and STOPPED record requirements.
- Handling of interrupted execution, unavailable output and failed transfer.
- The external publication and independent verification process.

The checklist must be sufficiently specific that a reviewer can reject an incomplete record without relying on the operator's recollection.

Each operational instruction should be a single reviewed action with an expected observation and a terminating failure branch. This preserves the lesson from criterion 4 about compound host operations and recovery procedures.

### 2.4 Execution — one authorised attempt

#### Step 1. Begin protected capture before the guest can fail

Z0 initiates the run through the approved trusted identity.

Create a fresh, unique, launcher-controlled run record outside agent-writable storage, with protected permissions equivalent to the accepted mode-700 arrangement.

Maintain three distinct locations:

| Location | Purpose |
|---|---|
| Protected attempt record | Trusted observations, commands, identity, status and evidence accepted after validation. |
| Sandbox output quarantine | Untrusted output originating from the sandbox. Nothing here is automatically included in the protected record. |
| Independent external attempt record | Z0's attempt identity, start observation and failure information that survives loss of the guest or its output medium. |

The third location is necessary because a guest unable to export evidence cannot be responsible for the sole record of its own failure.

Preserve rejected output under the approved quarantine arrangements. Do not delete failed attempts.

#### Step 2. Restore and verify the complete seal

Restore the approved baseline and perform independent host and guest checks before reviewed code runs.

Preserve V-01's requirements, including:

- Final isolation before recording the baseline manifest.
- Stable restore identity.
- Named and expected mounts only.
- No network route or unapproved adapter.
- No host shares, forwarded access, enhanced session, clipboard, credential material or agent sockets.
- Validated actual execution identities and privilege exclusions.
- Correct fresh transfer media, attached once before inspection.
- Effective checks of the final topology.
- Independent Z0 observations and their protected records.

No D2 observation or previously recorded successful rehearsal substitutes for this run's required observations.

#### Step 3. Materialise and independently compare the exact inputs

Use a trusted, launcher-owned bare mirror or approved equivalent supplied through the reviewed offline transfer mechanism.

Use isolated Git for **every** Git operation, including bootstrap. Preserve the controls for configuration, replacement objects, hooks, trusted executable and trusted transport. Do not rely on a potentially compromised local repository to establish its own integrity.

For the frozen 16-file subtree and approved preparation:

1. Resolve the independently supplied full commit, tree and subtree IDs.
2. Obtain the raw `git ls-tree -r -z --full-tree` listing.
3. Compare it with the independently frozen manifest.
4. Refuse unexpected modes, paths, links, gitlinks, collisions, unsafe components and size violations before materialisation.
5. Materialise raw bytes using `git cat-file blob` into a fresh location.
6. Independently enumerate the actual files **and directories**, including hidden entries.
7. Check actual filesystem types, modes, ownership and link counts with established filesystem tools.
8. Compare each actual file against its approved Git object using direct byte comparison or `git hash-object --no-filters`.
9. Confirm that the required policy snapshot is immutable, contains only approved content and has no unexpected mounts.
10. Record and protect the comparison for each actual invocation.

Use NUL-safe enumeration and fixed, approved paths. Every enumeration and comparison must succeed independently. Do not allow the success of the last command in a pipeline to conceal an earlier error.

A direct `git archive` export is insufficient under the accepted isolation plan and V-02. Its attribute-sensitive behaviour is one of the failures the raw-blob requirement prevents.

Record the actual execution view as well as the original Git modes where immutable policy preparation changes filesystem permissions.

#### Step 4. Verify the effective execution environment

Before allowing candidate code into the execution context, record and compare:

- Sealed baseline identity and manifest hash.
- Actual runtime and version.
- Base-image identity and independently observed running image ID.
- Effective command and complete effective environment, with their hashes.
- Actual UID, namespace mapping and privileges.
- Mount sources, mount flags, propagation and writable descendants.
- Interpreter and pytest versions, obtained in a candidate-free invocation.
- Effective resource limits and independent deadline supervision.

Preserve the controls from 008 §§3–5 and WP3 E-1–E-8:

- Fresh non-root execution context for every gate.
- No external networking.
- Read-only root, source and approved policy.
- Dropped capabilities and no new privileges.
- No host home, sockets, devices, credentials or inherited descriptor access.
- Private, bounded scratch space, no shared writable caches and required `noexec` restrictions.
- Exact environment allowlist, including values.
- Pinned and reviewed runtime-specific syscall restrictions.
- Verified aggregate memory, CPU, process and storage limits.
- Termination supervision independent of output pipes and operator session.

The 008 draft policy supplies the following reference limits, which must be preserved or tightened under the reviewed environment procedure:

| Control | Reference bound |
|---|---:|
| Deadline | 600 seconds |
| Captured stdout | 1 MiB |
| Captured stderr | 1 MiB |
| Processes | 256 |
| Memory | 2,048 MiB |
| CPU | 2 |
| Per configured tmpfs | 256 MiB |
| JUnit file under WP3 R7 | Greater than zero and at most 8 MiB |

An aggregate output quota is additionally required. A per-file cap does not establish one.

These are requirements for the future runtime implementation. This advisory does not establish the availability or effectiveness of any particular Podman flag, VM setting, output medium or supervisor.

#### Step 5. Demonstrate the evidence procedure and harness controls

Retain the ordering of R9.

**First, exercise the replacement reconciliation procedure.**

Use independently reviewed, inert positive and negative evidence samples through the actual comparison procedure. Retain the coverage objectives of the existing 23 fixtures, correcting the defective positive-control expectation identified in B3.

Include deliberate cases for:

- Exact successful results and ordinary assertion failures.
- Missing, extra, duplicated and substituted IDs.
- Setup, collection and teardown errors.
- Missing controls and incorrect control identities or causes.
- Skips, xfails and unexpected outcomes.
- Inconsistent counters, summaries and observed exits.
- Missing or malformed status records.
- Unknown, duplicated, conflicting or namespaced outcome elements.
- Malformed encodings, forbidden XML declarations and oversized data.
- Incomplete or mixed-run evidence.

Each rejection must occur for the intended reason. Record those observations. A reviewer merely asserting that the checklist looks correct is insufficient.

This does not close V-04 or constitute its formal SN evidence.

**Second, run the reviewed containment probes.**

Their identities and expected observations must already be frozen for the pinned environment. Require independent checks of the effective controls, including actual mount properties, writable descendants, UID mapping and exact environment.

**Third, run the independent harness controls.**

Use the same approved pytest execution contract as the candidate, with only the reviewed test selection changed.

| Control | Required observation |
|---|---|
| `test_control_passes` | The intended assertion passes. |
| `test_control_fails` | The deliberate `1 + 1 == 3` assertion fails with its intended diagnostic. |
| `test_control_errors` | `broken_setup` raises the deliberate `RuntimeError` during setup. |
| `test_control_skips` | The deliberate skip occurs for its specified reason. |

Require the full expected module identity, all four exact test identities, the intended failure phase and cause, consistent JUnit counters and stdout, and launcher-observed exit status 1.

An unrelated failure or setup exception is insufficient even if aggregate counts match.

Retain positive observations and independent teardown evidence even when an expected negative control fails.

Any failed control stops the attempt before candidate execution.

#### Step 6. Run the candidate exactly once

Preserve the portable pytest invocation contract:

```text
python -I -B -m pytest
  -c /policy/pytest.ini
  --rootdir=/src
  --noconftest
  -p no:cacheprovider
  -q -rA
  --junitxml=/out/junit.xml
  /src/drafts/assurance/ledger/tests
  /src/drafts/assurance/policy/tests
  /src/drafts/assurance/routing/tests
  /src/drafts/assurance/application/tests
```

This is the proposed argument vector for the contained process. It is not a host command or a complete executable runbook.

Require the reviewed working directory, policy configuration, disabled plugin autoload, effective environment and approved image. Preserve the four explicit test roots.

Record the exact invocation, its hash and the effective environment before launch. Capture stdout and stderr independently through the launcher. Record the launcher-observed process exit directly.

The candidate must have no write access to the protected record.

#### Step 7. Verify termination before accepting output

On success, failure, interruption or timeout:

1. Independently establish that the entire execution context has terminated.
2. Confirm removal, including absence of surviving processes or late writers.
3. Record cleanup operations and their actual results.
4. Treat operational failures, uncertain termination and failed queries as failures even if a later observation suggests absence.
5. Recover output ownership using the approved environment-specific mechanism.
6. Check the exact directory population without following links.

Only then accept the single expected `junit.xml`, provided it is regular, single-link, launcher-owned, non-empty and within the prescribed size bound.

Use `find` and `stat` for these observations. Record the accepted file's SHA-256 and copy its verified bytes into protected storage using the approved collection mechanism.

A FIFO, unexpected directory, oversized file, extra entry, link or failed ownership check remains outside the protected record. Record the rejection and the bounded, safely obtainable metadata.

Recheck source and policy integrity after execution.

A failure to establish termination or safe ownership recovery prohibits ordinary evidence collection. The external failure record must survive that condition.

### 2.5 Evidence sealing and handoff

#### Step 8. Complete a fixed evidence inventory

The protected record must contain, at minimum:

| Evidence group | Required contents |
|---|---|
| Attempt | Unique run ID, authority reference, start/end UTC, steps, operations and observed statuses. |
| Identity | Candidate and preparation commits, trees, subtrees, source manifests, independently verified materialisation records. |
| Environment | Baseline manifest and hash, seal observations, runtime, effective users, mounts, isolation and resource controls. |
| Image | Base index and platform identity, build inputs, wheel manifest, full built image ID and independently observed running image ID. |
| Policy | Approved policy and configuration digests, expected inventory and hash, control expectations, comparison procedure revision. |
| Invocations | Actual argument vectors, complete effective environments and hashes, interpreter and pytest versions. |
| Controls | Evidence-procedure rehearsal, containment and harness results, including intended operation, cause and independent teardown. |
| Candidate | Launcher-observed exit, bounded stdout/stderr, complete XML, hashes and exact reconciliation inputs. |
| Termination | Deadline observations, cleanup, absence of surviving processes, output ownership and post-run integrity checks. |
| Disposition | Structured COMPLETE or STOPPED status, reached step, reason and time. |

Distinguish the status of evidence capture from the interpretation of test outcomes. COMPLETE means the prescribed evidence is present, not that the tests passed.

For COMPLETE, compare the actual record against the entire predefined inventory. For STOPPED, use the separately predefined minimum failure inventory and identify the unavailable evidence explicitly.

A record missing required COMPLETE fields cannot be promoted to COMPLETE because its remaining files hash correctly.

#### Step 9. Seal the trusted record

For the fixed, approved filenames:

1. Confirm that the exact expected entries and only those entries are present.
2. Refuse unexpected types, links, owners or unsafe names.
3. Generate SHA-256 values for every required payload file.
4. Compare the resulting checksum-list membership with the predefined inventory.
5. Make the record read-only and verify the checksums again.
6. Calculate the SHA-256 of the top-level checksum list.
7. Have Z0 publish the digest through the authorised external anchor, preserving revision 2's mailbox and commit requirement when publication is authorised.

The top-level checksum list is the sole self-exclusion. There is no recursive assumption that some other file named `SHA256SUMS` can be ignored.

The launcher's protected storage and the independent anchor perform different functions. Read-only permissions alone do not prevent the owning identity from rewriting its own record.

#### Step 10. Transfer and independently authenticate the record

The simplest proposed payload is a **fixed collection of individually named files**, avoiding a general tar archive.

This design is conditional on an independently approved transport providing safe, bounded access to those files. It does not authorise mounting guest-controlled media on the workstation or running the held ingestion scripts.

The reviewer must:

1. Obtain the expected run identity and anchor independently.
2. Establish the transfer source, execution identity and corresponding run.
3. Verify the checksum-list digest against the external anchor.
4. Verify exact membership against the independently held record checklist.
5. Verify each payload digest using `sha256sum --check --strict` or an approved equivalent.
6. Confirm the structured status and all required identity and control fields.
7. Interpret only the authenticated files belonging to that one record.

Checksum checking alone does not detect additional unlisted files. The membership comparison is separately mandatory.

If an archive ultimately proves necessary, safe bounded archive inspection remains a requirement. Replacing `verify_handoff.py` with ordinary `tar -xf` would be unacceptable.

### 2.6 Independent outcome reconciliation

#### Step 11. Compare mechanically and classify independently

I recommend a reviewed procedure using an established XML processor, such as a suitably configured `xmllint` or XMLStarlet, within the approved isolated evidence-analysis environment.

The precise processor, version, secure configuration and comparison expressions must be reviewed before use. Neither product name alone establishes the required XML safety properties.

The procedure must establish:

1. The document is bounded, well-formed and within the permitted encoding and structure.
2. DTDs, entities, external resource loading, unsupported namespaces and unexpected structures are rejected.
3. The expected single-suite representation and permitted testcase structure are present.
4. Unknown, duplicate and conflicting outcome elements are rejected.
5. Numeric counters are in the approved format and range.
6. Every decoded `(classname, name)` corresponds uniquely to a reviewed expected node.
7. Sorting the complete expected and observed populations, **without deduplicating**, produces identical lists.
8. Every case has an unambiguous normal outcome or explicit failure, error or skip.
9. The per-case totals agree with suite counters, pytest's final summary and the independently observed process status.
10. Setup, collection and teardown failures are distinguished from assertion failures.

For item 7, `LC_ALL=C sort` and `diff` or `cmp` are sufficient after safe, unambiguous extraction into the reviewed representation. `sort -u` alone would conceal duplicates.

Do not use line-oriented `grep` as an XML parser. Do not treat a testcase as passed merely because a search failed to find a recognised error token.

The reviewer should inspect diagnostics and causes for every non-passing result and every negative control. Z0 should independently confirm the resulting classification.

The decision table should remain conservative:

| Observation | Permitted interpretation |
|---|---|
| Verified COMPLETE record, exact 646-case inventory, normal exit 0, all cases passed, all controls and cross-checks sound | **ALL-PASSED — interim functional observation** |
| Verified COMPLETE record, exact inventory, normal exit 1, identified assertion failures, no errors or skips, consistent evidence | **FAILURES — interim functional observation** |
| Setup, collection or teardown error established | **ERRORED**, with phase and cause recorded. Never credit as an ordinary functional failure or pass. |
| Missing, additional, duplicate or substituted case, skip, xfail, inconsistent evidence, malformed report, or unexpected candidate exit | **VOID**. Retain any observed error diagnostics separately. |
| Failed prerequisite, failed control, collection failure, overflow, timeout, uncertain termination, unavailable mandatory evidence or interrupted attempt | **STOPPED** or otherwise invalid according to the frozen failure rules. No success report. |
| Failed authentication, missing identity or mixed-run evidence | **Unverified record. No candidate result may be reported.** |

Where multiple conditions apply, the more restrictive interpretation governs. An incomplete record containing an apparent assertion failure cannot be credited as a valid FAILURES observation.

The final report must identify the candidate commit, expected-inventory hash, run identity, external anchor and reviewer interpretation.

### 2.7 Failure handling

The minimum failure procedure is short but mandatory:

- Stop at the first unexpected observation.
- Complete independently supervised termination where applicable.
- Retain the protected observations already obtained.
- Keep unsafe or rejected output separate.
- Create and anchor the STOPPED record.
- Preserve the external record if guest-side capture or export fails.
- Record any inability to seal or transfer as an additional failure.
- Make no retry, correction or candidate modification within that attempt.

A new attempt requires a distinct protected record, clean restore and applicable authority. Earlier records remain unchanged.

If the environment cannot demonstrate this failure path, execution remains blocked.

---

## 3. Requirement preservation and outstanding gaps

### 3.1 WP3 portable requirements

| Requirement | Simplified mechanism | Present position |
|---|---|---|
| R1 — Exact-SHA export | Isolated Git, raw blobs, trusted mirror | Design preserved. Bootstrap and host trust unresolved. |
| R2 — Independent binding | Independently pinned manifest, direct object and filesystem comparison | Design preserved. Preparation approval outstanding. |
| R3 — Exact inventory | Independent frozen inventory, exact sorted comparison | Current inventory incorrect. Replacement requires review. |
| R4 — Errors and skips | Explicit classification table and diagnostic inspection | Preserved in design. |
| R5 — Cross-checked results | Secure XML processing, strict structure checks, counters, summary and exit comparison | Replacement procedure requires demonstration. |
| R6 — Bound run identity | Mandatory evidence checklist and protected actual observations | Effective environment and runtime capture unresolved. |
| R7 — Launcher-controlled output | Quarantine, verified termination, ownership recovery, `find` and `stat` | Environment-specific mechanism unresolved. |
| R8 — Per-wheel verification | Fixed five-wheel manifest, checksums, offline build | Trusted reproduction and complete sealed image unresolved. |
| R9 — Independent controls | Reviewed evidence samples, containment probes and exact harness causes | Rehearsals and probes not demonstrated. |
| R10 — Explicit failure handling | External attempt record plus protected STOPPED record | Guest-loss fallback and retention unresolved. |
| R11 — Sealed evidence | Exact inventory, checksums, protected ownership and independent anchor | Mechanism requires review and rehearsal. |
| R12 — Authenticated handoff | Bounded fixed-file transfer, independent membership and payload verification | Safe transfer remains unresolved. |
| R13 — No false success | Authenticated COMPLETE record and independent classification | Depends on all preceding checks. |
| R14 — Bounded output and termination | Aggregate quotas, independent deadline and verified cleanup | Runtime implementation unresolved. |

No row is waived merely because its proposed custom implementation is removed.

### 3.2 Accepted V obligations

The applicability of the V obligations needs precision. The bounded interim run is uncredited. It does not formally close or satisfy the acceptance destinations of those obligations. Their applicable protective requirements must still be preserved.

| Obligation | Protection retained for the interim run | What remains outside this proposal |
|---|---|---|
| V-01 | Complete isolation, reproducible seal, clean restore, actual-user checks and independent host observations. | Approved and demonstrated VM procedure, rehearsals and formal closure. |
| V-02 | Exact paths, modes and raw bytes, frozen external inputs, comparison of every actual invocation. | Full component and workstation comparison obligations. |
| V-03 | Frozen candidate, truthful failure causes, no unauthorised altered inputs. | RG, DF, CF and RC cycles and their prescribed baselines. |
| V-04 | Independently reviewed exact inventory, normal completion, complete outcomes, intended control causes, independent teardown, protected evidence and rejection of errors. | Formal mechanism evidence, complete SN rejection pairs, every destination-specific subcase and combined acceptance. |
| V-05 | Preserve failed attempts, explicit uncredited status and immutable references. | Credited stage chains, component closure and combined acceptance. |
| V-06 | Independent full image mapping, effective environment, operational failure detection, bounded interruption handling and confirmed cleanup. | Required runner fault experiments and component-A acceptance. |
| V-07 | Independent source, run and identity binding, exact observations and complete controls. | Component-specific observation requirements, replica experiments and real production workstation evidence. |

The accepted distinction between **mechanism evidence (Q)** and **individual run evidence (R)** remains intact. A simplified interim procedure supplies neither formal V closure nor retrospective credit.

---

## 4. Effect on the open confirmation findings

### 4.1 WP3 confirmation — five blocking findings

The following describes the effect of implementing and independently demonstrating the proposal. It does not retrospectively close any finding against the frozen revision.

| Finding | Simplification that addresses it | Effect | Residual or new risk |
|---|---|---|---|
| **B1 — Five incorrect parameter IDs** | Retire `derive_node_ids.py`. Independently review the corrected exact inventory and compare actual results against it. | Eliminates dependence on the defective static pytest emulation. The existing inventory itself remains unusable until corrected and reviewed. | Other static mistakes, incorrect JUnit mapping, or mistakenly treating collected output as the expectation. |
| **B2 — Unsupported JUnit outcomes accepted** | Retire `reconcile.py`. Use a reviewed restrictive XML profile, established parser and explicit structural checks. | Eliminates the identified parser's silent pass behaviour. Closure still requires proof that the replacement rejects equivalent malformed cases. | XML processor configuration, overlooked structures and human misclassification. |
| **B3 — Negative-control identity and cause unverified** | Require exact module and case identity, assertion, setup phase, exception and skip reason. Inspect each diagnostic independently. | Eliminates the suffix-and-category-only acceptance rule. | Diagnostic formatting drift and reviewers accepting approximate causes. |
| **B4 — Rejected output prevents STOPPED sealing** | Separate quarantine from the protected record and create an independent external attempt record. | Removes the specific incompatible layout in which a FIFO defeats the sealer. | Guest loss, inaccessible output, exhausted resources and failed external capture still require environmental proof. |
| **B5 — Authenticated record lacks mandatory identity or completeness** | Freeze required file membership and identity fields, check them before sealing and independently after handoff, and interpret one authenticated run only. | Removes the specific STATUS-only acceptance path. | Incorrect checklist, wrong-run selection, mixed inputs, invalid ownership or missing effective-environment observations. |

B1 and B4 offer the clearest reductions in implementation complexity. B2 and B5 require particular care because moving decisions into a manual procedure can recreate the same false-success paths in less visible form.

### 4.2 WP3 confirmation — should-fix findings

| Finding | Proposed disposition |
|---|---|
| SF1 — Encoding-dependent XML declaration rejection | Avoid the custom byte-substring test. Require secure parsing and an explicitly approved encoding and XML profile. |
| SF2 — Malformed counters and encodings escape classification | Reject malformed, unsupported and out-of-range values explicitly. Rehearse the rejection path. |
| SF3 — Filesystem modes and exact directory membership | Independently inspect actual modes, files, directories and link counts. |
| SF4 — Bootstrap isolation and first-verifier provenance | Use independently trusted system utilities and isolate Git starting with bootstrap. Host integrity remains a separate prerequisite. |
| SF5 — Portable pytest contract withdrawn | Restore the complete portable argument vector, root directory, environment and reporting contract before runtime finalisation. |
| SF6 — Unbounded aggregate archive ingestion | Avoid archive ingestion. Retain aggregate bounds on the fixed-file transfer and its receiving environment. |
| SF7 — Offline build and resolver reproduction incomplete | Restore the trusted-machine resolution contract, target and cutoff, per-wheel checks and outer offline-build guarantees. |

The derivation-tool interface nit disappears if that tool is retired. Unresolved command abbreviations must still be eliminated from the eventual executable procedure.

The round-1 lessons also continue to apply. In particular, output ownership, missing runtime flags, writable descendants, probe accuracy, bounded capture and guaranteed termination are unaffected by replacing portable scripts.

### 4.3 WP2 confirmation — five blocking findings

**No WP2 blocking finding is eliminated by retiring the seven tools.**

| Finding | Effect of WP3 simplification |
|---|---|
| **B1 — R-A1 verification can fail independently or falsely demonstrate denial** | Unchanged. Reliable effective-permission verification remains necessary. |
| **B2 — Integrity verification can activate the original escape mechanism** | Unchanged. Isolated future Git operations do not establish the integrity of already exposed trusted metadata. |
| **B3 — Windows ACLs lack an effective-access acceptance decision** | Unchanged. Listing ACLs is insufficient. |
| **B4 — D2 plus a per-run OCI archive is not an established accepted seal** | The proposed complete sealed baseline avoids reliance on that assumption, but its actual establishment remains outstanding. |
| **B5 — Material containment and evidence prerequisites omitted** | Quarantine, independent failure capture and fixed-file transfer clarify the required design. Effective implementation, safe ingestion, full termination and VM procedure findings remain unresolved. |

The [WP2 confirmation](docs/reviews/wp2-repair-confirmation-codex.md) is particularly important here. An uncredited functional run cannot justify accepting an escape path, mounting hostile media unsafely or losing evidence when the guest fails.

### 4.4 New risks introduced by simplification

| Risk | Required mitigation |
|---|---|
| Human error during an exact 646-case comparison | Mechanical extraction, sorting and byte comparison. Independent review of expectations and discrepancies. |
| Omitted steps | Pre-numbered, fixed checklist with retained observations for every action. |
| Manual procedure becomes an undocumented program | Freeze the exact commands, expected outputs, stopping conditions and utility versions before authorisation. |
| Correlated expectations and results | Establish the inventory independently before candidate import. Never update it from the run being assessed. |
| XML processing moves into a privileged host context | Use an independently approved, restricted evidence-analysis environment with bounded input and disabled external resolution. |
| File-by-file transfer permits mix-ups | Single run ID, fresh protected destination, fixed inventory, independent source observations and anchored hashes. |
| Trusted system utility behaves differently across versions | Include verification utilities and their versions in the reviewed baseline. |
| Standard utilities falsely assumed to provide complete assurance | Treat each utility as performing one defined check. Explicitly cover membership, completeness, identity and operational failures separately. |
| Manual operations recreate criterion-4 failures | Single actions, pre-existing-state checks, safe observations, bounded recovery and independent rehearsal. |
| Repeated use creates cumulative operator error | Limit this procedure to the single frozen candidate and authorised attempt. Reassess automation if repeated verification becomes necessary. |

The last point matters for RF-003. A reviewed manual procedure can be proportionate for a one-time run. A recurring verification service would justify a separate implementation and validation decision.

---

## 5. What the resulting evidence would establish

### 5.1 Interim functional evidence

Assuming every prerequisite and observation is satisfied, a successful record would support this statement:

> Under the identified sealed execution conditions, Z0 initiated the approved pytest invocation for the independently verified `baae83d` candidate. The launcher observed normal completion with exit status zero. The retained JUnit and stdout evidence agreed with the reviewed inventory of 646 cases, with no missing, additional, duplicated, skipped or errored cases. The prescribed independent controls produced their intended observations, and the resulting evidence was authenticated against its published digest.

A failing functional record could similarly identify the exact observed assertion failures and their diagnostics.

This evidence has genuine value. It would provide the first bounded executable observations for the frozen kernel and permit comparison with the earlier static assessments.

### 5.2 Adversarial verification

The run would **not** establish:

- That candidate code cannot fabricate a consistent JUnit report, stdout and successful exit.
- That the reviewed tests exhaustively establish functional correctness.
- That every claimed test body executed honestly.
- That the runner resists malicious candidate behaviour.
- That the isolation boundary survives every adversarial or control-removal experiment.
- That the T1–T8 adversarial cases, seeded faults, altered inputs, interruption cases or production denials have been satisfied.
- That the independent hidden suite contemplated by Z2b has passed.

Candidate Python executes inside pytest's process. Its ability to influence pytest-produced results remains a disclosed limitation of this interim evidence.

Independent launcher observation and external hashing improve provenance and detection of subsequent alteration. They cannot establish the truth of fabricated result bytes at the point of production.

Containment is different. Z0 has not accepted residual escape risks. The limitation concerning candidate-generated results must never be extended into permission to tolerate a weaker execution boundary.

### 5.3 Independent assurance admission

The run would also establish none of the following:

- Closure of V-01–V-07.
- Credited component-A, B or C obligations.
- Component GO or combined 0A.R acceptance.
- A boundary revalidation receipt.
- Independent assurance admission.
- Closure or disposition of DO-22.
- A change to CO-4, CD-1, PO-2 or RT-3.
- Authorisation to merge, publish, reactivate automation or resume ordinary candidate execution.

Under the accepted verification-obligations text, uncredited evidence does not later acquire credit. Required credited work must be performed under the applicable approved conditions.

Admission remains a separate Z0 decision.

---

## 6. Does this proposal weaken containment or acceptance?

**No containment requirement or acceptance criterion is proposed for relaxation.** The changes concern the implementation method, the size of the trusted software surface and the record layout.

That conclusion depends on preserving the following boundaries:

| Potential shortcut | Why it is excluded |
|---|---|
| Replace exact inventory with `646 passed` | Permits omitted and substituted cases. |
| Derive the expected inventory solely from candidate collection | Makes the subject the authority for its own expected population. |
| Run collection on the host | Imports candidate code outside the approved execution boundary. |
| Accept exit status zero without exact reconciliation | Permits vacuous or fabricated success. |
| Replace XML validation with a search for failure strings | Preserves the essential B2 defect. |
| Check only the number and categories of controls | Preserves B3's wrong-cause acceptance. |
| Use unverified `git archive` materialisation | Permits attribute-driven omission and substitution. |
| Trust an exporter-generated manifest | Reintroduces self-certification. |
| Rely solely on `sha256sum -c` | Does not establish exact membership, completeness, source or run identity. |
| Extract an untrusted archive directly | Reopens the handoff and host-ingestion risks. |
| Place rejected sandbox output inside the record to be sealed | Recreates B4. |
| Treat a sealed VM parent and arbitrary correctly hashed OCI media as a complete execution seal | Leaves WP2 B4 unresolved. |
| Rely on `noexec`, `memfd_create` or `execveat` restrictions as proof of containment | Does not establish absence of escape paths. |
| Use an interactive timeout or a per-process resource bound alone | Does not establish aggregate bounds or complete termination. |
| Waive unresolved VM findings because the run is uncredited | Confuses assurance credit with execution safety. |

There is a genuine implementation trade-off. Retiring the executable helpers removes automatic repeatability and makes independent procedural discipline more important. The replacement must be independently reviewed and demonstrated before reliance. If a particular invariant cannot be achieved reliably with the proposed established tools and manual steps, that invariant remains blocking. A narrowly scoped, separately reviewed helper could then be justified by demonstrated necessity.

## 7. Recommendation to Z0

For RF-003, I recommend retaining the exact requirements but reducing the proposed WP3 implementation to:

1. **One independently reviewed frozen input and expected-result specification.**
2. **One bounded, single-action-per-step execution procedure using established tooling.**
3. **One fixed protected evidence inventory with separate quarantine and failure retention.**
4. **One independently reviewed mechanical comparison and human interpretation procedure.**

Preserve the existing fixtures as historical test material and reuse their valid failure scenarios when demonstrating the replacement procedure.

The highest-priority unresolved engineering work remains qualification of the execution environment and protection of the evidence path. Additional general-purpose WP3 automation cannot compensate for those missing assurances.

The evidence supports reducing bespoke implementation complexity. It does not yet establish that the resulting manual procedure is executable, safer in practice or less expensive overall. Those are appropriate outcomes to measure in RF-003 through independent review effort, rehearsal failures, new defects and owner interventions.

ADVISORY: COMPLETE
---

**Operator's correction (appended 2026-12-29; not part of the verbatim assessment):** this advisory belongs to experiment **RF-004**, renumbered on Z0's instruction. The verbatim text above is unchanged.
