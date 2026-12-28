# Criterion 4 brief — round 2 independent review

## Summary

Revision 2 substantially improves the brief and probe. The privilege-sensitive control is appropriately scoped, the resolver claim is accurate, the guest source is better protected, and the expected parent hashes agree with the iteration 3 record.

Three host-procedure defects remain blocking. The PowerShell blocks lack an explicit execution boundary, the cleanup ownership rule conflates two different milestones, and the instructions for initializing cleanup in a new window omit `Need`. The shutdown and console-failure paths also need clarification.

Static review only, covering `git diff 04dea81..HEAD` and the specified context. I executed no Python, probe, PowerShell, Hyper-V operations, tests or builds. I changed no files or status.

The SHA-256 of both the committed probe and the working-tree file matches `criterion-4-brief.md:35` exactly:

`615c53473f6eea0721df395f13ab49dc7e22f394bd92b6b9510e02b2e6cb545d`

All file references below are relative to `docs/verification/bring-up/` unless otherwise stated.

## Round 1 disposition

| Finding | Status | Evidence and assessment |
|---|---|---|
| B1 — Host starting conditions | PARTLY RESOLVED | `criterion-4-brief.md:46-76`. The initialization, hashes, attributes, isolation and attachment checks are present. Reliable termination of the pasted commands and the distinction between absence and successful creation remain outstanding. |
| B2 — Stop paths and disposal | PARTLY RESOLVED | `criterion-4-brief.md:75-76,108-133,142`. Common cleanup, a deadline, shutdown recovery and recording are specified. Cleanup initialization, ownership, shutdown sequencing and failure handling remain defective. |
| B3 — Sudo predicate | RESOLVED | `rehearsal-probe.py:34-41`; `criterion-4-brief.md:28,87,100-104`. The predicate requires exit 1 and the expected diagnostic. The diagnostic is retained, the exact-record rule rejects additional diagnostics, and G6 separately checks authorization. |
| S1 — Negative-control scope | RESOLVED | `criterion-4-brief.md:24-28,100-101`. The four privilege-sensitive checks and five shared observations are distinguished explicitly. |
| S2 — Resolver interpretation | RESOLVED | `rehearsal-probe.py:27-31`; `criterion-4-brief.md:27,100,104`. The claim is limited to one failed lookup, the EAI value is retained, and successful resolution is a finding. |
| S3 — Source and import location | RESOLVED | `criterion-4-brief.md:82-91`. A fresh root-owned directory, readable source, full hash comparison and isolated Python invocations address the original concern. |
| S4 — Permissions and scratch | RESOLVED | `rehearsal-probe.py:17-22,32-33,46-56`; `criterion-4-brief.md:42,100-104`. The predicate requires `EACCES`, scratch is under `/tmp`, removal is checked, and incomplete output is a finding. |
| N1 — Dependencies and writes | RESOLVED | `criterion-4-brief.md:36-39`. Python dependencies, external commands and explicit scratch writes are distinguished accurately. |
| N2 — Terminal record and timing | RESOLVED | `criterion-4-brief.md:51-54,71,95,130,137-142`. Full digest comparisons, timing, operator, delegation, attempts and cleanup outcome are specified. A minor clarification for aborted records appears below. |

## BLOCKING

### B4. The pasted PowerShell commands do not guarantee termination of the entire procedure

**Evidence:** `criterion-4-brief.md:46-73,119-133`.

`Need` correctly throws when its Boolean argument is false. `$ErrorActionPreference='Stop'` promotes ordinary nonterminating PowerShell errors to terminating errors. Within one script invocation, these are appropriate mechanisms.

However, neither displayed sequence is enclosed in a script block or another explicit compound invocation. Pasting multiple complete statements into an interactive PowerShell host can submit them as separate commands. The instruction to paste everything together does not establish a single execution boundary across console hosts and paste modes.

A terminating error in one submitted command does not prevent subsequent separately submitted commands from running. Consequently, a failed absence check could be followed by creation or attachment commands, and a failed cleanup identity check could be followed by detachment or deletion.

This is particularly consequential at lines 122–125. The removal commands rely on preceding checks having terminated the entire sequence on failure.

**Required change:** Enclose each complete sequence in an explicit, single PowerShell invocation, such as a dot-sourced script block, with initialization and guards inside that boundary. Preserve the variables and function needed by cleanup, or initialize cleanup independently. Require stopping and preserving state on any PowerShell error in C, including errors outside `Need`.

