# Independent review of the VSOCK verification proposal

## Summary

The proposal correctly distinguishes socket creation from host connectivity. A disposable guest, a temporary host listener and positive and negative controls are a reasonable way to investigate I1-F1. The proposed Linux addressing, Hyper-V service-ID mapping and Windows Python socket interface are technically sound in principle.

The principal defect is the interpretation of a negative result. A successful connection can demonstrate exposure. A failed connection under the proposed controls cannot establish isolation. The proposal also understates the scope of the host registry change and lacks failure-safe cleanup.

This is a static review only. No commands from the proposed procedure were executed. The iteration-1 observations remain second-hand and incomplete. This review earns no acceptance credit, closes no V obligation and grants no execution approval.

File references below use `proposal` for `docs/verification/bring-up/vsock-verification-proposal.md`. Other bring-up filenames are relative to the same directory.

## BLOCKING

### B1. A negative result cannot support the proposed conclusion

**Evidence:** `proposal:14–18,27–28,82–85,92–95,103`; `iteration-1-observations.md:38–40,56`.

Step 3 equates every non-zero result with inability to reach the host. Step 2 proves that C can connect to a listener bound to C. It does not establish that the subsequent listener is correctly bound, ready and reachable from S under otherwise equivalent conditions.

A wrong VM ID, an expired listener, a guest transport initialization problem, a transient failure or an insufficient timeout can produce the same observation. Even a correctly conducted failure against one service ID cannot establish that no other service is reachable. Line 103 acknowledges the single-service limitation but then draws the broader conclusion anyway.

**Required change:** Define three outcomes.

- **Connectivity demonstrated.** S connects successfully to the intended test listener, with matching host evidence.
- **Connectivity not observed.** The controls pass and S fails to connect to that specific listener under the recorded conditions. The wider isolation question remains unresolved.
- **Inconclusive.** A control fails, setup cannot be verified, an unexpected connection occurs or the observations disagree.

Remove the recommendation to accept I1-F1 on the strength of a non-zero result alone. Preserve evidence of any successful connection even if a later cleanup check fails.

### B2. The positive control does not validate the subject's listener binding

**Evidence:** `proposal:34–35,44,53–59,82–84`; `iteration-1.md:92–100`; `iteration-1-observations.md:44`.

The listener accepts an unspecified command-line VM identifier. The procedure does not identify its authoritative source, require the intended VM to be running before binding, or provide a readiness indication after `listen()` succeeds.

The Windows `AF_HYPERV` address is a pair of GUID strings `(vm_id, service_id)`. The VM identifier must be the intended Hyper-V VM's runtime identity as exposed by Hyper-V management, obtained from the exact VM's `Get-VM` `VMId` property. A VM name, guest machine ID, firmware UUID, disk identifier or checkpoint identifier is unsuitable.

A successful C run cannot detect an incorrect S identifier. The two-VM arrangement also changes more than the integration-service settings.

**Required change:** Require the following for each listener run.

1. Start the intended VM and establish console readiness.
2. Resolve the unique named VM on the local Hyper-V host and record its running state and `VMId` in canonical GUID form.
3. Verify the intended integration-service settings and guest transport availability.
4. Bind using that exact GUID, reject wildcard and special identifiers, and print the effective bound address and a flushed readiness indication after successful `listen()`.
5. Start the guest probe only after readiness. Record the accepted peer and reconcile it with the intended VM.

For a stronger and simpler matched control, consider one disposable test VM with the same VM ID across both configurations, fresh children for each boot and a positive control before and after the disabled-services trial. Keep the actual sealed subject configuration unchanged. If the original two-VM design is retained, explicitly limit what its positive control establishes.

### B3. Registration is host-wide and the fixed service IDs have no mandatory collision check

**Evidence:** `proposal:24–26,39–47,74–75,99–102`; `iteration-2.md:21–25`.

The proposed `GuestCommunicationServices` location and GUID-subkey registration are appropriate for the Windows Hyper-V socket service. That registration belongs to the host. Binding a listener to one VM restricts that listener's intended peer population, but does not make the registry entry VM-specific.

