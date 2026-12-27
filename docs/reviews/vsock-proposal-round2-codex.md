# Independent review of the VSOCK verification proposal — round 2

## Summary

Revision 2 substantially improves the experiment. The matched P1–T–P2 design, fresh differencing children, narrower interpretation of negative results and separation of measurement from remediation address the principal design concerns from round 1.

Three blocking problems remain. The probe does not implement the stated stop rules, the host registration procedure does not reliably establish exclusive ownership, and unconditional cleanup can destroy resources that this session did not create.

The proposed socket families, protocols, GUID address tuple, Linux host CID and port mapping remain appropriate in principle. The remaining issues concern how the supplied procedure operates and what its observations establish.

This is a static review of `e1d055c..HEAD`. No proposed commands were executed. Platform behaviour has not been empirically verified. This review grants no execution approval, earns no acceptance credit and closes no V obligation.

References use `proposal` for `docs/verification/bring-up/vsock-verification-proposal.md`. Other bring-up filenames are relative to the same directory.

## Round-1 disposition

| Item | Status | Evidence and assessment |
|---|---|---|
| B1 | RESOLVED | `proposal:11–19,151,167–169`. Three outcomes are distinguished, wider isolation remains unresolved after a negative result, and demonstrated connectivity survives subsequent cleanup failure. |
| B2 | PARTLY RESOLVED | `proposal:32–48,87–91,98–106`. One VM identity, matched controls, running-state verification, special-ID rejection and peer reconciliation are specified. READY echoes the requested address. Per-boot guest transport verification is missing. |
| B3 | PARTLY RESOLVED | `proposal:65–83`. Host-wide scope and native-view inventory are explicit. The literal registry paths and creation procedure do not establish exclusive ownership reliably. |
| B4 | PARTLY RESOLVED | `proposal:92,153–163`. Cleanup covers interruption and abort in principle. VM and folder ownership, listener identification and recovery after a failed cleanup step remain unsafe or underspecified. |
| B5 | RESOLVED | `proposal:32–40,50–59,87,92,161–163`. The proposal specifies the authoritative digest, read-only parent, fresh child chain, pre-boot checks, prohibited operations and final integrity check after disposal. |
| S1 | PARTLY RESOLVED | `proposal:83,103–110,116–134`. Numeric and symbolic errors, monotonic timing, exceptions, socket closure and a longer observation window are present. The retry instructions do not correspond to an independently repeatable attempt. |
| S2 | RESOLVED | `proposal:32–48,58`. The positive controls explicitly enable all services and record their membership. The trial disables all services. No individual-service causal inference is claimed. |
| S3 | PARTLY RESOLVED | `proposal:87–92,113–151`. Evidence requirements and unexpected outcomes are substantially improved. The executable probe continues after conditions requiring an immediate stop. |
| S4 | RESOLVED | `proposal:19,28,165–169`. Remediation requires separate disposition and a module ban is no longer claimed to guarantee `EAFNOSUPPORT`. |
| N1 | RESOLVED | `proposal:5–6,169`; `docs/decisions/0009-bring-up-and-v-disposition.md:8–16`. The existing bring-up limit, exclusions and uncredited status are carried forward. |
| N2 | RESOLVED | `proposal:61–69`. Disposable VM resources, host-wide registration and VM-specific listening socket are distinguished. |

## BLOCKING

### B6. The executable probe violates the immediate-stop rule

**Evidence:** `proposal:113–128,131–146,151`.

The guest loop always advances from `0x5EA2` to `0x5EA1`. A successful negative-port connection prints `OK`, closes the socket and proceeds directly to the registered service. An exception likewise prints `EXC` and continues.

Section 6 requires probing to stop immediately on an unexpected negative-port success. The operator cannot reliably intervene between iterations. The statement that running the negative port first prevents consumption of the listener does not address this control-flow problem.

There is also no opportunity to reconcile the first observation with the host before the second connection. An unexpected host acceptance can consume the single-use listener.

The Ubuntu Python 3.10 socket construction and `connect_ex((2, port))` call are appropriate. The defect is in the sequencing around them.

**Required change:** Make each invocation perform exactly one specified attempt, or implement an explicit stop before advancing. Require inspection of the negative result and corresponding host state before attempting the registered service. An unexpected success, exception or unverified setup must enter the prescribed inconclusive disposition and cleanup. Preserve any demonstrated connectivity according to line 151.

### B7. Registry inventory and creation do not establish exclusive ownership

**Evidence:** `proposal:66,71–81,160`.

R0 tests only two literal subkey names containing braces. Registry subkey names are strings. A GUID written without braces is a different registry path, even when it represents the same service identifier. The inventory therefore cannot establish the claimed absence of both service IDs across their textual representations.

The proposed `New-Item` command also relies on the absence of `-Force` as proof of exclusive creation. A preliminary existence check followed by creation is insufficient to establish ownership if another registration appears between those operations. PowerShell provider errors can be non-terminating, so the subsequent instruction to set `ElementName` must be conditional on verified creation.

These are consequential distinctions on a production host. An ambiguous creation must never lead to modification or removal of an existing registration.

**Required change:** Inventory the native registry root successfully, parse existing GUID subkey names and compare their normalized identifiers with both proposed IDs. Abort on collision or inspection uncertainty. Use a creation operation that distinguishes a newly created key from an existing key, require successful creation before writing `ElementName`, and retain sufficient ownership information for recovery. Make registry-operation errors terminating. Verify the resulting registration and the absence of the negative ID before probing. Apply the same normalized inventory during cleanup.

