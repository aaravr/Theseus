# Disposable Hyper-V verification VM: provisioning and run procedure

Status: **draft, not in force.** Review round 1: CHANGES (`docs/reviews/vm-procedure-round1-codex.md`).
- It waits for Z0 to confirm that Hyper-V is operational after the restart. Nothing here assumes it is.
- Coder: claude. Reviewer: codex (ADR 0002 and 0007).
- It implements ADR 0007 §2–3 for the security-sensitive work in 008a–c. It answers decomposition R2 findings 1 and 2 and the protected-capture part of finding 4.
- It gives no execution credit by itself.

Scope:
- This covers Hyper-V only. Any other hypervisor needs an equivalent, separately reviewed checklist before use.
- The WSL2 scratch path for ordinary unit tests stays as in `docs/increments/008-decomposition.md` §4, with its residual shared-kernel risk (ADR 0007 §2).

Every step here is performed by Z0, using Windows, the VM console and WSL as root. The runner and the code under test never attest a seal condition (ADR 0006, ADR 0007).

## 0. Confirmation, before anything else

In an elevated PowerShell:

```powershell
Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All | Select-Object FeatureName, State   # State : Enabled
Get-Service vmms | Select-Object Status                                                                   # Running
Get-VMHost | Select-Object Name, EnableEnhancedSessionMode
wsl --status                                                                                               # WSL still healthy
```

Record the output in the evidence log (§6). If any value differs, stop.

## 1. Inputs, verified before use

- **Ubuntu 22.04.x live-server amd64 ISO** (latest point release; record the exact file name).
  - Fetch `SHA256SUMS` and `SHA256SUMS.gpg` from `releases.ubuntu.com/22.04/`.
  - Verify with `gpg --verify SHA256SUMS.gpg SHA256SUMS`. Compare the signing-key fingerprint against Ubuntu's published fingerprint page; do not rely on any copy in this repository.
  - Then run `sha256sum -c --ignore-missing SHA256SUMS`.
- **Location:** everything lives under `F:\theseus-vm\`, in the folders `iso\`, `disks\`, `in\` and `out\`.
- **Evidence:** this folder holds no evidence. Evidence goes only to the protected store (§6).

## 2. Create the VM (network attached, for provisioning only)

```powershell
$vm = 'theseus-verify'
New-VM -Name $vm -Generation 2 -MemoryStartupBytes 4GB -Path F:\theseus-vm `
       -NewVHDPath F:\theseus-vm\disks\system.vhdx -NewVHDSizeBytes 40GB -SwitchName 'Default Switch'
Set-VM -Name $vm -ProcessorCount 2 -StaticMemory -AutomaticCheckpointsEnabled $false `
       -CheckpointType Standard -AutomaticStartAction Nothing -AutomaticStopAction ShutDown
