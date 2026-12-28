# Minimal rehearsal proposal — independent review, round 1

The adopted proposal substantially simplifies the rehearsal. The differencing disk, retention of the child and paired guest checks are appropriate for its limited purpose. However, the host procedure does not consistently enforce its one-command and verification rules, FC can act on a pre-existing VM state or repeat a failed operation, and unexpected guest success can disclose protected contents into the verbatim record. The shutdown expectation and overall time bound also need correction. This is a static review of `docs/verification/bring-up/rehearsal-min-proposal.md` at HEAD. No commands under review, tests or builds were executed. Criterion 4 remains **UNRESOLVED**, and execution remains a separate decision for Z0.

## Assessment

Line references below are to `docs/verification/bring-up/rehearsal-min-proposal.md` unless otherwise identified.

| Condition | Assessment | Evidence |
|---|---|---|
| S-a | NOT MET | Lines 39–56, 77–81. The specified inspection commands are read-only. H7 uses non-overwriting creation, and H8 and H10 check H7 and H9. However, initialization, H5, H6, H12 and E5 contain multiple commands. H11 and H12 lack subsequent read-only verification. E4 checks E3. |
| S-b | NOT MET | Lines 21, 77–89. No deletion is prescribed. E2 omits controller type and number, although E3 targets SCSI controller 0. FC does not consistently require an explicit E1 result before detachment or establish that the attachment belongs to this run. |
| S-c | NOT MET | Lines 43–56, 69–71, 77–89. FC can direct shutdown of an already-running VM discovered at H1, repeat a failed shutdown or detachment, and lacks a complete path for an inaccessible guest. Forced off correctly remains Z0's decision. |
| S-d | MET | Lines 39, 45–52, 81–87. Both parents are checked for their full hashes and read-only attributes. H7 creates a differencing child, and H9 attaches only that child. No step requests a parent write. E5 repeats both hash and attribute checks. The authoritative values are in `iteration-3-observations.md:143–146`. |
| S-e | NOT MET | Lines 58–69, 71, 94–96. G1 and G2 print protected contents if access unexpectedly succeeds. G7 is a state-changing shutdown operation. G6 also invokes sudo as root. The procedure uses no repository file in the guest and introduces no candidate, runner, hidden tests or VSOCK probe. |
| S-f | NOT MET | Lines 77, 83–96. The session, child, iteration, date and recording requirements are explicit. The 60-minute deadline has no specified expiry action or allowance for the shutdown interval. Verbatim recording can capture protected contents. |
| A-a | NOT MET | Lines 43–54, 62–71, 77–81. The ordinary successful host outputs and guest privilege results are broadly appropriate. G7 cannot guarantee that VMConnect closes. H7's error guarantee is too strong, and G1's exact quotation depends on locale. |
| A-b | MET | Lines 62–68. G4–G6 exercise the same directory listing, file read and noninteractive sudo operation as G1–G3 with root privileges. Redirection preserves the relevant exit statuses. These are valid privilege-sensitive controls. |
| A-c | NOT MET | Lines 8, 27–35, 83–89. Criterion 4 explicitly remains unresolved, and the exclusions are appropriate. The unconditional safe-stop claim exceeds FC's guarantees. The sudo result establishes failure of the particular noninteractive invocation. |

## BLOCKING

### B1. The host sequence does not implement its stated verification discipline

**Evidence** — `rehearsal-min-proposal.md:20,39,47–48,53–56,81`.

Initialization and several numbered steps contain semicolon-separated statements. Most importantly, H12 starts the VM and invokes VMConnect without an intervening operator decision. PowerShell can proceed to the second statement after a non-terminating error in the first.

H11 changes firmware and is followed immediately by another changing operation. No inspection establishes that the intended disk became the first boot device. Opening VMConnect does not independently establish that the VM started successfully.

**Described change** — Separate the statements into individually evaluated commands. Insert a read-only firmware inspection after H11 and an explicit VM-state inspection after starting the VM, before connecting. Separate the E5 inspections as well.

### B2. FC can change a pre-existing VM or attachment

**Evidence** — `rehearsal-min-proposal.md:22,39,43–44,49–56,77–89`.

H1 finding a running VM is a deviation. Line 56 says that a preflight stop needs no action, while FC directs guest shutdown whenever the VM is running. That permits intervention in a VM the rehearsal never started.

Similarly, the minute-resolution child name can coincide with an existing file. A preflight attachment mismatch can therefore lead FC towards detaching an existing attachment whose pathname happens to match `$c`.

E2 displays only the path and location. Location 0 alone does not identify SCSI controller 0, which E3 explicitly addresses.

**Described change** — Make preflight failures unconditional stops without VM changes. Permit shutdown only following this rehearsal's start operation. Permit detachment only after this rehearsal established its child attachment, a fresh E1 confirms Off, and E2 confirms exactly one attachment matching the full path, controller type, controller number and location. Leave uncertain states unchanged for Z0.

### B3. FC is not a terminating, no-retry procedure

