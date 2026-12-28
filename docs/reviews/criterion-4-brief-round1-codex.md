# Criterion 4 brief — round 1 independent review

## Summary

The proposed rehearsal is appropriately small for criterion 4. The two invocations provide useful evidence of selected guest restrictions and a privilege-sensitive negative control. The brief respects the separate execution approval, preserves I1-F1 as open, and claims neither clearance nor V closure.

However, the referenced host procedure does not enforce all the guards the brief attributes to it, the stop paths do not ensure cleanup, and the sudo check can accept an unrelated failure as a successful denial. These require correction before execution approval can be considered.

Static review only. I inspected `git diff a127e84..HEAD` and the specified context. I did not execute the probe, Python, PowerShell, guest commands, tests or builds.

The SHA-256 of both the committed probe and the working-tree file matches the brief exactly:

`3d2c4ed2edec6f88084866091f3613f08a758b8491ca942927273358e819803f`

## BLOCKING

### B1. The reused host block does not establish the claimed starting conditions

**Evidence:** `docs/verification/bring-up/criterion-4-brief.md:35,45,54`; `docs/verification/bring-up/iteration-3.md:15,62-73,90-96`; `docs/verification/bring-up/iteration-3-observations.md:137-155`.

The referenced step 4 assumes variables established in an earlier step. A new session has no specified initialization of `$vm`, `$d`, `$p` or `$n`. Step 1, which defines them, also performs operations that must not be repeated.

The referenced block does not check that the VM is Off, that no disk is attached, that the proposed child is absent, or that D2 and D1 have their expected hashes and read-only attributes. Its printed checks do not themselves prevent `Start-VM` after a failed command or unexpected value.

In particular, a failed `New-VHD` followed by attachment of an existing child could rehearse stale guest state while reporting the correct parent path. The discard block could subsequently delete that pre-existing child. The stronger guarded cleanup reported for iteration 3 is not the block referenced here.

**Required change:** Specify the variable assignments independently. Require successful, recorded preflight checks for Off, no attached disks, both expected sealed parents with their full hashes and read-only attributes, and absence of the proposed child. Require successful creation of a fresh differencing disk and verification of the sole attachment, its path, SCSI location, parent and isolation guards before starting. Stop on any command error or unexpected result. A short manual checklist is sufficient.

### B2. Stop and timeout paths do not guarantee safe disposal or establish the host-after record

**Evidence:** `docs/verification/bring-up/criterion-4-brief.md:39-45,54-61,68`; `docs/verification/bring-up/iteration-3.md:90-96`.

Stop rule T says to power off and stop after the second mismatch. It does not require host cleanup on that path. The 90-minute bound also has no defined action if typing, resolution, sudo, the console or shutdown stalls. The three-second socket timeout does not bound `getaddrinfo` or `subprocess.run`.

Even on ordinary completion, the referenced discard block does not establish Off, verify the identity of the disk about to be detached, check successful detachment, or observe both read-only attributes and child absence as required by §4. A guest `poweroff` request is insufficient evidence that shutdown has completed.

**Required change:** Give every termination path a common host cleanup procedure, including T failure, unexpected output, operator interruption and deadline expiry. Define the deadline action and owner-controlled recovery if normal shutdown fails. Require confirmed Off and verified child identity before detaching, successful detachment before deleting only the child created for this session, and explicit final observations of no attached disks, child absence, both full parent hashes and both read-only attributes. Preserve unexpected state for Z0 if safe cleanup cannot be established. Record aborted attempts and cleanup failures as well as completed runs.

This requires no general-purpose process supervisor or lifecycle automation.

### B3. The sudo predicate accepts failures unrelated to privilege denial

**Evidence:** `docs/verification/bring-up/rehearsal-probe.py:33-34`; `docs/verification/bring-up/criterion-4-brief.md:18-20,52-56,80`.

`p.returncode != 0` accepts every nonzero exit, including termination by signal, sudo configuration or plugin errors, and failures to execute the requested command. Captured diagnostics are discarded. A successful root invocation does not exclude failures specific to the tester invocation.

On the stated guest, the expected ordinary result is exit **1** for `tester` and **0** for root. Even exit 1 alone cannot distinguish all sudo errors from a refusal. A noninteractive password requirement also does not independently prove that the account has no sudo authorization.

**Required change:** Require the expected return code and preserve sufficient diagnostics to distinguish the expected noninteractive refusal from an operational error. Either establish the no-sudo policy separately using the existing `sudo -l -U tester` observation or narrow the claim to the observed inability to run this command noninteractively. Reject unrelated failures. Update the expected record and probe hash if the source changes.

## SHOULD-FIX

### S1. The negative control demonstrates only four privilege-sensitive differences

**Evidence:** `docs/verification/bring-up/criterion-4-brief.md:18-20,52-53,80`; `docs/verification/bring-up/rehearsal-probe.py:22-44`.

The expected root result is internally consistent, subject to the stated guest assumptions. Root should fail the two protected-resource checks, the sudo check and the requested-identity check. The other five checks should pass, producing `RESULT problems 5/9` and exit 1.

However, both invocations expect identical network, resolver, agent-variable and scratch results. The root run supplies no complementary successful network connection, successful resolution, populated agent variable or scratch failure. It cannot establish that every check is non-vacuous.