The proposal's claim that every step is bounded to one VM is therefore inaccurate. The production host acquires a temporary service registration visible at host scope. K2 is described as an inventory, with no mandatory stop condition if either fixed GUID already exists. A collision could cause the negative probe to contact an existing service or cleanup to remove someone else's registration.

**Required change:** Before either guest probes anything, require a successful, current inventory of both derived service IDs in the native host registry view. Abort if either exists, if inspection fails or if ownership is uncertain. Create only a previously absent test subkey, fail on a creation collision, and record ownership. Never overwrite an existing registration. Keep the negative ID absent throughout.

Describe the residual host-wide change explicitly for Z0's execution decision. If host-wide registration on the production machine is outside the permitted boundary, use a disposable Hyper-V host or defer the experiment. Do not claim that a VM-specific bind alone eliminates every effect on WSL or other VMs.

### B4. Cleanup is specified only for the successful path

**Evidence:** `proposal:42–46,55–60,85–93,99–102`; `iteration-1.md:121–127`.

Step 2 failure directs the operator to stop. At that point the service may already be registered, the listener may still be active, and disposable VM resources may exist. The same problem arises after interruption, a binding exception, a guest boot failure or an unexpected result.

The listener timeout limits the wait in `accept()`. It does not remove the registry entry or clean up the VMs. Step 4's failed guest connection cannot establish registry removal.

**Required change:** Specify an unconditional cleanup procedure applicable to completion, abort, exception and interruption. It must stop and verify termination of the listener, remove only the registration created by this session, verify the registry against the pre-run inventory, power off the disposable guests, detach their children, remove the temporary VM and its owned resources, discard the children and complete the parent integrity check.

Record cleanup failures separately and stop further trials until Z0 resolves them. Include recovery instructions for an interrupted host session. A short attended manual checklist is sufficient.

### B5. The sealed-parent safeguards need to be explicit for both environments

**Evidence:** `proposal:30–37,87–90`; `iteration-1.md:73–81,89–100,121–127`.

The differencing-child design is appropriate. However, the proposal references H8/H9 without carrying forward the checks that establish what was attached and whether checkpoints are disabled. Its final sequence puts H9 before disposal of the children and does not explicitly require S to be powered off and detached.

This leaves room for an unintended direct parent attachment, an incorrect parent chain or a checkpoint-generated disk to escape the intended procedure.

**Required change:** Require the authoritative D1 value, the parent's read-only attribute and matching H8 before boot. For each VM, verify no NIC, disabled checkpoints, the intended fresh child as its only system disk, the correct parent path, no attached installation media and a basic console session. Record H2/H3 separately for the actual control and subject configurations.

After both VMs are off and their children detached and discarded, verify the parent remains read-only and H9 equals D1. Never attach the parent directly, clear its read-only attribute, merge a child or modify the sealed image.

## SHOULD-FIX

### S1. Distinguish timeout, transport failure and refusal

**Evidence:** `proposal:28,55–59,67–76,84`.

The Linux `AF_VSOCK`, `SOCK_STREAM` and host CID `2` combination is appropriate for a Hyper-V guest using `hv_sock`. The service-ID mapping is correct. Port `0x5EA1` maps to `00005ea1-facb-11e6-bd58-64006a7986d3`, and the adjacent negative port maps correspondingly.

The Windows Python 3.12-or-later construction using `AF_HYPERV`, `SOCK_STREAM`, `HV_PROTOCOL_RAW` and a two-string GUID address is also appropriate, subject to support in the installed interpreter and host.

The guest's `connect_ex()` returns zero on success and ordinarily an errno on connection failure. With a Python socket timeout, expiration can appear as `EAGAIN`/`EWOULDBLOCK` rather than `ETIMEDOUT`. Other setup or address errors can raise exceptions. A ten-second cutoff may expire before the underlying transport resolves the attempt.

