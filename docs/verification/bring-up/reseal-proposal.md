# Proposal: one reseal (bring-up iteration 3)

Status: **proposed, for Z0's approval.** Nothing in it has been executed.
- Authority: ADR 0009. This is iteration 3 of at most 5, within 7 days from 2026-12-26 (until 2027-01-02).
- It earns no credit, no containment clearance and no V closure.
- Its basis is `iteration-2-observations.md` §5.

## 1. What it changes, and why (only what §5 found necessary)

| # | Change | Finding | Why it's needed |
|---|---|---|---|
| 1 | Purge `cloud-init`, `snapd`, `unattended-upgrades` | I1-F2 | Enabled and active root services, outside the approved package list. Cloud-init reads boot-time data sources (I) |
| 2 | Remove `/root/.ssh` and `/home/vmadmin/.ssh` | I1-F3 | §4 says "no `~/.ssh`". Both are empty of key material (`authorized_keys` size 0) |
| 3 | None (accepted as it is) | I1-F4 | Every acceptance condition was met (iteration-2-observations §5) |
| 4 | **Optional, only if Z0 elects it:** block on-demand loading of the vsock modules | I1-F1 (stays OPEN) | Not established as a violation. Offered only so that, if Z0 wants it later, it doesn't cost a second reseal |

**Not changed:**
- the sealed parent `system.vhdx`: it stays read-only, with hash D1, as the record;
- users, sudoers, the approved packages, the kernel and the VM settings;
- nothing is added to the VM.

## 2. Host: make the working child (elevated PowerShell)

The same as `iteration-1.md` §E's host block, with `$c="$d\child-r.vhdx"`. Record P1–P3 and H1–H8, as in iteration 2. No network adapter is added: purging and removing need no network.

## 3. Guest (console, `vmadmin`, then `sudo -i`)

| # | Command | Record, and the stop rule |
|---|---|---|
| S1 | `apt-get -s purge cloud-init snapd unattended-upgrades` | A simulation only. Record the `Purg`/`Remv` lines. **Stop** if any approved package (`git`, `podman`, `python3`, `python3-pytest`, `uidmap`, `slirp4netns`, `crun`) or anything other than these three and metapackages (for example `ubuntu-server-minimal`) would be removed |
| S2 | `apt-get purge -y cloud-init snapd unattended-upgrades` | Only after S1 passes. Record the last lines. Don't use `autoremove` |
| S3 | `rm -rf /etc/cloud /var/lib/cloud` | Leftover cloud-init state (I: purge can leave `/var/lib/cloud` behind) |
| S4 | `rm -r /root/.ssh /home/vmadmin/.ssh` | — |
| S5 | **Only if Z0 elects item 4:** `nano /etc/modprobe.d/theseus-no-vsock.conf` with the five lines `install vsock /bin/false`, `install hv_sock /bin/false`, `install vmw_vsock_vmci_transport /bin/false`, `install vmw_vsock_virtio_transport_common /bin/false`, `install vsock_loopback /bin/false` | Then `cat` the file and record it |
| S6 | `dpkg -l cloud-init snapd unattended-upgrades` then `ls -d /root/.ssh /home/vmadmin/.ssh /var/lib/snapd /snap /etc/cloud /var/lib/cloud` | The packages are not `ii`, and each path gives "No such file" |
| S7 | `poweroff` | — |

## 4. Host: make the new sealed parent

```powershell
Remove-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0
Test-Path "$d\system-2.vhdx"                                            # N0: False
Convert-VHD -Path $c -DestinationPath "$d\system-2.vhdx" -VHDType Dynamic   # writes a new, merged disk; the old parent is only read
(Get-VHD "$d\system-2.vhdx") | Format-List VhdType,ParentPath           # N1: Dynamic, no parent
Remove-Item $c
Set-ItemProperty "$d\system-2.vhdx" -Name IsReadOnly -Value $true
(Get-FileHash "$d\system-2.vhdx" -Algorithm SHA256).Hash                 # D2: the new sealed parent's hash
(Get-FileHash "$d\system.vhdx" -Algorithm SHA256).Hash                   # H9: still equals D1
```

- **I:** `Convert-VHD` on a differencing disk writes a standalone copy of the merged chain, and leaves the old parent unchanged. N1 and H9 check this.
- From here on, children are made from `system-2.vhdx`.

## 5. Verify the new seal (the same session, or later)

Run `iteration-1.md` §E **twice** (`child-a`, `child-b`), with `ParentPath` set to `system-2.vhdx` and D2 used in place of D1, and record G1–G14. Also record J1–J3 and J9 from `iteration-2.md` §F. **Expected:**
- G11: "No such file" for each;
- J1: none of the three packages;
- G13: a lower package count;
- G14: the same as before;
- G6: still succeeds, unless item 4 was elected, in which case `OSError` errno 97.

Two matching restores and an unchanged D2 meet exit criteria 1–2 for the new seal (ADR 0009). I1-F1 stays open unless Z0 decides otherwise.

## 6. Z0's decisions (one reply is enough)

1. Accept I1-F4 with the stated reason. **Recommended: yes.**
2. Purge the three packages (item 1). **Recommended: yes.**
3. Remove the two `.ssh` directories (item 2). **Recommended: yes.**
4. Add the optional vsock load block (item 4). **Default: no.** Your call, because no violation is established.
5. Approve executing §2–§5.

## 7. Z0's decisions (2026-12-28, append-only)

1. I1-F4: **accepted**, within the agreed acceptance conditions.
2. Purge `cloud-init`, `snapd`, `unattended-upgrades`: **approved**.
3. Remove both `.ssh` directories: **approved**.
4. Optional vsock load block: **not added**. I1-F1 stays explicitly OPEN.
5. The consolidated reseal and two independent verification restores: **approved**.
6. Push `7a0bb06`: **authorised**; no merge.

Conditions:
- the original sealed parent `system.vhdx` (D1) is preserved;
- all VM storage stays on F:;
- the S1 simulated-purge stop conditions are kept;
- the final package inventory is checked against the approved baseline;
- Codot's strategic assessment is obtained **before** the reseal starts;
- no additional formal review cycle;
- no containment clearance, no V closure and no change of scope.
