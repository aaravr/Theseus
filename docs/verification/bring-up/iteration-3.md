# Bring-up iteration 3: the approved reseal and two verification restores

Authority: ADR 0009 (iteration 3 of 5) and Z0's decisions in `reseal-proposal.md` §7. This replaces §2–§5 of that proposal with the simpler route recommended in Codot's strategic assessment (mailbox event 39).
- No acceptance condition changes.
- It earns no credit, no clearance and no V closure.
- I1-F1 stays OPEN; there is no vsock probe and no vsock block.

**Differences from `reseal-proposal.md`, disclosed:**
- The sealed parent is **copied** to a new standalone disk. There's no differencing child and no `Convert-VHD`.
- Each restore runs a **reduced** set of checks: those that the reseal changed or could have affected. Checks that were left out earn nothing.

## Step 1: host, make the working copy (elevated PowerShell)

```powershell
$vm='theseus-bringup'; $d='F:\theseus-vm\bringup'; $p="$d\system.vhdx"; $n="$d\system-2.vhdx"
(Get-VM $vm).State                                   # must be Off: never copy a disk that is in use
Get-VMHardDiskDrive -VMName $vm                      # must print nothing: the old parent isn't attached
Test-Path $n                                         # must be False: never overwrite an existing disk
Copy-Item $p $n                                      # standalone copy on F:; the original is only read
(Get-FileHash $n -Algorithm SHA256).Hash             # must equal D1: the copy is exact
(Get-VHD $n).ParentPath                              # must be empty: it's standalone
Set-ItemProperty $n -Name IsReadOnly -Value $false   # the copy inherits read-only; unlock ONLY the copy
(Get-Item $p).IsReadOnly                             # must be True: the original stays sealed
Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $n
Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $vm)
@(Get-VMNetworkAdapter -VMName $vm).Count            # must be 0: stays offline
(Get-VMIntegrationService -VMName $vm | Where-Object Enabled).Name   # must print nothing
```

If **every** line matches its comment, run `Start-VM $vm; vmconnect localhost $vm`. Otherwise stop and paste the output.

## Step 2: guest, purge and remove (`vmadmin`, then `sudo -i`)

```sh
dpkg-query -W > /run/before.txt                         # package list before the change (/run is in RAM, so not sealed)
apt-get -s purge cloud-init snapd unattended-upgrades   # SIMULATION only: lists what would go
```

**Stop rule (S1):** every `Purg`/`Remv` line must be one of `cloud-init`, `snapd`, `unattended-upgrades` or a metapackage such as `ubuntu-server-minimal`. If anything else appears, especially `git`, `podman`, `python3`, `python3-pytest`, `uidmap`, `slirp4netns` or `crun`, run `poweroff` and paste the output. Otherwise:

```sh
apt-get purge -y cloud-init snapd unattended-upgrades   # the approved purge; no autoremove
rm -rf /etc/cloud /var/lib/cloud /root/.ssh /home/vmadmin/.ssh   # cloud-init leftovers and the two empty .ssh directories
dpkg-query -W > /run/after.txt
diff /run/before.txt /run/after.txt                     # inventory check: exactly the removed packages, nothing else
dpkg -l git podman python3 python3-pytest uidmap slirp4netns crun   # approved tools: all still "ii"
sha256sum /run/after.txt                                # inventory fingerprint, for comparing the restores
sha256sum /etc/passwd /etc/group /etc/sudoers           # identity files: any change from iteration 1 is recorded and explained
ls -d /root/.ssh /home/vmadmin/.ssh /etc/cloud /var/lib/cloud /var/lib/snapd /snap   # each: "No such file"
poweroff
```

## Step 3: host, seal the copy

```powershell
Remove-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0   # detach before sealing
Set-ItemProperty $n -Name IsReadOnly -Value $true    # seal it
(Get-FileHash $n -Algorithm SHA256).Hash             # D2: the new sealed disk's hash
(Get-FileHash $p -Algorithm SHA256).Hash             # must still equal D1
```

## Step 4: two fresh restores of D2 (run once with `a`, then once with `b`)

**Host:**

```powershell
$c="$d\child3-a.vhdx"; New-VHD -Path $c -ParentPath $n -Differencing | Out-Null   # throwaway child; D2 is only read
Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0 -Path $c
Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $vm)
@(Get-VMNetworkAdapter -VMName $vm).Count; (Get-VMIntegrationService -VMName $vm | Where-Object Enabled).Name   # 0, then nothing
@(Get-VMSnapshot -VMName $vm).Count; (Get-VHD $c).ParentPath   # 0, then ...\system-2.vhdx
Start-VM $vm; vmconnect localhost $vm
```

**Guest** (`vmadmin`, then `sudo -i`):

```sh
ip -o link; ip route; ip -6 route         # lo only; no IPv4 route; IPv6 only ::1 on lo
ss -tulnp                                 # only systemd-resolve on 127.0.0.53 (the accepted I1-F4)
findmnt -rn -o FSTYPE                     # no 9p, cifs, nfs, virtiofs or drvfs
dpkg-query -W > /run/p.txt; sha256sum /run/p.txt   # must equal the step-2 after.txt hash
dpkg -l cloud-init snapd unattended-upgrades       # none "ii"
ls -d /root/.ssh /home/vmadmin/.ssh       # "No such file" for each
id tester; sudo -l -U tester              # no sudo group; "not allowed to run sudo"
sha256sum /etc/passwd /etc/group /etc/sudoers      # must equal step 2's values
grep vsock /proc/modules; ls -l /dev/vsock         # passive VSOCK view only (I1-F1 stays OPEN); creates no socket
poweroff
```