**Suggested change:** Limit the negative-control claim explicitly to the four differing checks. Describe the remaining five as observations shared by both identities. No connected guest or additional network control is needed.

### S2. Distinguish resolver failure from evidence of network isolation

**Evidence:** `docs/verification/bring-up/rehearsal-probe.py:22-32`; `docs/verification/bring-up/criterion-4-brief.md:28,52-53,80`.

For the specified Linux routing state, `ENETUNREACH` (101) is the expected result for both numeric destinations. The addresses require no DNS lookup.

`getaddrinfo("example.com", 53)` normally raises `socket.gaierror` on the stated offline guest. A particular negative EAI value is not guaranteed. The result depends on NSS, local resolver state, cached or static answers and resolver configuration. A local configuration failure can also produce a negative EAI value. Conversely, successful local resolution need not imply external connectivity.

The probe accepts every `gaierror`, whereas §4 specifies a negative code.

**Suggested change:** Describe this as failure to resolve one name through the guest's configured resolver. Preserve the actual EAI value and align the predicate with the expected record. Retain the host isolation checks as independent evidence. Treat an unexpected local answer as a finding for investigation.

### S3. Make the typed source and Python import location unambiguous

**Evidence:** `docs/verification/bring-up/criterion-4-brief.md:38-42`; `docs/verification/bring-up/rehearsal-probe.py:1`.

The full-hash comparison and single permitted retype are sound for detecting transcription errors. The fixed pathname in a shared writable directory is less robust. A pre-existing pathname is not excluded, and normal Python 3.10 script execution places the script directory on the import search path. Hashing `p.py` alone does not establish the provenance of modules imported from `/tmp`.

The fresh child and prohibition on candidate inputs substantially reduce this exposure.

**Suggested change:** Use a fresh root-owned directory traversable but not writable by `tester`, with a root-owned readable probe. Alternatively, explicitly exclude a pre-existing source path and use Python isolated mode for both invocations. Require successful file creation, hashing and permission setup before execution. Retain the full digest comparison and retype limit.

### S4. Make the permission and scratch expectations explicit preconditions

**Evidence:** `docs/verification/bring-up/rehearsal-probe.py:14-21,31-32,39-45`; `docs/verification/bring-up/criterion-4-brief.md:52-56`; `docs/verification/bring-up/iteration-1.md:59-68`.

Ubuntu 22.04's customary protected `/root` directory and root/shadow-readable `/etc/shadow`, with `tester` outside the relevant privileged groups, support the expected `EACCES` (13) results. Ordinary guest root should be able to list the directory and open the file. Neither operation prints protected contents.

`PermissionError` also covers `EPERM` (1), which the probe labels `PASS` despite §4 requiring 13. The exact-record rule catches that discrepancy only if applied manually.

`tempfile.mkdtemp()` selects a usable temporary directory according to the environment and available paths. `/tmp` is the normal result here, but the code does not require it. Scratch creation, readback and removal errors can also terminate the program before its summary.

**Suggested change:** Align the permission predicate with `errno.EACCES`, or explicitly retain exact manual comparison as authoritative. Specify `/tmp` as the scratch directory if that path is mandatory. Record exceptions, incomplete output and missing summaries as findings. An additional permissions inventory is optional for this limited rehearsal.

## NIT

### N1. Correct the dependency and filesystem description

**Evidence:** `docs/verification/bring-up/criterion-4-brief.md:28`; `docs/verification/bring-up/rehearsal-probe.py:33,39-45`.

The Python imports are standard-library modules, but the probe also depends on the external `sudo` executable and its ability to locate and execute `true`. Temporary-directory selection may itself create a transient test file, and sudo may produce guest-side logging.

**Suggested change:** Describe the Python dependencies separately from the required guest commands. Say that the probe creates and removes one explicit scratch directory containing one payload file, without claiming an exhaustive count of filesystem writes.

### N2. Clarify the terminal pass record and timing evidence

**Evidence:** `docs/verification/bring-up/criterion-4-brief.md:51-56,60-61,68`.

The abbreviated digests are suitable for display, provided the actual comparisons use the full recorded values. The recording instructions do not explicitly request start and stop times, the attempt count under T, or confirmation of the operator and any delegation.

**Suggested change:** Reference the full D1 and D2 values in `iteration-3-observations.md:143-146` and require full comparisons. Record the session timing, operator, transcription attempts, complete outputs and cleanup outcome. The iteration count and stated seven-day endpoint agree with the existing bring-up assessment.

## Scope and disposition

The exclusions in §7 are appropriate for criterion 4. Input media, evidence ingestion, hostile-output handling, escaped-process cleanup machinery, the synthetic launcher, Podman images and VSOCK probing are unnecessary for this particular rehearsal. The manual deadline and safe child disposal described in B2 are necessary to make the rehearsal bounded.

The proposed probe is sufficiently small in concept. No new architecture is warranted. The findings concern the reliability of the observations and safe execution of the existing procedure.

This review authorizes no execution, new VM iteration, VSOCK probe, clearance, acceptance credit or V closure. Z0's separate execution decision remains required after a document GO.

VERDICT: CHANGES