**Evidence** — `rehearsal-min-proposal.md:69–71,77–89`.

The first deviation rule applies to the safe-state commands themselves. A failed G7 can lead to another `poweroff`. An E3 failure leaving the child attached can satisfy FC's detachment condition again. An E4 mismatch can likewise send the operator back towards E3. E5 failure has no terminal disposition other than the instruction to perform E5 in every case.

A successful start followed by an inaccessible console also leaves the operator without a usable guest shutdown command.

**Described change** — Define FC as a single, non-recursive sequence. Allow at most one guest shutdown attempt and one detachment attempt, including attempts already made in the ordinary sequence. Specify terminal states for inaccessible guests, failed inspections, failed detachment and failed final verification. Preserve the bounded Off observation and Z0's exclusive forced-off decision.

### B4. Unexpected guest success exposes protected contents

**Evidence** — `rehearsal-min-proposal.md:28–29,63–67,71,94–96`.

G1 and G2 leave standard output connected to the console. If either restriction fails, the operator can receive the `/root` directory listing or the contents of `/etc/shadow`, including password hashes where present. FC operates only after that disclosure. The verbatim relay requirement then risks propagating the disclosure into the mailbox and repository.

The root controls already demonstrate that standard output can be suppressed without losing the relevant result.

**Described change** — Redirect standard output to `/dev/null` for both tester access checks, preserve their expected denial diagnostics, and report their exit statuses explicitly. Require the record to exclude protected contents even on unexpected outcomes.

## SHOULD-FIX

### S1. Guest shutdown is not equivalent to console closure

**Evidence** — `rehearsal-min-proposal.md:54,69–71,77,84–85`.

A guest `poweroff` initiates shutdown. VMConnect can remain open and display the powered-off or disconnected state. Shutdown messages can also appear before the VM reaches Off. The exact-output rule can therefore classify a successful shutdown as a deviation.

**Described change** — Treat G7 as a shutdown request and E1 as the authoritative completion check. Allow normal shutdown progress and console-state changes without requiring the window to close. Explicitly permit intermediate VM states during bounded E1 observation.

### S2. The overall deadline lacks an expiry procedure

**Evidence** — `rehearsal-min-proposal.md:77,83–89,93–96`.

A guest check can consume almost the entire 60 minutes before the operator begins a further ten-minute shutdown observation. The document does not say when ordinary work must stop to accommodate that interval or what happens when the overall deadline arrives during FC.

**Described change** — Define the deadline from the start attempt, reserve time for shutdown and final observation, and specify a terminal escalation and recording action at expiry. Record unavailable final results explicitly. Do not introduce forced shutdown or retries.

### S3. H7 conflates non-overwrite with absence of side effects

**Evidence** — `rehearsal-min-proposal.md:21,39,49,89`.

`New-VHD` does not request replacement of an existing file. That supports the non-overwrite condition. It does not establish that every possible creation error leaves no newly created or incomplete artifact. Minute-resolution naming also does not guarantee uniqueness.

**Described change** — Retain the non-overwriting creation operation. Describe an H7 error as an immediate stop with the proposed pathname recorded and any resulting artifact left untouched. Avoid asserting that nothing changed.

### S4. Qualify the guest operation and output claims

**Evidence** — `rehearsal-min-proposal.md:23,28–30,58–71,94–95`.

English locale alone does not uniquely determine GNU coreutils quotation characters. The G1 diagnostic can use typographic quotation marks under a UTF-8 locale. The expected G3 diagnostic is reasonable for the stated password-requiring configuration, but establishes only that `sudo -n true` failed without authentication.

The blanket read-only description also overlooks the root sudo control and intentional shutdown. The existing VM administrator login and elevation need to be distinguished from introducing external credentials.

**Described change** — Fix the diagnostic locale explicitly or define the accepted quotation variants. Limit the sudo claim to the tested invocation. Identify administrative login, elevation, the root sudo control and shutdown as operational exceptions, while preserving the prohibition on supplying candidate or external credentials.

### S5. Section 2 promises more than a stopped run can establish

**Evidence** — `rehearsal-min-proposal.md:27–30,81–89`.

A preflight stop cannot establish the guest results. A failed or unavailable E5 cannot establish unchanged parent hashes. An inaccessible running VM cannot be described as having reached a confirmed safe shutdown merely because the operator stopped issuing commands.

**Described change** — State the results conditionally on completion of the corresponding checks. Distinguish confirmed shutdown, retained attachment, unresolved VM state and unavailable parent verification in the recorded outcome.

## NIT

### N1. The adoption language is stale

**Evidence** — `rehearsal-min-proposal.md:2,8,98–102`; `next-actions.md:66–75`.

The front matter records adoption, while the opening and closing sections still present adoption and the number of review rounds as undecided.

**Described change** — Align the introductory and closing language with Z0's recorded adoption, single review, absence of a repair round and separate execution decision. Preserve criterion 4 as unresolved.

VERDICT: CHANGES