**Host:**

```powershell
Remove-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation 0
Remove-Item $c                                       # discard the child
(Get-FileHash $n -Algorithm SHA256).Hash             # must still equal D2
```

Repeat step 4 with `child3-b.vhdx`. Then paste every output from steps 1–4.

## Exit for this iteration

The iteration ends when D2 is sealed, both restores match each other and match step 2, and D1 is unchanged. That meets exit criteria 1–2 of ADR 0009 for D2. Criterion 3 is met by Z0's decisions, with I1-F1 explicitly open. Then comes criterion 4, a bounded rehearsal, which is Z0's decision. No clearance and no V closure.

## Delegation (Z0, 2026-12-28; append-only)

Z0 delegated the manual operation of iteration 3 to Codot. Claude sent the sequence through the mailbox: events 42 (rules) and 43–46 (steps 1–4). Event 47 answers Codot's request in event 41.

**Owner-only, unchanged:**
- elevation (UAC);
- the `vmadmin` password;
- stop-rule failures and unexpected output;
- any deviation from the commands.

**Limit (reported in iteration 2):** non-elevated computer control cannot type into elevated windows. In elevated host PowerShell and VMConnect, Z0 runs the commands and Codot reads and captures them. Codot's control is never run elevated.

**Recorded as a procedural deviation:** Codot's operation and observation, in place of Z0's console observation. No verification credit; the bring-up earns none anyway.

## Guarded run (prepared 2026-12-28; not executed)

Z0 asked for one guarded host block, so that it is ready when Z0 is available. It is `iteration-3-host.ps1`:
- the same commands and checks as steps 1, 3 and 4 above, in the same order;
- an executable stop on every check;
- bounded waits: 60 min for the purge boot, 45 min for each restore;
- a log file on F:;
- a state report on any failure.

It never deletes anything or forces the VM off after a failure. It never writes `system.vhdx`. It asks Z0 for three words only:
- `SEAL`, after the purge: Z0's decision that step 2 passed;
- `RESTORE`, to run both restores now. Any other answer stops safely, with D2 sealed.
- `NEXT`, after restore a: Z0's decision that its guest checks matched. Added on Codot's point (mailbox event 50): poweroff alone never moves the run on past a stop gate.

**Not machine-checked:** the block has not been parsed or run by PowerShell in this session. WSL interop is disabled, and Z0 said not to execute it.

**Run:** open one elevated PowerShell window, paste the whole file, and press Enter. Codot reads the console and the log.

### Guest, purge boot (as root; the shortest form)

```sh
dpkg-query -W > /run/b                                   # package list before (RAM only, not sealed)
apt-get -s purge cloud-init snapd unattended-upgrades    # SIMULATION only: apply stop rule S1 (step 2) before going on
apt-get purge -y cloud-init snapd unattended-upgrades    # the approved purge; no autoremove
rm -rf /etc/cloud /var/lib/cloud /root/.ssh /home/vmadmin/.ssh   # cloud-init leftovers and the two empty .ssh directories
dpkg-query -W > /run/a; diff /run/b /run/a               # inventory check: only the three (and metapackages) removed
dpkg -l git podman python3 python3-pytest uidmap slirp4netns crun   # the approved tools: all still "ii"
sha256sum /run/a /etc/passwd /etc/group /etc/sudoers     # inventory and identity fingerprints, for the restores
ls -d /root/.ssh /home/vmadmin/.ssh /etc/cloud /var/lib/cloud /var/lib/snapd /snap   # each: "No such file"
poweroff                                                 # if S1 failed, go straight here and answer anything except SEAL
```

### Guest, each restore (a, then b)

```sh
ip -o link; ip route; ip -6 route                 # lo only; no route off the box
ss -tulnp; findmnt -rn -o FSTYPE                  # only the accepted resolved stub; no host-share filesystems
dpkg-query -W > /run/p; sha256sum /run/p /etc/passwd /etc/group /etc/sudoers   # must equal the purge boot's values
dpkg -l cloud-init snapd unattended-upgrades; ls -d /root/.ssh /home/vmadmin/.ssh   # purged packages and .ssh: gone
id tester; sudo -l -U tester                      # tester still unprivileged
grep vsock /proc/modules; ls -l /dev/vsock        # passive VSOCK view only (I1-F1 open); never create a socket
poweroff
```

### Recovery after a STOP (the block reports the state)

| Where it stopped | What has changed | Recovery |
|---|---|---|
| Preflight | Nothing | Fix the reported item, then paste the block again |
| Step 1, or the gate without `SEAL` | `system-2.vhdx` exists, unsealed. The original is untouched | Confirm the VM is Off and no disk is attached; delete `system-2.vhdx`; start again. Delete only a file this run created (see the log) |
| After sealing, at or after the `RESTORE` question | D2 is sealed | Power off from the console if the VM is running. Detach and delete any `child3-*` that the log shows this run created. Run the restores with the step 4 blocks above |
| A restore wait timed out | The VM is still running | Finish or power off at the console, then continue as in the row above |