Set-VMFirmware -VMName $vm -EnableSecureBoot On -SecureBootTemplate MicrosoftUEFICertificateAuthority
Disable-VMIntegrationService -VMName $vm -Name 'Guest Service Interface','Key-Value Pair Exchange','VSS'
Set-VMHost -EnableEnhancedSessionMode $false        # host-wide; console uses basic session only
Add-VMDvdDrive -VMName $vm -Path F:\theseus-vm\iso\<ubuntu-iso>
Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMDvdDrive -VMName $vm)
```

`Set-VMHost -EnableEnhancedSessionMode $false` is host-wide. Z0 decides whether that is acceptable.

The basic console has no clipboard, drive or USB redirection, and Hyper-V has no shared folders without the Guest Service Interface or an enhanced session.

## 3. Provision (network attached)

**Installer:**
- Minimal server.
- **No OpenSSH server**, no snaps and no extra roles.
- Hostname `theseus-verify`.
- Admin account `vmadmin`. Its password is generated fresh on Windows and held only in Z0's password manager. It is never used anywhere else and never written to a file or commit (§5).

**After first boot,** as root on the console:

```sh
apt-get update
apt-get install -y git podman python3 python3-pytest uidmap slirp4netns crun
apt-get purge -y unattended-upgrades snapd
touch /etc/cloud/cloud-init.disabled
apt-mark hold git podman python3 python3-pytest uidmap slirp4netns crun
useradd -m -s /bin/bash tester           && passwd -l tester
useradd -r -m -s /usr/sbin/nologin theseus-launcher && passwd -l theseus-launcher
loginctl enable-linger tester            # stable /run/user/<uid> for rootless Podman
grep -q '^tester:' /etc/subuid || usermod --add-subuids 200000-265535 --add-subgids 200000-265535 tester
cat > /etc/modprobe.d/theseus-seal.conf <<'EOF'
install hv_sock /bin/false
install vsock /bin/false
install 9p /bin/false
install 9pnet /bin/false
install virtiofs /bin/false
install cifs /bin/false
install nfs /bin/false
install fuse /bin/false
EOF
update-initramfs -u
```

The `tester` account has no sudo rights.

Copy the seal-check script from §4.3 to `/root/seal-check.sh`, with mode 0500. Its text is the reviewed text in this file.

### 3.1 Images: a separate, authorised step

The images are:
- the gate image, built from the reviewed lock and the verified wheelhouse (ADR 0004);
- the pinned Python base image, pulled by digest;
- the replica base and replica images (ADR 0003).

Building them runs `Containerfile` steps. **This waits for review of 008a's image inputs and for Z0's explicit authorisation.**

There are two checkpoints:
- **`base`** has no images. It is sealed now (§4) and used only for the rehearsal (§7).
- **`golden`** is `base` plus the images.

To make `golden`:
1. Reconnect the adapter (`Connect-VMNetworkAdapter` after `Add-VMNetworkAdapter`).
2. Build with the commands from the reviewed brief, not with an unreviewed script.
3. Seal again with exactly the order in §4.

The wheelhouse arrives on a provisioning ISO. Its hashes are checked before use.

## 4. Seal: isolation first, then record, then checkpoint

These steps follow decomposition R2 finding 1: isolate first, record afterwards.

1. Shut the VM down. Remove every network adapter, then the installer DVD:
   ```powershell
   Get-VMNetworkAdapter -VMName $vm | Remove-VMNetworkAdapter
   Get-VMDvdDrive -VMName $vm | Set-VMDvdDrive -Path $null      # keep the empty drive: same hardware every run
   ```
2. Boot, log in on the console, become root, then:
   - check that `/proc/modules` does not list the modules blocked in §3;
   - run `/root/seal-check.sh baseline > /root/baseline.txt`, then `chmod 0400 /root/baseline.txt`;
   - run `sha256sum /root/baseline.txt` and copy the hash by hand into the evidence log (§6).

   The manifest is recorded **after** isolation, so the sealed state is what it describes.
3. Export a copy of the manifest:
   1. Attach a fresh output disk (§4.1).
   2. Copy `baseline.txt` onto it.
   3. Detach the disk and collect it as in §6.
   4. Compare the two hashes.
4. Run `poweroff`. Take the checkpoint with the VM off, so no memory state is captured:
   ```powershell
   Checkpoint-VM -Name $vm -SnapshotName base          # later: golden
   Get-VMSnapshot -VMName $vm -Name base | Select-Object Id, CreationTime
   Get-FileHash F:\theseus-vm\disks\system.vhdx -Algorithm SHA256   # parent disk is now frozen
   ```
   Record in the evidence log:
   - the VM ID (`(Get-VM $vm).Id`);
   - the checkpoint ID;
   - the parent VHDX hash.

   These three values are the sealed identity. If the VM is ever moved or re-imported, the parent hash and the IDs must match again before use.

### 4.1 Fresh transfer media: attached once, before any check

- **Input** is an ISO (inherently read-only). It is built in WSL by Z0 from the reviewed commit `$SHA`:
  ```sh
  git -C <worktree> branch theseus-run "$SHA" && git -C <worktree> bundle create in/in.bundle theseus-run && git -C <worktree> branch -D theseus-run
  git -C <worktree> ls-tree -r --full-tree "$SHA" > in/expected-tree.txt
  git -C <worktree> rev-parse "$SHA^{tree}"        > in/expected-tree-id.txt
  printf '%s\n' "$SHA"                             > in/commit.txt
  cp <frozen invocation text from the reviewed brief> in/invocation.txt
  (cd in && sha256sum in.bundle expected-tree.txt expected-tree-id.txt commit.txt invocation.txt > SHA256SUMS)
  xorriso -as mkisofs -V THESEUS_IN -J -R -o in-<run>.iso in/
  sha256sum in-<run>.iso                           # into the evidence log now
  ```
  If any path in `expected-tree.txt` is quoted, or any mode is 120000 or 160000 (a symlink or submodule), stop. Z0 decides.
- **Output** is a fresh VHDX, formatted exFAT on Windows. exFAT carries no Unix modes, owners, symlinks or device files back to the host:
  ```powershell
  $out = "F:\theseus-vm\out\<run>.vhdx"
  New-VHD -Path $out -SizeBytes 2GB -Dynamic | Out-Null
  $d = Mount-VHD -Path $out -Passthru | Get-Disk
  Initialize-Disk -Number $d.Number -PartitionStyle GPT
  New-Partition -DiskNumber $d.Number -UseMaximumSize | Format-Volume -FileSystem exFAT -NewFileSystemLabel THESEUSOUT -Confirm:$false
  Dismount-VHD -Path $out
  ```

### 4.2 Windows-side seal checks (VM off, media attached)

```powershell
Restore-VMSnapshot -VMName $vm -Name golden -Confirm:$false      # base, for the rehearsal
Set-VMDvdDrive -VMName $vm -Path F:\theseus-vm\in\in-<run>.iso
Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -Path $out

