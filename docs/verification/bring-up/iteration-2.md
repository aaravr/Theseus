# Bring-up iteration 2: one disposable child, observation only

Authority: ADR 0009. This is iteration 2 of at most 5, within 7 days from 2026-12-26. It earns no credit. It follows from the findings in `iteration-1-observations.md` §5.

**Scope.** One fresh child of the **same sealed parent** (D1 `7C1B17D8…70B39083`). The parent is not changed, unsealed or replaced. Nothing is removed, purged or banned in this iteration. Its only purpose is to establish whether findings I1-F1 to I1-F4 are actual violations of the approved isolation properties (`008-decomposition.md` §4).

**Not in it:**
- no `AF_VSOCK` connection attempt: that needs the separately approved probe in `vsock-verification-proposal.md`;
- no reading of file contents under any `.ssh` directory;
- no repository scripts, candidate code, runner code, hidden tests or credentials;
- no host change other than attaching and discarding the child.

**Time:** one session, about 20 minutes. Console commands are typed in a basic session. Assistance with typing is allowed as in iteration 1, if disclosed.

## A. Host, before boot (elevated PowerShell)

Exactly as in `iteration-1.md` §E, with `$c="$d\child-2.vhdx"`. Record H1–H8. Then also record:

```powershell
(Get-VM $vm).Id                                                                     # K1: the VM ID
Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Virtualization\GuestCommunicationServices' |
  ForEach-Object { '{0} {1}' -f $_.PSChildName, $_.GetValue('ElementName') }        # K2: registered Hyper-V socket services (read-only)
```

K2 only reads the registry. It lists which Hyper-V socket service IDs the host has registered. It feeds the VSOCK proposal, and changes nothing.

## B. Guest (console, `vmadmin`, then `sudo -i`)

| # | Command | Establishes |
|---|---|---|
| J1 | `dpkg -l \| grep -E '^ii +(openssh-server\|cloud-init\|snapd\|unattended-upgrades\|linux-cloud-tools)' \| awk '{print $2, $3}'` | Which 3 packages C2 counted (I1-F2) |
| J2 | `for u in ssh.service ssh.socket cloud-init.service snapd.service snapd.socket unattended-upgrades.service systemd-resolved.service; do echo "$u $(systemctl is-enabled $u 2>&1) $(systemctl is-active $u)"; done` | Whether any of them is enabled or running (I1-F2, I1-F4) |
| J3 | `find /root/.ssh /home/*/.ssh -maxdepth 1 -printf '%p %u %m %s %y\n' 2>&1` | Names, owners, modes and sizes inside each `.ssh` directory. **Metadata only: never `cat` a file** (I1-F3) |
| J4 | `ss -Htlnup` | Which process owns each listener (I1-F4: expected `systemd-resolve` on `127.0.0.53:53` only) |
| J5 | `readlink -f /etc/resolv.conf; resolvectl dns; echo end` | Where name resolution points, and whether any upstream DNS server is configured (I1-F4) |
| J6 | `ip -o link; ip route; ip -6 route; echo end` | Only `lo`, and no route off the box (I1-F4; repeats G2/G3) |
| J7 | `python3 -c 'import socket as s;c=s.socket();c.settimeout(3);print(c.connect_ex(("1.1.1.1",53)))'` | An outbound attempt fails at once: expected `101` (network unreachable) (I1-F4) |
| J8 | `getent hosts example.com; echo $?` | Name resolution fails: expected `2` (I1-F4; repeats G10) |
| J9 | `lsmod \| grep -E 'vsock\|hv_'; grep -E 'vsock\|hv_' /lib/modules/$(uname -r)/modules.builtin; echo end` | Which host-channel drivers are loaded, and whether any is built in, which would decide whether a ban is even possible (I1-F1) |
| J10 | `ls /sys/bus/vmbus/devices \| wc -l; cat /sys/bus/vmbus/devices/*/class_id \| sort \| uniq -c` | Which VMBus channels the host actually offers. A passive view; no connection (I1-F1) |
| J11 | `ls -l /dev/vsock` | Device node owner and mode: who could open it (I1-F1) |
| J12 | `dpkg -l \| grep -c '^ii'; uname -r; sha256sum /etc/passwd /etc/group /etc/sudoers \| cut -c1-16` | Same values as G13/G14 in iteration 1, which confirms the same baseline |