### B8. Unconditional cleanup can remove an unrelated VM or directory

**Evidence:** `proposal:32,65,78–80,87–88,148,155–163`.

The registry has an explicit ownership rule. The VM and storage do not.

The fixed VM name and folder have no mandatory pre-creation absence check. The first VM uniqueness requirement occurs after the child has been attached and the VM started. Cleanup then directs the operator to remove a VM by name with `-Force` and delete its folder.

Consider an abort during registry inventory, before creation of any disposable VM. Section 7 still applies. If an existing VM or directory has the proposed name, C3 and C4 can act on resources belonging to another session. The same risk arises following an interrupted session or a changed VM identity, which line 148 explicitly treats as a cleanup trigger.

A matching name is insufficient evidence of ownership.

**Required change:** Require successful absence checks for the proposed VM name and storage directory before creation. Record the identity of the newly created VM and the exact owned storage paths before attachment or boot. Use that recorded identity for subsequent VM operations and removal. Cleanup must skip resources never created by this session and refuse destructive operations wherever ownership cannot be reconciled. Preserve the ownership record across an interrupted host session.

No changes to the sealed VM or parent are necessary.

## SHOULD-FIX

### S5. READY does not report the effective binding or establish a complete observation window

**Evidence:** `proposal:88–91,98–110,132–134`.

The listener uses the correct general Windows Python 3.12 `AF_HYPERV` construction. However, `print("READY", vm, svc, ...)` prints the input values. It does not inspect the resulting socket address.

READY also precedes `settimeout(180)`. The timeout handler covers the entire setup and acceptance sequence, so a timeout exception during setup could be reported as `NO CONNECTION`. The procedure provides no timing evidence that the listener remained available throughout the registered-service attempt.

Finally, `accept()` returns a peer address tuple. Only its VM-ID component should be compared with the recorded VM GUID, with both values normalized.

**Change:** Complete setup before READY, obtain and verify the effective bound address using `getsockname()` where supported, and treat unavailable or inconsistent binding evidence as inconclusive. Restrict the no-connection timeout handling to the acceptance operation. Record the listener observation interval and compare the normalized peer VM-ID component with the recorded identity. Ensure accepted sockets also close on exceptional paths.

### S6. Timeout retries and transport failures need an executable disposition

**Evidence:** `proposal:16–17,87–92,116–142`; `iteration-1.md:104–115`; `iteration-1-observations.md:38–44`.

The retry instruction says to repeat *that attempt* with a fresh listener. The supplied probe always attempts both ports. Repeating it can generate another registered-service connection when only the negative attempt timed out.

The existing listener may also still be waiting in `accept()` when a guest timeout occurs. Starting another listener before stopping and verifying termination of the first can cause a binding failure.

The expected-results table accepts any non-zero negative-port result. A local address, resource or transport error can satisfy that condition without establishing a meaningful negative control. Likewise, a guest socket-construction exception provides no connection observation.

Iteration 1's relayed module and device observations do not establish transport availability on each new boot.

**Change:** Specify a single-port retry, retire the previous listener before rebinding, and require a fresh READY indication. Distinguish setup and transport errors from an observed connection failure. Record guest interpreter support and the relevant transport observations on each boot before interpreting results. Explicitly classify a repeated negative-control timeout consistently across P1, T and P2, and prevent an invalid control from supporting a negative conclusion.

### S7. Listener recovery and independent cleanup steps need clearer failure handling

**Evidence:** `proposal:105–110,155–163`.

C1 requires identifying a Python process by its listener arguments, but the stated `Get-Process` check does not ordinarily display command-line arguments in Windows PowerShell. Closing a window is also an unreliable recovery instruction after the original host session has been lost.

Line 155 says nothing further is attempted after any cleanup failure. A failure to verify registry removal could consequently leave the disposable VM running and prevent the final parent integrity observation.

**Change:** Record the listener process identity when launched and specify an available process inspection method that verifies its command line and identity before termination. Distinguish stopping further trials from completing independent, safe cleanup steps. Record unresolved cleanup failures separately, continue safe containment and integrity checks where possible, and leave ownership-dependent destructive operations to Z0 when identity is uncertain.

## NIT

### N3. The interpreter preflight unnecessarily selects exactly Python 3.12

**Evidence:** `proposal:83,94`.

The listener permits Python 3.12 or later, but `py -3.12` requests the 3.12 interpreter specifically. A host with only a later supported interpreter could fail this preflight.

**Change:** Select and record one installed supported interpreter, verify its version and required constants, and use that same interpreter for the listener.

### N4. Preserve the distinction between intended and observed iteration-1 settings

**Evidence:** `proposal:32,45,48`; `iteration-1-observations.md:7,44`.

The matched configuration is well specified, but the statement that the trial is disabled “as sealed” can be read as confirmation of the original iteration-1 H2 result. That result has not been individually relayed.

**Change:** Describe the trial as reproducing the intended sealed configuration, with its actual disabled-service state established by the fresh H2/H3 observations.

## Disposition

The experiment remains within the intended scope of a bounded, disposable, uncredited bring-up investigation. No new architecture is required.

The blocking issues concern immediate-stop behaviour and ownership of temporary production-host resources. They prevent approval of revision 2 as written.

This is the second and final permitted review round. The review budget is exhausted. Further disposition belongs to Z0. No execution, registry change, VM creation, driver change, reseal or closure of I1-F1 is authorised by this review.

VERDICT: CHANGES