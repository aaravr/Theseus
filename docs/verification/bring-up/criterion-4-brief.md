---
status: blocked
author: claude
reviewer: codex (read-only)
round: 2
---

# Criterion 4 brief: one bounded rehearsal with a reviewed probe

Authority: ADR 0009, and Z0's decision of 2026-12-28 (`iteration-3-observations.md` §12). **This is a brief only.** Nothing in it may be executed until:
- this brief receives a Codex `VERDICT: GO`; and
- Z0 separately approves execution.

The rehearsal earns no credit, no clearance and no V closure. **I1-F1 (VSOCK) stays OPEN**: the rehearsal creates no `AF_VSOCK` socket and probes nothing over VSOCK.

Revision 2 answers `docs/reviews/criterion-4-brief-round1-codex.md`. §9 maps each finding to its change.

## 1. Purpose and claim

Bring-up criteria 1–3 are met for D2. Criterion 4 asks for "a bounded rehearsal with a reviewed probe, and the automation, kept as small as possible". On a fresh child of D2, the rehearsal records two runs of one reviewed probe:
- **as `tester`**, the unprivileged subject;
- **as `root`**, a negative control.

**What it claims, and no more:**
- **Four privilege-sensitive checks are non-vacuous.** `root_dir_denied`, `shadow_denied`, `sudo_n_refused` and `user_is_tester` are expected to pass as `tester` and fail as `root`. So each of them tells a denial from an allowed action.
- **Five shared observations hold for both identities**, with no complementary control: `tcp4_unreachable`, `tcp6_unreachable`, `name_unresolved`, `no_agent_env` and `scratch_tmp_writable`. They're observations on this baseline. The negative control doesn't show that they're non-vacuous.
- `name_unresolved` means only that one name didn't resolve through the guest's configured resolver. Network isolation rests on the host guards (no NIC) and the two numeric connects, not on it.
- `sudo_n_refused` shows only that `tester` couldn't run `true` through `sudo` non-interactively. That `tester` has no sudo rule is a separate observation (`sudo -l -U tester`, step G6).

## 2. What is reviewed

| Item | Value |
|---|---|
| Probe | `docs/verification/bring-up/rehearsal-probe.py`, 59 lines, 2158 bytes, no tabs |
| Probe SHA-256 | `615c53473f6eea0721df395f13ab49dc7e22f394bd92b6b9510e02b2e6cb545d` |
| Python dependencies | Standard library only. No `AF_VSOCK` |
| Guest commands it needs | `sudo` and `true`, found on `PATH` |
| Network use | Two numeric TCP `connect_ex` attempts (3-second timeout), both expected to fail, and one `getaddrinfo` |
| Writes | One explicit scratch directory under `/tmp` with one payload file, both removed. This is not an exhaustive count of filesystem writes: `sudo` may log, for example |
| Static check by Claude | `ast.parse` only: it parses. **It has never been run.** No agent runs repository code before 0A.R |

Every check prints one `PASS` or `FAIL` line with the value it saw. The probe catches the errors it expects, so an error inside one check becomes a `FAIL` line, not a crash. It ends with `RESULT ok|problems <passed>/<total>`. A missing `RESULT` line, a traceback or incomplete output is a finding.

## 3. Host: guarded preflight and start (Z0, elevated PowerShell)

Paste it as one block. `Need` throws on any false condition. With `$ErrorActionPreference='Stop'`, any command error also stops the block, so nothing after a failure runs.

```powershell
$ErrorActionPreference='Stop'
$vm='theseus-bringup'; $d='F:\theseus-vm\bringup'; $p="$d\system.vhdx"; $n="$d\system-2.vhdx"; $c="$d\child4-r.vhdx"
$D1='7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083'
$D2='4414748EFA49E0B2464FBCB8848B1AB1E9A4FEC7E09B00F4B24D26A058E05E63'
function Need($ok,$what){ if(-not $ok){ throw "STOP: $what" }; "ok   $what" }
"start " + (Get-Date).ToUniversalTime().ToString('u')
Need ((Get-VM $vm).State -eq 'Off') 'VM is Off'
Need (@(Get-VMHardDiskDrive -VMName $vm).Count -eq 0) 'no disk attached'
Need (-not (Test-Path $c)) 'child4-r absent'                                   # P-CHILD
Need ((Get-Item $p).IsReadOnly -and (Get-Item $n).IsReadOnly) 'both parents read-only'
Need ((Get-FileHash $p -Algorithm SHA256).Hash -eq $D1) 'system.vhdx = D1'
Need ((Get-FileHash $n -Algorithm SHA256).Hash -eq $D2) 'system-2.vhdx = D2'
Need (@(Get-VMNetworkAdapter -VMName $vm).Count -eq 0) 'no network adapter'
Need (@(Get-VMIntegrationService -VMName $vm | Where-Object Enabled).Count -eq 0) 'no integration service enabled'
Need (@(Get-VMSnapshot -VMName $vm).Count -eq 0) 'no snapshot'
New-VHD -Path $c -ParentPath $n -Differencing | Out-Null                       # CREATED: from here, cleanup C applies
Need ((Get-VHD $c).ParentPath -eq $n) 'child4-r parent is system-2.vhdx'
Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $c
$a=@(Get-VMHardDiskDrive -VMName $vm)
Need ($a.Count -eq 1 -and $a[0].Path -eq $c -and $a[0].ControllerType -eq 'SCSI' -and $a[0].ControllerNumber -eq 0 -and $a[0].ControllerLocation -eq 0) 'only child4-r, at SCSI 0:0'
Set-VMFirmware -VMName $vm -FirstBootDevice $a[0]
Need (@(Get-VMNetworkAdapter -VMName $vm).Count -eq 0) 'still no network adapter'
"boot  " + (Get-Date).ToUniversalTime().ToString('u')
Start-VM $vm; vmconnect localhost $vm
```