No additional script file or automation framework is necessary.

### B5. `P-CHILD` does not establish ownership of a child disk

**Evidence:** `criterion-4-brief.md:57-66,75-76,120-126,159`; `iteration-3.md:162-168`; `iteration-3-observations.md:141-146`.

Line 76 equates passing `P-CHILD` with reaching `CREATED`. Seven intervening checks and the `New-VHD` operation separate those milestones.

A failed parent hash check, isolation check or `New-VHD` command occurs after `P-CHILD` without establishing successful creation. Absence at an earlier instant cannot establish ownership of a subsequently observed file.

For example, a child appearing after the absence check could cause `New-VHD` to fail because the destination already exists. If that disk also has D2 as its parent, cleanup C would accept and delete it under the documented rule.

Checking the parent establishes lineage. It does not identify which session created the disk.

There is a related ordering weakness in C. Line 123 detaches a matching pathname before line 125 checks its parent. The iteration 3 cleanup record describes checking the expected child, SCSI location and parent before detachment.

**Required change:** Distinguish three cases explicitly:

1. Before successful creation, preserve any unexpected file or attachment for Z0.
2. If creation fails or its outcome is uncertain, record the state and let Z0 decide. Do not infer ownership from `P-CHILD`.
3. After recorded successful creation, permit cleanup of that session's child. Verify the expected attachment and parent before detaching, then verify detachment before deleting.

A recorded successful-creation marker and an operator rule are sufficient for this bounded rehearsal.

### B6. Cleanup C cannot initialize `Need` in a new PowerShell window as instructed

**Evidence:** `criterion-4-brief.md:49-53,117-125`.

Line 117 instructs the operator to rerun the first four lines of §3 to restore the variables and `Need`.

The first four executable lines are:

1. `$ErrorActionPreference`
2. VM and path assignments
3. `$D1`
4. `$D2`

The function definition is the **fifth** line.

In a new window, the first `Need` invocation therefore fails with a command-not-found error. With a correctly bounded sequence, cleanup stops immediately. With the present interactive-paste ambiguity, subsequent destructive commands may still be submitted without their guards.

**Required change:** Include the function definition explicitly in cleanup initialization. Prefer identifying the initialization statements by their contents or supplying a complete, independently usable cleanup block. Retain the successful-creation evidence required by B5 when changing windows.

## SHOULD-FIX

### S5. Shutdown confirmation and console failure need an unambiguous transition to cleanup

**Evidence:** `criterion-4-brief.md:71-76,108-120,133`.

Paths N and S direct the operator to cleanup immediately after requesting `poweroff`. The first cleanup check requires the VM already to be Off. Guest shutdown can still be in progress, so an ordinary successful shutdown can trigger a cleanup STOP before the ten-minute recovery rule becomes applicable.

There is also no explicit route for a successful `Start-VM` followed by unavailable or failed VMConnect. `vmconnect` is a native executable. Windows PowerShell's `$ErrorActionPreference='Stop'` does not generally convert its nonzero exit status into a terminating PowerShell error. Successful process launch also does not establish a usable console.

The prescribed ten-minute interval starts after `poweroff`, which may be impossible to issue in that situation.

**Suggested change:** Require the operator to wait for confirmed Off before entering C. Start the bounded recovery interval when shutdown is requested or when console access proves unavailable. Route inability to issue shutdown, a failed connection and an uncertain start outcome to Z0's existing recovery decision. Preserve the prohibition on automatic forced shutdown.

### S6. The exact expected record contains a trailing-space discrepancy and ambiguous variable values

**Evidence:** `rehearsal-probe.py:6,35-39,46-54`; `criterion-4-brief.md:99-104`.

With successful root `sudo -n true` and empty stderr, `m` is the empty string. The formatting expression `"%d %s" % (p.returncode, m)` produces `0` followed by one space.

The actual root line is therefore `FAIL sudo_n_refused 0` with a trailing space before the newline. The displayed G7 expectation omits that space, while line 104 requires exact agreement.

G7 also says the five passing observations have the same values as G5. The scratch directory is independently generated for each invocation. Its pathname need not be identical. The resolver result must satisfy the stated failure predicate, but two offline lookups are not guaranteed to return identical EAI values.