(Get-VM $vm).ParentSnapshotId                         # equals the recorded checkpoint ID
@(Get-VMNetworkAdapter -VMName $vm).Count             # 0
@(Get-VMHardDiskDrive -VMName $vm).Count              # 2: system (.avhdx) and $out
(Get-VMDvdDrive -VMName $vm).Path                     # exactly the input ISO
Get-VMIntegrationService -VMName $vm | Where-Object Name -in 'Guest Service Interface','Key-Value Pair Exchange','VSS' | Select-Object Name, Enabled   # all False
(Get-VMHost).EnableEnhancedSessionMode                # False
Get-VMComPort -VMName $vm | Select-Object Path        # empty paths
@(Get-VMAssignableDevice -VMName $vm).Count           # 0
```

All the output goes into the evidence log. Any mismatch means stop: restore again, and rebuild from §2 if it repeats.

### 4.3 Inside seal checks (root on the console, before mounting anything)

`/root/seal-check.sh` has two modes:
- `baseline` prints the stable manifest.
- `check` prints the manifest's hash and then fails closed on any explicit exclusion.

The manifest hash is compared **by Z0, against the value recorded outside the VM**, never against a value the VM itself holds.

```sh
#!/bin/sh
set -eu
manifest() {
  echo '# kernel';   uname -r
  echo '# packages'; dpkg-query -W -f='${Package} ${Version}\n'
  echo '# tools';    git --version; podman --version; python3 --version; crun --version | head -n1
  echo '# links';    ip -o link | awk '{print $2, $3}'
  echo '# routes';   ip route; ip -6 route
  echo '# mounts';   findmnt -rn -o TARGET,SOURCE,FSTYPE | sort
  echo '# users';    getent passwd | cut -d: -f1,3,4,6,7; getent group sudo
  echo '# subids';   cat /etc/subuid /etc/subgid
  echo '# services'; systemctl list-unit-files --state=enabled --no-legend | awk '{print $1}' | sort
  echo '# modprobe'; sha256sum /etc/modprobe.d/theseus-seal.conf
  echo '# tester-env'; sudo -iu tester env | sort
  echo '# images';   sudo -iu tester env XDG_RUNTIME_DIR=/run/user/$(id -u tester) \
                       podman images --no-trunc --format '{{.Id}} {{.Repository}}:{{.Tag}} {{.Digest}}' | sort
  echo '# wheelhouse'; [ -d /opt/theseus/wheelhouse ] && (cd /opt/theseus/wheelhouse && sha256sum -- *) || echo none
  echo '# self';     sha256sum /root/seal-check.sh
}
fail() { echo "SEAL FAIL: $*"; exit 1; }
case "${1:-}" in
  baseline) manifest ;;
  check)
    manifest | sha256sum
    [ "$(ip -o link | awk '{print $2}')" = "lo:" ]                    || fail "interface other than lo"
    [ -z "$(ip route; ip -6 route)" ]                                 || fail "route present"
    ! findmnt -rn -o FSTYPE | grep -Eqx '9p|virtiofs|cifs|smb3|nfs4?|fuse.*|drvfs|vboxsf' || fail "host share mounted"
    ! awk '{print $1}' /proc/modules | grep -Eqx 'hv_sock|vsock|9p|9pnet|virtiofs|cifs|nfs|fuse' || fail "share/socket module loaded"
    [ -z "$(ss -H -a -A inet,inet6)" ]                                || fail "inet socket present"
    [ -z "$(ss -H -a --vsock 2>/dev/null)" ]                          || fail "vsock socket present"
    for h in /root /home/*; do
      for f in .ssh .git-credentials .config/gh .docker/config.json .netrc .aws .codex .claude; do
        [ ! -e "$h/$f" ] || fail "credential path $h/$f"
      done
    done
    [ -z "$(ls /run/user/*/ssh-agent* /run/user/*/gnupg 2>/dev/null)" ] || fail "agent socket"
    ! grep -rIlE 'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY' \
        /root /home /etc /opt 2>/dev/null                             || fail "token-shaped string"
    ! sudo -l -U tester | grep -q 'may run'                           || fail "tester has sudo"
    echo "SEAL OK" ;;
  *) fail "usage: seal-check.sh baseline|check" ;;
esac
```

The script checks two things:
- Explicit exclusions on top of the manifest. Matching the manifest alone could preserve a share that was present at seal time.
- Sockets, not only the route table. A namespace with an empty route table can still hold inherited sockets.

The manifest is recorded and checked with the output disk attached but not mounted. Its mount list never includes the transfer media.

## 5. Synthetic credentials only

**Never inside the VM:**
- GitHub tokens or `gh` logins;
- SSH keys;
- Windows or Microsoft accounts;
- API keys for any agent or provider;
- anything from the private project.

The agents themselves never run inside the VM.

**`vmadmin` password:** fresh and random, VM-only, used only at the console and kept only in Z0's password manager. If it ever appears in a file, a commit or the evidence log, rotate it and rebuild.

**`tester` and `theseus-launcher`:** both are locked, with no keys and no sudo.

**Replica su credentials (ADR 0003):**
- They are generated inside the VM at image-build time (`openssl rand -hex 16`) for a dedicated replica account inside the replica image only.
- They are recorded nowhere outside the VM, and tests never print them.
- They are discarded with every restore.
- They match no production credential, by construction.

**Labelling:** every run record states `environment: hyperv-vm-replica`. Replica results are never presented as workstation production evidence. WSL production denial checks stay on the actual workstation (ADR 0007 §2).

## 6. Protected evidence store (WSL, ext4, root-owned)

One-time setup by Z0:

```sh
sudo install -d -m 0755 -o root -g root /var/lib/theseus/evidence /var/lib/theseus/evidence/runs
sudo touch /var/lib/theseus/evidence/hashes.txt && sudo chmod 0644 /var/lib/theseus/evidence/hashes.txt
sudo chattr +a /var/lib/theseus/evidence/hashes.txt        # append-only; lsattr shows 'a'
```

Each entry is appended **immediately** from Windows, with ASCII paths only:

```powershell
"<run> <utc> <what> <value>" | wsl -u root -- sh -c 'cat >> /var/lib/theseus/evidence/hashes.txt'
```

## 7. Rehearsal (on `base`; no reviewed or candidate code)

This answers R2 finding 1: independent, recorded passes for the actual users and backend before any reviewed code runs.

The rehearsal input is a throwaway repository that Z0 writes in WSL. It contains one script, `probe.sh`, which:
- prints `id`, `ip -o link` and `ip route`;
- attempts `getent hosts example.com`, which must fail;
- writes `probe.out`.

It runs as `tester` through steps 5–9 of §8.

**Privileged rehearsal:** as root, `su` into a throwaway synthetic local account with a synthetic password, and back out.

**Backend control:** on `golden` only, run `podman run --rm --network=none <sealed gate image ID> true` as `tester`.

Expected results are written down before the run and compared afterwards. The rehearsal earns **no execution credit**. It is recorded as a rehearsal.

## 8. Each run

1. **Restore and attach.** In the evidence log, record the run ID, the reviewed commit, the ISO hash and the Z0 authorisation reference. Then restore the checkpoint and attach fresh media: build them as in §4.1 and attach them as in §4.2, steps 1–3.
2. **Windows-side checks** (§4.2), with the output going into the log.
3. **Boot and check inside.** Boot, then run `/root/seal-check.sh check` as root. The manifest hash must equal the recorded one and the result must be `SEAL OK`. Z0 logs both.
4. **Mount and verify the input.** Mount it as root, then verify its hashes:
   ```sh
   mkdir -p /mnt/in /mnt/out && mount -o ro /dev/sr0 /mnt/in && (cd /mnt/in && sha256sum -c SHA256SUMS)
   ```
5. **Clone and materialise exactly the reviewed tree** as `tester`, with no checkout filters. This answers R2 finding 2.
   ```sh
   SHA=$(cat /mnt/in/commit.txt); TREE=$(cat /mnt/in/expected-tree-id.txt)
   git clone --no-local --no-checkout /mnt/in/in.bundle ~/repo
   git -C ~/repo fsck --full --strict
   [ "$(git -C ~/repo rev-parse "$SHA^{tree}")" = "$TREE" ]
   git -C ~/repo ls-tree -r --full-tree "$SHA" | diff - /mnt/in/expected-tree.txt
   git -C ~/repo ls-tree -r --full-tree "$SHA" | while IFS="$(printf '\t')" read -r meta path; do
     set -- $meta
     case "$1" in 100644|100755) ;; *) echo "STOP: mode $1 $path"; exit 1 ;; esac
     mkdir -p "$HOME/repo/$(dirname -- "$path")"
     git -C ~/repo cat-file blob "$3" > "$HOME/repo/$path"
     if [ "$1" = 100755 ]; then chmod 0755 "$HOME/repo/$path"; else chmod 0644 "$HOME/repo/$path"; fi
   done
   git -C ~/repo read-tree "$SHA"          # index only; keeps the Git objects for Git-dependent cases
   ```
   Then compare independently. Every path, mode and raw blob must match, and there must be no extra entries:
   ```sh
   cd ~/repo
   find . -path ./.git -prune -o ! -type d ! -type f -print | grep . && echo "STOP: non-regular file"
   find . -path ./.git -prune -o -type f -print | sed 's|^\./||' | sort > /tmp/actual-paths
   cut -f2 /mnt/in/expected-tree.txt | sort | diff - /tmp/actual-paths
   while IFS="$(printf '\t')" read -r meta path; do
     set -- $meta
     [ "$(git hash-object --no-filters -- "$path")" = "$3" ] || echo "STOP: bytes $path"
     case "$1:$(stat -c %a -- "$path")" in 100755:755|100644:644) ;; *) echo "STOP: mode $path" ;; esac
   done < /mnt/in/expected-tree.txt
   ```
   Any `STOP` line or `diff` output ends the run: record it, restore and do not execute. Root logs the comparison result in `run.json`.
6. **Execute the frozen invocation** from `/mnt/in/invocation.txt`, through a root wrapper. The wrapper captures status independently of the code under test:
   ```sh
   U=$(id -u tester); START=$(date -u +%FT%TZ)
   timeout --kill-after=30 <limit from brief> sudo -iu tester env -i HOME=/home/tester PATH=/usr/bin:/bin LANG=C.UTF-8 \
     XDG_RUNTIME_DIR=/run/user/$U THESEUS_EVIDENCE_FILE=/home/tester/evidence/evidence.jsonl THESEUS_EVIDENCE_RUN=<run> \
     sh -c 'mkdir -m 0700 -p ~/evidence && cd ~/repo && exec <invocation>' > /root/stdout.txt 2> /root/stderr.txt
   STATUS=$?; END=$(date -u +%FT%TZ)
   ```
7. **Write `run.json` as root.** It records the facts the procedure itself observed, not anything the subject reported:

   | Field | Value |
   |---|---|
   | `run` | run ID |
   | `environment` | `hyperv-vm-replica` |
   | `vm_id`, `checkpoint_id` | the sealed identity |
   | `baseline_sha256` | manifest hash |
   | `input_iso_sha256` | ISO hash |
   | `commit`, `tree` | reviewed commit and tree |
   | `tree_comparison` | `match` |
   | `invocation_sha256` | hash of the invocation text |
   | `start`, `end` | UTC times |
   | `exit_status` | wrapper's captured status |

   Copy `run.json`, `stdout.txt`, `stderr.txt`, the seal-check output and `~tester/evidence/` to `/mnt/out/<run>/`. Then `umount /mnt/out && poweroff`.
8. **Collect on Windows, read-only:**
   ```powershell
   Get-VMHardDiskDrive -VMName $vm | Where-Object Path -eq $out | Remove-VMHardDiskDrive
   $vol = Mount-VHD -Path $out -ReadOnly -Passthru | Get-Disk | Get-Partition | Get-Volume
   Get-ChildItem -Recurse -File "$($vol.DriveLetter):\" | Get-FileHash -Algorithm SHA256 |
     ForEach-Object { "<run> $((Get-Date).ToUniversalTime().ToString('s'))Z file $($_.Hash.ToLower()) $($_.Path)" } |
     wsl -u root -- sh -c 'cat >> /var/lib/theseus/evidence/hashes.txt'
   Copy-Item -Recurse "$($vol.DriveLetter):\<run>" F:\theseus-vm\collected\<run>
   Dismount-VHD -Path $out; Set-ItemProperty $out -Name IsReadOnly -Value $true   # the VHDX itself is kept as evidence
   ```
   Then in WSL, as root:
   1. Copy `/mnt/f/theseus-vm/collected/<run>` into `/var/lib/theseus/evidence/runs/<run>/`.
   2. Run `chmod -R a-w`.
   3. Run `sha256sum` and append the result.

   Both hash sets must agree. A mismatch is recorded, never overwritten.
9. **Discard:** restore the checkpoint again. Nothing from a run is carried forward. The input ISO and output VHDX are kept, read-only, for reproduction and research (ADR 0007 §6).

## 9. Open points for Z0

- Is the host-wide enhanced-session setting acceptable?
- Are the resource sizes acceptable: 4 GB, 2 vCPUs and a 40 GB disk on `F:`?
- Is the `Default Switch` acceptable for provisioning only?
- When is `golden` built (§3.1)? That needs reviewed image inputs and authorisation.
- Which V-obligations close on this procedure? This waits on the pending decomposition disposition.