- **A stop at or before `P-CHILD`:** nothing has been changed. Don't run cleanup C, because a pre-existing `child4-r.vhdx` isn't this session's to delete. Record the output; Z0 decides.
- **A stop after `P-CHILD`** (that is, after `CREATED`): go to cleanup C. Because `P-CHILD` passed, any `child4-r.vhdx` present was created by this session.

## 4. Guest (`vmadmin`, then `sudo -i`)

| Step | Command | Expected |
|---|---|---|
| G1 | `mkdir -m 755 /opt/rh && cd /opt/rh` | No output. It fails if `/opt/rh` already exists: then stop (path S) |
| G2 | `cat > /opt/rh/p.py`, type the probe exactly, then Ctrl-D. The file must end with a single newline | — |
| G3 | `sha256sum /opt/rh/p.py` | **Stop rule T:** the full hash equals §2. If not, retype once (G2 again). If the second attempt differs too, go to path S. Never edit the file to fit, and never run a file whose hash differs |
| G4 | `chmod 644 /opt/rh/p.py && ls -ld /opt/rh /opt/rh/p.py` | `drwxr-xr-x root root` and `-rw-r--r-- root root` |
| G5 | `runuser -u tester -- python3 -I /opt/rh/p.py tester; echo "exit=$?"` | §5, row G5 |
| G6 | `sudo -l -U tester` | `User tester is not allowed to run sudo on …` |
| G7 | `python3 -I /opt/rh/p.py tester; echo "exit=$?"` (as root) | §5, row G7 |
| G8 | `poweroff` | — |

`-I` (isolated mode) keeps the script's directory and user site-packages off the import path, and ignores `PYTHON*` variables. `/opt/rh` is root-owned and not writable by `tester`. The cleanup and the deadline in §6 apply throughout.

## 5. Expected record (fixed before the run)

Every comparison uses the **full** values: D1 and D2 as in §3, which are the values in `iteration-3-observations.md` §6 and §9. Shortened values below are for display only.

| Step | Expected |
|---|---|
| G3 | `615c5347…6cb545d  /opt/rh/p.py` (full value in §2) |
| G5 (`tester`) | In order: `PASS tcp4_unreachable 101`; `PASS tcp6_unreachable 101`; `PASS name_unresolved <EAI value, recorded as seen>`; `PASS root_dir_denied 13`; `PASS shadow_denied 13`; `PASS sudo_n_refused 1 sudo: a password is required`; `PASS user_is_tester tester`; `PASS no_agent_env []`; `PASS scratch_tmp_writable /tmp/<random>`. Then `RESULT ok 9/9` and `exit=0` |
| G7 (`root`) | `FAIL root_dir_denied allowed`; `FAIL shadow_denied allowed`; `FAIL sudo_n_refused 0`; `FAIL user_is_tester root`. The other 5 lines `PASS`, with the same values as G5. Then `RESULT problems 5/9` and `exit=1` |
| Cleanup C | Every `Need` line `ok`, and its final line printed |

**Pass:** every row matches exactly. **Any other result is a finding**, including a different errno, any successful name resolution, a missing line or an exception. It's recorded verbatim, and Z0 decides on it. The run is never repeated to get a better result: a repeat needs Z0's decision and counts against the budget.

## 6. Every way the run ends

**Deadline:** 90 minutes from the `boot` time printed in §3.

| Path | When | Action |
|---|---|---|
| N (normal) | G8 done | Cleanup C |
| S (stop) | Stop rule T fails; G1 fails; any unexpected output; the operator interrupts; or a guest command makes no progress for 2 minutes (Ctrl-C it first) | `poweroff` at the console, then cleanup C |
| D (deadline) | The deadline passes before N | As S |
| F (forced off) | 10 minutes after `poweroff`, `(Get-VM $vm).State` still isn't `Off` | Z0 decides whether to run `Stop-VM $vm -TurnOff`. The child is disposable, and both parents are read-only and never written. Then cleanup C |