Then `poweroff`.

## C. Host, after (elevated PowerShell)

```powershell
Remove-VMHardDiskDrive -VMName $vm -ControllerNumber 0 -ControllerLocation 0
Remove-Item $c
(Get-FileHash "$d\system.vhdx" -Algorithm SHA256).Hash   # H9: still equals D1
```

## D. What to send back

K1, K2, H1–H9 and J1–J12, as text, unedited. Claude records them verbatim in `iteration-2-observations.md`.

## E. How each finding will be decided, agreed in advance

Recommendations for Z0; Z0 decides. Nothing is removed automatically.

| Finding | Accept, with the evidence as the reason, if… | Otherwise |
|---|---|---|
| I1-F4 DNS stub | J4 shows only `systemd-resolve` on `127.0.0.53:53` and `127.0.0.54:53` if present; J5 has no upstream server; J6 shows only `lo` and no route; J7 is `101`; J8 is `2` | Treat it as a violation; mask `systemd-resolved` at the next reseal |
| I1-F2 packages | J2 shows every unit from those packages disabled and inactive, and J4 shows no listener from them | A violation; purge at the next reseal |
| I1-F3 `.ssh` | Never accepted while the directory exists, because §4 forbids it. If J3 shows it **empty**, it holds no credential material: record that, and remove the directory at the next reseal | Any file there (for example `authorized_keys`) is a credential violation. Remove it at the next reseal, and record which installer step created it |
| I1-F1 VSOCK | Not decidable from passive observation. Decided by the reviewed probe (`vsock-verification-proposal.md`, separately approved), or by Z0 choosing the ban instead | — |

If any of F1–F3 needs removal, iteration 3 makes all those removals in **one** reseal (a new D1), and then runs two fresh restores. That keeps the number of reseals to one.

## F. Keyboard-friendly equivalents (appended 2026-12-27)

Iteration 1 found that pipes, quotes and some punctuation were hard to type (iteration-1 §4a, Deviations). Any J command may be replaced by its equivalent below. Record which form was used; that is not a deviation from this plan. Metadata-only rules still apply: never display a file under `.ssh`.

| # | Equivalent without pipes |
|---|---|
| J1 | `dpkg -l openssh-server cloud-init snapd unattended-upgrades linux-cloud-tools-common` (record the `ii` lines; "no packages found" is also a result) |
| J2 | `systemctl is-enabled ssh.service ssh.socket cloud-init.service snapd.service snapd.socket unattended-upgrades.service systemd-resolved.service` then the same with `is-active`. The answers appear in the order of the arguments |
| J3 | `ls -la /root/.ssh /home/vmadmin/.ssh` |
| J4 | `ss -tlnup` then `ss -ulnup` |
| J5 | `readlink -f /etc/resolv.conf` then `resolvectl dns` |
| J6 | `ip -o link` then `ip route` then `ip -6 route` |
| J7 | `ping -c 1 -W 1 1.1.1.1` (expected: `connect: Network is unreachable`) |
| J8 | `getent hosts example.com` then `echo $?` |
| J9 | `grep hv_ /proc/modules` then `grep vsock /proc/modules` then `grep -c vsock /lib/modules/5.15.0-217-generic/modules.builtin` then `grep -c hv_ /lib/modules/5.15.0-217-generic/modules.builtin` |
| J10 | `ls /sys/bus/vmbus/devices` then `cat /sys/bus/vmbus/devices/*/class_id` |
| J11 | `ls -l /dev/vsock` |
| J12 | The same methods as G13/G14 in iteration 1 |
