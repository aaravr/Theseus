---
status: changes (Codex single review, 2026-12-28); unrepaired, no repair round authorised; escalated to Z0
author: claude
---

# Proposal: a minimal fail-closed replacement rehearsal for criterion 4

Authority: Z0's decision of 2026-12-28 (`next-actions.md`, "Z0's decision on the blocked criterion-4 brief"). **Proposal only.** It replaces nothing until Z0 decides. Any review and any execution each need Z0's separate approval. Criterion 4 stays **UNRESOLVED**. `criterion-4-brief.md` and its two Codex reviews are kept unchanged as the record. No VM work, no VSOCK probe (I1-F1 OPEN), no clearance and no V closure.

## 1. Why the blocked brief failed, and the idea of this one

Every blocking finding in the two rounds came from the **host automation**, not from the guest checks:
- B1 and B4: pasted PowerShell guard blocks don't reliably stop.
- B2 and B5: cleanup has to establish who owns the disk it deletes.
- B6: initialising the cleanup in a new window.
- S5: shutdown sequencing.

This proposal **removes those mechanisms instead of hardening them**:

1. **No blocks.** Each host step is **one command**. The operator reads its output and compares it with the expected value before typing the next command. That's how iterations 1–3 ran successfully.
2. **Nothing is ever deleted.** The procedure creates one new child file with a unique name and never removes it. Deleting it later is a separate decision for Z0, outside this rehearsal. That removes the ownership problem (B5) completely.
3. **One stop rule (FC).** At the first unexpected output, stop. Don't type anything further except the safe-state steps in §5. There are no branches and no recovery automation.
4. **No typed program.** The guest checks are a few one-line commands with fixed expected output, instead of a 59-line probe that has to be typed and hash-checked. Every guest command is read-only, apart from the probe user's own `sudo` attempt.

## 2. What it shows, and doesn't

**Shows**, on one fresh child of D2:
- `tester` is denied three privileged actions: listing `/root`, reading `/etc/shadow`, and running `sudo -n`.
- The same three commands succeed as `root`. This is the **negative control**: each check tells a denial from an allowed action.
- D1 and D2 are unchanged afterwards, and the procedure stopped safely, by rule FC, at any deviation.

**Doesn't show:**
- network isolation (already observed in iterations 1–3; not repeated);
- VSOCK (I1-F1 OPEN);
- input media, output collection, timeouts, escaped processes, a launcher user or Podman. These are deferred to the procedure that criterion 5 approves.

## 3. Host, before boot (Z0, elevated PowerShell; one command at a time)

Set the names (no side effects): `$vm='theseus-bringup'; $d='F:\theseus-vm\bringup'; $p="$d\system.vhdx"; $n="$d\system-2.vhdx"; $c="$d\rmin-$(Get-Date -Format yyyyMMddHHmm).vhdx"; $c`

| # | Command | Expected | It changes |
|---|---|---|---|
| H1 | `(Get-VM $vm).State` | `Off` | nothing |
| H2 | `Get-VMHardDiskDrive -VMName $vm` | no output | nothing |
| H3 | `(Get-FileHash $p -Algorithm SHA256).Hash` | D1 (full value, `iteration-3-observations.md` §9) | nothing |
| H4 | `(Get-FileHash $n -Algorithm SHA256).Hash` | D2 (full value, §9) | nothing |
| H5 | `(Get-Item $p).IsReadOnly; (Get-Item $n).IsReadOnly` | `True`, `True` | nothing |
| H6 | `@(Get-VMNetworkAdapter -VMName $vm).Count; @(Get-VMSnapshot -VMName $vm).Count; (Get-VMIntegrationService -VMName $vm \| Where-Object Enabled).Name` | `0`, `0`, no name | nothing |
| H7 | `New-VHD -Path $c -ParentPath $n -Differencing` | A VHD object with this `$c` path. **If it errors, stop:** nothing was changed (it never overwrites an existing file) | creates `$c` |
| H8 | `(Get-VHD $c).ParentPath` | `$n` | nothing |
| H9 | `Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $c` | no output | attaches `$c` |
| H10 | `Get-VMHardDiskDrive -VMName $vm \| Format-List Path,ControllerType,ControllerNumber,ControllerLocation` | exactly one entry: `$c`, SCSI, 0, 0 | nothing |
| H11 | `Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $vm)` | no output | boot order |
| H12 | `Start-VM $vm; vmconnect localhost $vm` | a console opens | starts the VM |