**Cleanup C** (elevated PowerShell). If it's a new window, first re-run the first four lines of §3: the variables and `Need`.

```powershell
Need ((Get-VM $vm).State -eq 'Off') 'VM is Off'
$a=@(Get-VMHardDiskDrive -VMName $vm)
Need ($a.Count -eq 0 -or ($a.Count -eq 1 -and $a[0].Path -eq $c)) 'attached: nothing, or only child4-r'
if($a.Count -eq 1){ Remove-VMHardDiskDrive -VMName $vm -ControllerType $a[0].ControllerType -ControllerNumber $a[0].ControllerNumber -ControllerLocation $a[0].ControllerLocation }
Need (@(Get-VMHardDiskDrive -VMName $vm).Count -eq 0) 'no disk attached'
if(Test-Path $c){ Need ((Get-VHD $c).ParentPath -eq $n) 'child4-r is a child of system-2.vhdx'; Remove-Item $c }
Need (-not (Test-Path $c)) 'child4-r absent'
Need ((Get-Item $p).IsReadOnly -and (Get-Item $n).IsReadOnly) 'both parents read-only'
Need ((Get-FileHash $p -Algorithm SHA256).Hash -eq $D1) 'system.vhdx = D1'
Need ((Get-FileHash $n -Algorithm SHA256).Hash -eq $D2) 'system-2.vhdx = D2'
"end   " + (Get-Date).ToUniversalTime().ToString('u')
```

If any `Need` in C stops, change nothing more. Keep the state as it is, record it, and Z0 decides. **Every attempt is recorded**, aborted ones and cleanup failures included.

## 7. Bounds, operator and recording

- One session, one child (`child4-r`). The 90-minute deadline is in §6. Stop rule T allows one retype.
- If executed, this is **bring-up iteration 4 of 5**. The 7-day bound ends on 2027-01-02.
- Nothing from the candidate, the runner, the hidden tests or any credentials enters the VM. The probe is new, written for this rehearsal, and typed in.
- `evidence.py`, `make_input.py` and the blocked `docs/verification/vm/` scripts are not used. There's no new automation beyond the two PowerShell blocks above.
- Operator: Z0, or Codot by delegation as in iteration 3 (a procedural deviation, disclosed, with no credit). Elevation, the `vmadmin` password and decision F stay with Z0.
- **Record:** Codot relays everything through the mailbox: the operator and any delegation; the `start`, `boot` and `end` times; the T attempt count; the complete output of §3, G1–G8 and C; and the path taken (N, S, D or F). Claude records each relay verbatim in `rehearsal-observations.md`, with its SHA-256, and compares it with §5.

## 8. Deliberately out of scope

Each of these is left out to keep the rehearsal small. None of them is demonstrated here. They're deferred to the procedure that criterion 5 approves:
- input media and their hash verification (old R3, R6);
- output collection and unexpected outputs (R4);
- timeouts and cleanup of escaped processes (R5);
- a synthetic launcher user (R2);
- Podman and images (R7);
- any VSOCK check (I1-F1).

## 9. Round 1 findings and changes

| Finding | Change |
|---|---|
| B1: host starting conditions | §3 is self-contained: its own variables, full D1 and D2, and `Need` with `ErrorActionPreference='Stop'`. It checks Off, no disk, child absent, both parents read-only with their full hashes, no NIC, no integration service and no snapshot. It also checks the new child's creation and parent, its sole SCSI 0:0 attachment and the NIC again before `Start-VM` |
| B2: stop and timeout paths | §6: paths N, S, D and F all lead to one cleanup C. C confirms Off, checks the attached disk's identity before detaching, verifies the detachment, deletes only this session's child (guaranteed by `P-CHILD`), and makes the final observations. The deadline, stall handling and Z0's forced-off decision are defined. Aborted attempts are recorded |
| B3: sudo predicate | The probe now requires return code 1 and the stderr text `a password is required`, and prints both. Any other code, a timeout or an exec error is `FAIL`. The claim is narrowed (§1). The no-rule observation is G6 |
| S1: negative-control claim | §1 splits the four non-vacuous checks from the five shared observations |
| S2: resolver | Renamed `name_unresolved`, and the claim is narrowed in §1. The EAI value is recorded as seen. Any resolution is a finding |
| S3: source and import location | A fresh root-owned `/opt/rh` (G1 fails if it exists); the file is root-owned, mode 644; both runs use `python3 -I` |
| S4: permissions and scratch | The denial predicate requires `EACCES`. Scratch is `mkdtemp(dir="/tmp")` and is checked as removed. Every check catches its errors, so the summary line is reached |
| N1: dependencies | §2 separates the Python dependencies, the guest commands and the writes, with no exhaustive write claim |
| N2: record | Full-value comparisons (§5), times, operator, T attempts, path and cleanup outcome are recorded (§7) |