**Suggested change:** Define G7 against the same per-check expectations as G5, allowing an independently generated scratch pathname and recording each resolver code separately. Remove the trailing space from the formatted sudo value or explicitly define comparison to disregard trailing whitespace. Recalculate the probe digest if its source changes.

### S7. The brief overstates exception handling

**Evidence:** `criterion-4-brief.md:42,104,164`; `rehearsal-probe.py:7-16,27-31,34-42`.

The claim that every check catches its errors and reaches the summary is stronger than the implementation.

For example, socket timeout setup is outside an exception handler, `connect_ex` is protected by `finally` for closure without a general error handler, and `pwd.getpwuid` can raise `KeyError`. Text decoding of subprocess output can also raise an exception outside the listed handlers.

These are not expected results on the stated baseline. The existing missing-summary and traceback rules already provide an adequate disposition if they occur.

**Suggested change:** Narrow lines 42 and 164 to say that the probe handles selected expected errors and that any unhandled exception or incomplete result is a finding. Additional generic exception-handling machinery is unnecessary.

## NIT

### N3. Distinguish unavailable timestamps from missing evidence

**Evidence:** `criterion-4-brief.md:54,71,130,133,142`.

A preflight stop can occur before `boot`, and a cleanup failure can prevent `end` from being printed.

**Suggested change:** Record unavailable milestones as such and record the operator-observed stop time for aborted attempts.

### N4. Clarify the abbreviated probe digest

**Evidence:** `criterion-4-brief.md:35,99`.

The displayed suffix `6cb545d` is correct but contains seven hexadecimal characters. The other digest abbreviations conventionally use eight at each end.

**Suggested change:** Display `615c5347…e6cb545d`. The full comparison remains authoritative.

## Static assessment of the comparisons and §5 expectations

The full D1 and D2 constants at `criterion-4-brief.md:51-52` match `iteration-3-observations.md:143-146`.

For the intended single VM, the PowerShell enum comparisons against `'Off'` and `'SCSI'`, the numeric controller comparisons, the case-insensitive Windows pathname and hexadecimal hash comparisons, the array counts and the short-circuit attachment predicates are appropriate. The identified host defects concern execution boundaries, ownership and recovery.

The probe uses Python 3.10-compatible syntax and standard-library APIs. Both specified `python3 -I` invocations retain the explicit script argument and `tester` argument. Isolated mode does not erase the ordinary environment variables inspected by `no_agent_env`.

| Observation | Static assessment |
|---|---|
| G3 | Full SHA-256 correct. |
| IPv4 and IPv6 | `101` (`ENETUNREACH`) is expected for both numeric destinations with the recorded routing state and available address families. |
| Name lookup | A `socket.gaierror` is expected on the stated offline baseline. No particular EAI value is guaranteed. |
| `/root` and `/etc/shadow` | `13` (`EACCES`) is expected for ordinary `tester` permissions. Root should obtain `allowed` for both. |
| Tester sudo | Exit 1 with `sudo: a password is required` is a reasonable expected English diagnostic for the stated noninteractive invocation. It depends on guest policy and locale. Additional diagnostics remain findings under the exact-record rule. |
| Root sudo | Exit 0 with empty stderr is expected. The printed line has the trailing-space discrepancy in S6. |
| Identity | `tester` and `root` respectively are correct. |
| Agent variables | `[]` is consistent with the intended console environment for both invocations. |
| Scratch | A fresh `/tmp/...` pathname is expected independently for each invocation. |
| G5 summary | `RESULT ok 9/9`, exit 0, is correct if all nine expectations hold. |
| G7 summary | `RESULT problems 5/9`, exit 1, is correct for the four specified failures and five shared passes. |
| Cleanup C | The expected successful outcome is appropriate, subject to B4–B6 and S5. |

The expected probe counts and exit statuses are correct. The exact textual record requires the qualifications in S6. This assessment is static and supplies no empirical verification.

## Scope and disposition

Revision 2 remains appropriately small for criterion 4. No additional architecture, connected guest control, input medium, runner, evidence-ingestion system or VSOCK probe is warranted.

The blocking findings concern safe operation of the newly supplied host instructions. This is the second CHANGES verdict. Under ADR 0002, the review limit is exhausted and the matter requires escalation to Z0. This review makes no repository status change.

No execution or new VM iteration is authorized. I1-F1 remains OPEN. There is no clearance, acceptance credit or V closure.

VERDICT: CHANGES