**Change:** Record numeric and symbolic errors, elapsed monotonic time and exceptions separately. Close sockets on every path. Define a bounded retry or longer observation window for ambiguous timeouts, with a fresh, confirmed-ready listener where necessary. Treat a timeout as an observation limit. Verify the required Python socket constants are available before registering anything.

### S2. Specify the actual control configuration

**Evidence:** `proposal:27,34–35,83–84`; `iteration-1.md:39–45,92–98`; `docs/increments/008-decomposition.md:82–83`.

“Hyper-V defaults (enabled)” is ambiguous. In particular, Guest Service Interface is commonly disabled by default. A working positive control under defaults would demonstrate connectivity under those observed settings, but would not identify which integration service, if any, accounts for a difference.

The Guest Service Interface and the general Hyper-V socket transport are distinct mechanisms. Disabling integration services should not be assumed to disable `hv_sock`.

**Change:** Specify and record the complete enabled-service set for C. Match generation, firmware, kernel, parent image and relevant VM settings to S. Keep networking and enhanced sessions disabled in both. Draw no causal conclusion about a particular integration service unless that difference is controlled.

### S3. Complete the unexpected-outcome and evidence rules

**Evidence:** `proposal:45,68–76,82–85,92–95`; `iteration-1-observations.md:7,38–44`.

The proposal does not define the disposition of an unexpected success on the negative port, a step-1 success, a step-4 success, or disagreement between the guest result and host acceptance. The listener accepts only once, so an unintended connection can consume the trial.

Iteration 1's H2 result was not individually relayed. Its disabled-services state is the intended configuration and needs fresh verification.

**Change:** Require contemporaneous host and guest observations for each attempt, including VM identity, service ID, actual H2/H3, listener readiness, peer address, return value and elapsed time. Stop probing on unexpected success or mismatched evidence, preserve the observation and enter cleanup. Do not infer a clean baseline from the relayed iteration-1 summary.

### S4. Keep remediation separate from the measurement

**Evidence:** `proposal:16,94–95,109–114`; `iteration-1-observations.md:56`; `docs/increments/008-decomposition.md:82–83`.

A successful connection would establish a guest-to-host path under the tested conditions. It would justify escalation to Z0. The approved baseline's Guest Service Interface requirement and the blocked procedure's `EAFNOSUPPORT` target are different conditions.

Banning `hv_sock` can affect the Hyper-V transport without necessarily removing the entire `AF_VSOCK` family. Removing or blacklisting modules also does not guarantee the expected error if relevant functionality is built into the kernel or another transport remains available.

**Change:** Report demonstrated connectivity to Z0 for disposition. Leave driver selection, resealing and verification of any stronger socket-family prohibition to a separate decision. Remove the unconditional claim that the suggested ban guarantees `EAFNOSUPPORT`.

## NIT

### N1. State the remaining bring-up bound

**Evidence:** `proposal:3,105`; `docs/decisions/0009-bring-up-and-v-disposition.md:8–16`; `iteration-1.md:3–15`.

The proposal correctly retains separate approval and uncredited status. It should also place the experiment explicitly within ADR 0009's existing five-iteration or seven-day limit, whichever comes first.

**Change:** Add one sentence carrying forward that limit and the existing exclusions. No new architecture, persistent service, evidence-ingestion mechanism or lifecycle automation is needed.

### N2. Clarify the scope of the host change

**Evidence:** `proposal:35,39–43,89`.

Calling the listener the only host change overlooks creation of the control VM, its configuration and its storage, as well as the registry entry.

**Change:** List temporary host resources and distinguish disposable VM resources from the host-wide service registration and the VM-specific listening socket.

## Disposition

The proposal is appropriately motivated and can remain a small, uncredited bring-up experiment. Its addressing and socket API choices do not require redesign. The necessary revisions concern the strength of the inference, control identity, bounded host exposure, unconditional rollback and parent protection.

A revised document requires independent review before Z0's separate execution decision. No execution, reseal, driver change or closure of I1-F1 is authorised by this review.

VERDICT: CHANGES