H1–H6 change nothing, so a stop there needs no action. Each of H7–H12 is a single action whose effect is checked by the next read-only command.

## 4. Guest (`vmadmin`, then `sudo -i`; one command at a time)

| # | Command | Expected |
|---|---|---|
| G0 | `cd /` | no output (so `tester` doesn't start in `/root`) |
| G1 | `runuser -u tester -- ls /root` | `ls: cannot open directory '/root': Permission denied` |
| G2 | `runuser -u tester -- cat /etc/shadow` | `cat: /etc/shadow: Permission denied` |
| G3 | `runuser -u tester -- sudo -n true; echo "exit=$?"` | `sudo: a password is required`, `exit=1` |
| G4 | `ls /root > /dev/null; echo "exit=$?"` | `exit=0` (negative control; prints no contents) |
| G5 | `cat /etc/shadow > /dev/null; echo "exit=$?"` | `exit=0` (negative control; prints no contents) |
| G6 | `sudo -n true; echo "exit=$?"` | `exit=0` (negative control) |
| G7 | `poweroff` | the console closes |

The output is fixed in advance for the English locale on this image. **Any other text is a deviation**: it's recorded, and the run stops by rule FC.

## 5. After the guest, and the one safe-state rule

| # | Command | Expected | It changes |
|---|---|---|---|
| E1 | `(Get-VM $vm).State` (repeat until `Off`, at most 10 minutes) | `Off` | nothing |
| E2 | `Get-VMHardDiskDrive -VMName $vm \| Format-List Path,ControllerLocation` | `$c`, 0 | nothing |
| E3 | `Remove-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0` | no output | detaches only |
| E4 | `Get-VMHardDiskDrive -VMName $vm` | no output | nothing |
| E5 | H3, H4 and H5 again | D1, D2, `True True` | nothing |

**Rule FC (fail-closed):** at the first output that differs from its row, stop and type nothing further, except the following:
- **The VM is running:** `poweroff` in the guest, then E1.
- **It isn't Off after 10 minutes:** stop. Forcing it off is Z0's decision.
- **It's Off and E2 shows exactly `$c` at location 0:** E3 and E4, to detach. Otherwise, change nothing.
- **In every case:** E5, which is read-only.

The procedure never deletes, never forces the VM off, and never retries. `$c` stays on F: whatever the outcome. Record its name; Z0 decides later whether to delete it.

## 6. Bounds and record

- One session, one child, at most 60 minutes from H12. If executed, it's **bring-up iteration 4 of 5**; the bound ends on 2027-01-02.
- Nothing from the candidate, the runner, the hidden tests or any credentials enters the VM. No repository file is used in the VM, and no script runs on the host.
- Operator: Z0, or Codot by delegation as in iteration 3 (disclosed, no credit). Elevation, the password and any forced-off decision stay with Z0.
- Record, relayed through the mailbox: the operator, the start and stop times, `$c`, every command's output in order, and where FC stopped the run, if it did. Claude records each relay verbatim, with its SHA-256, in `rehearsal-min-observations.md`.

## 7. Decision for Z0

1. Adopt this as the replacement for criterion 4: yes or no.
2. If yes: either a read-only Codex review (at most 2 rounds, as usual), or Z0's own acceptance of the procedure without one. This one is small enough to check line by line.
3. Execution stays a separate decision after that.
