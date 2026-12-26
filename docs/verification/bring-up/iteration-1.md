# VM bring-up, iteration 1: a minimal isolated Ubuntu VM and its clean baseline

Authority: ADR 0009. This is iteration 1 of at most 5, within at most 7 days from 2026-12-26.

**What it is:**
- uncredited: no 0A.R credit, and no V obligation closed;
- performed by Z0;
- observed at the console by Z0.

**What it excludes:**
- repository scripts in the VM or in WSL;
- `evidence.py` and `make_input.py`, which are not run;
- candidate code, runner code, hidden tests and credentials.

The blocked procedure (`docs/verification/vm-procedure.md`) stays unchanged as the record. This checklist borrows only its intent.

**The goal of this iteration** is to learn what a stock minimal Ubuntu 22.04 Hyper-V guest actually looks like once isolated. Then show that one fresh restore of the same sealed disk looks the same. Deviations from "expected" are findings to record, not failures to hide. The next iteration decides what to change.

## A. Installer (WSL, as your normal user)

```sh
mkdir -p ~/vm-iso && cd ~/vm-iso
# download ubuntu-22.04.N-live-server-amd64.iso, SHA256SUMS, SHA256SUMS.gpg from releases.ubuntu.com/22.04/
gpg --keyid-format long --verify SHA256SUMS.gpg SHA256SUMS      # import the key by the fingerprint shown on ubuntu.com's verification tutorial first
grep -c ' \*\?ubuntu-22.04.N-live-server-amd64.iso$' SHA256SUMS # 1
sha256sum -c --ignore-missing SHA256SUMS                         # ubuntu-22.04.N-live-server-amd64.iso: OK  (and nothing else)
cp ubuntu-22.04.N-live-server-amd64.iso /mnt/f/theseus-vm/bringup/
```

Record:
- **A1:** the ISO file name and its SHA-256;
- **A2:** the signing-key fingerprint, compared with the web page;
- **A3:** `OK`.

## B. Create (elevated PowerShell, network attached for installation only)

```powershell
$vm='theseus-bringup'; $d='F:\theseus-vm\bringup'
New-Item -ItemType Directory -Force $d | Out-Null
New-VM -Name $vm -Generation 2 -MemoryStartupBytes 4GB -Path $d -NewVHDPath "$d\system.vhdx" -NewVHDSizeBytes 40GB -SwitchName 'Default Switch'
Set-VM -Name $vm -ProcessorCount 2 -StaticMemory -AutomaticCheckpointsEnabled $false -CheckpointType Disabled
Set-VMFirmware -VMName $vm -SecureBootTemplate MicrosoftUEFICertificateAuthority
Add-VMDvdDrive -VMName $vm -ControllerNumber 0 -ControllerLocation 1 -Path "$d\ubuntu-22.04.N-live-server-amd64.iso"
Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMDvdDrive -VMName $vm)
Start-VM $vm; vmconnect localhost $vm
```

In VMConnect, choose a **basic session**: decline the enhanced-session prompt, or use View → uncheck Enhanced Session. Never use "Clipboard → Type clipboard text".

Install with these choices:
- **Ubuntu Server (minimized)**;
- **no OpenSSH server**;
- no snaps;
- user `vmadmin` with a fresh password kept only in your password manager.

Reboot when the installer asks. Record:
- **B1:** any step that did not go as written.

## C. Provision (VM console, network still attached)

```sh
sudo -i
apt-get update && apt-get install -y --no-install-recommends git podman python3 python3-pytest uidmap slirp4netns crun
useradd -m -s /bin/bash tester && passwd -l tester
dpkg -l | grep -cE '^ii +(openssh-server|cloud-init|snapd|unattended-upgrades|linux-cloud-tools)'   # record the count
poweroff
```

Record:
- **C1:** whether everything succeeded;
- **C2:** the count. A non-zero count is a finding for iteration 2; don't fix it now.

## D. Isolate, then seal the disk (elevated PowerShell)

```powershell
Get-VMNetworkAdapter -VMName $vm | Remove-VMNetworkAdapter
Get-VMIntegrationService -VMName $vm | Disable-VMIntegrationService
Set-VMDvdDrive -VMName $vm -Path $null
Get-VMHardDiskDrive -VMName $vm | Remove-VMHardDiskDrive
Set-ItemProperty "$d\system.vhdx" -Name IsReadOnly -Value $true
(Get-FileHash "$d\system.vhdx" -Algorithm SHA256).Hash          # D1: the sealed parent hash
```

## E. Boot a fresh child, then observe (do this twice: E-a and E-b)

**Host** (elevated PowerShell). Use `child-a` the first time and `child-b` the second:

```powershell
$c="$d\child-a.vhdx"; New-VHD -Path $c -ParentPath "$d\system.vhdx" -Differencing | Out-Null
Add-VMHardDiskDrive -VMName $vm -ControllerNumber 0 -ControllerLocation 0 -Path $c
Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMHardDiskDrive -VMName $vm)
@(Get-VMNetworkAdapter -VMName $vm).Count                                          # H1: 0
(Get-VMIntegrationService -VMName $vm | Where-Object Enabled).Name                 # H2: nothing printed
Get-VMIntegrationService -VMName $vm | ForEach-Object Name                         # H3: record the list
Get-VMHardDiskDrive -VMName $vm | Format-Table ControllerNumber,ControllerLocation,Path   # H4: only the child, at 0:0
Get-VMDvdDrive -VMName $vm | Format-Table ControllerNumber,ControllerLocation,Path        # H5: one drive at 0:1, no path
@(Get-VMSnapshot -VMName $vm).Count; (Get-VM $vm).CheckpointType                   # H6: 0  Disabled
(Get-VHD $c).ParentPath                                                            # H7: ...\system.vhdx
(Get-FileHash "$d\system.vhdx" -Algorithm SHA256).Hash                             # H8: equals D1
Start-VM $vm; vmconnect localhost $vm
```

**Console**, basic session. Log in as `vmadmin`, run `sudo -i`, then type each command and record its output.

| # | Command | Expected | What it shows |
|---|---|---|---|
| G1 | `systemctl is-system-running --wait` | `running` | the boot has settled |
| G2 | `ls /sys/class/net` | `lo` | no network interface |
| G3 | `ip route; ip -6 route \| grep -v '^::1 dev lo\|^fe80\|^ff00\|^local' ; echo end` | `end` only | no routes off the box |
| G4 | `for t in tcp tcp6 udp udp6 raw raw6; do printf '%s %s\n' $t $(($(wc -l < /proc/net/$t)-1)); done` | all `0`; record any non-zero | no inet sockets |
| G5 | `ss -Hltnu` | ideally empty; record each line | which local listeners exist (for example a DNS stub) |
| G6 | `python3 -c 'import socket;socket.socket(socket.AF_VSOCK,socket.SOCK_STREAM)'; echo $?` | an `OSError` with errno 97, then `1` | no Hyper-V sockets |
| G7 | `lsmod \| grep -E '^(hv_sock\|hv_utils\|hv_balloon\|vsock\|9p\|virtiofs)' ; echo end` | record what is listed | which host-channel drivers load in the stock image |
| G8 | `ls /dev/vsock /dev/vmbus 2>&1 \| head -5` | record | host-channel devices |
| G9 | `findmnt -rn -o FSTYPE \| sort -u \| tr '\n' ' '` | record; no `9p`, `cifs`, `nfs*`, `virtiofs`, `drvfs` | no host share |
| G10 | `getent hosts example.com; echo $?` | `2` | no name resolution |
| G11 | `ls -d /root/.ssh /home/*/.ssh 2>&1 \| head` | "No such file" for each | no keys |
| G12 | `id tester; sudo -l -U tester \| tail -1` | no `sudo` group; "not allowed to run sudo" | tester unprivileged |
| G13 | `dpkg -l \| grep -c '^ii'; uname -r` | record both | package count and kernel, for comparing E-a with E-b |
| G14 | `sha256sum /etc/passwd /etc/group /etc/sudoers \| cut -c1-16` | record | identity files, for comparing E-a with E-b |

Then `poweroff`, and on the host:

```powershell
Remove-VMHardDiskDrive -VMName $vm -ControllerNumber 0 -ControllerLocation 0
Remove-Item $c                                   # discard the child
(Get-FileHash "$d\system.vhdx" -Algorithm SHA256).Hash   # H9: still equals D1
```

Repeat E with `child-b`.

## F. What to send back

Paste or type the results of A1–A3, B1, C1–C2, D1, and H1–H9 and G1–G14 for both E-a and E-b. Host output can be copied. Console output is typed or summarised by you, since a basic session has no clipboard.

Claude records them verbatim, append-only, in `iteration-1-observations.md` with your name as observer, then compares E-a with E-b. Any difference, or any unexpected value (G4, G5 and G7 are the likely ones), is a finding. Iteration 2 decides on each finding: masking a service, banning a module, or accepting it with a reason.

## Exit criteria for the whole bring-up (ADR 0009)

1. An isolated minimal VM whose sealed parent hash is unchanged across restores.
2. Two fresh restores giving the same observations.
3. Every unexpected value either resolved or explicitly accepted by Z0.
4. Then, and only then, a bounded rehearsal with a reviewed probe, and the automation, kept as small as possible.
5. Finally, independent approval of the empirically demonstrated procedure before any credited run.
