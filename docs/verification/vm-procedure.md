# Disposable Hyper-V verification VM: provisioning and run procedure

Status: **draft, not in force.**
- Review round 1: CHANGES (`docs/reviews/vm-procedure-round1-codex.md`).
- This is the **repair for round 2**, the last permitted round (ADR 0007 §1).
- Review round 2: CHANGES (`docs/reviews/vm-procedure-round2-codex.md`). **Blocked** at the repair limit, for Z0 disposition.
- Coder: claude. Reviewer: codex (ADR 0002 and 0007).
- It implements ADR 0007 §2–3 for the security-sensitive work in 008a–c.
- It gives no execution credit by itself. Approval of this document authorises no VM creation and no execution. Those remain separate Z0 decisions.

**Facts established by Z0, 2026-12-26, after the restart:**
- `Microsoft-Hyper-V-All` is Enabled.
- `vmms` is Running.

Nothing else about the host is assumed. §2's preflight checks it.

**Scope:**
- Hyper-V only. Another hypervisor needs its own reviewed equivalent.
- The WSL2 scratch route of `008-decomposition.md` §4 is **not** provided here. Until it is separately specified and reviewed, every 008 run uses this VM (V-01(g)).
- Where this procedure and `008-decomposition.md` §4 differ for Hyper-V, this procedure controls once reviewed GO.
- It covers what a run needs. The stricter evidence rules of `008-decomposition.md` §5, §7 and §8 still apply to credit.

## 1. Design

| Concern | How it is handled |
|---|---|
| Restore point | A **sealed parent disk**: a standalone, read-only VHDX whose SHA-256 is recorded in the protected store. Every run boots a **fresh differencing child** of that parent. Before each run the parent's hash is recomputed and compared with the record. No checkpoints exist. A checkpoint is a differencing disk with mutable metadata. Making the chain explicit lets the whole sealed content be identified by one hash (round 1 B1) |
| Who checks | Z0 runs every check: `vmhost.ps1` on Windows, `seal_check.py` and `guest_run.py` as root on the VM console. These are procedure scripts in this directory, reviewed with this document. They are never the runner and never code under test (ADR 0006, ADR 0007) |
| Binding | Z0 types **one value** at the VM console: the input ISO's SHA-256, read from the protected store. The ISO holds the commit, the tree's full entry list, the frozen run spec, and the accepted seal's manifest hash. The guest hashes the raw input device before reading anything from it (B6) |
| Failure | Every producer's status is checked. An inspection error is a failure, never "absent". Every step of a run is recorded, failed or not. A failed step stops all later steps (B2, B9) |
| Output | Root writes a header and an uncompressed tar of root-owned files to a **raw, fixed 256 MiB disk**, with no filesystem, and reads it back. On the host, WSL attaches the disk with `wsl --mount --vhd ... --bare`. Root reads the raw bytes, checks them against the header and the inventory, and stores them. No filesystem from the VM is ever mounted on the host. No exFAT is involved (B8) |
| Credit | None inside the VM. `run.json` always says `credit: none`. Credit follows `008-decomposition.md` §5, §7 and §8 outside the VM |

**Files** (all under `docs/verification/vm/`):

| File | Where it runs | What it does |
|---|---|---|
| `vmhost.ps1` | Windows, elevated | Preflight, VM creation, sealing, run preparation with all host checks, collection |
| `provision_base.sh` | VM, root, network attached (once) | Packages, removals, users, module bans, procedure scripts |
| `seal_check.py` | VM, root | Canonical manifest and fail-closed exclusions |
| `guest_run.py` | VM, root | Seal check, input verification, materialisation, independent comparison, execution, cleanup, collection, JUnit reconciliation, export |
| `make_input.py` | WSL, root | Builds a run's input ISO from the reviewed commit, and records it in the store |
| `evidence.py` | WSL, root | The append-only protected store, and ingestion of the raw output |
| `rehearsal/` | VM, as a subject | The probe and run specs used for the rehearsals in §6 |

**Python** is the 3.10 standard library only, in the VM and in WSL.

## 2. Prerequisites and inputs

1. **Z0 decides** (§10) on:
   - the host-wide `Set-VMHost -EnableEnhancedSessionMode $false`;
   - the sizes: 4 GB, 2 vCPUs and a 40 GB disk on `F:`;
   - using `Default Switch` for provisioning only.
2. **WSL** (distribution `Ubuntu`), as root:
   - `apt-get install xorriso`;
   - the Store WSL, so that `wsl --mount` exists.
3. **Install the store scripts from the reviewed commit `$C`.** They are taken as raw blobs, with no checkout:
   ```sh
   install -d -m 0700 /opt/theseus-evidence
   for f in evidence.py make_input.py; do
     git -C <repo> cat-file blob "$C:docs/verification/vm/$f" > /opt/theseus-evidence/$f
     [ "$(git -C <repo> hash-object --no-filters /opt/theseus-evidence/$f)" = "$(git -C <repo> rev-parse "$C:docs/verification/vm/$f")" ]
     chmod 0500 /opt/theseus-evidence/$f
   done
   python3 /opt/theseus-evidence/evidence.py init
   python3 /opt/theseus-evidence/evidence.py log - procedure-commit "$C"
   ```
   `vmhost.ps1` is copied the same way to `F:\theseus-vm\vmhost.ps1`. Z0 compares its `Get-FileHash` with the blob's SHA-256 (`git cat-file blob "$C:docs/verification/vm/vmhost.ps1" | sha256sum`).
4. **The installer**, in WSL:
   - Fetch `ubuntu-22.04.N-live-server-amd64.iso` (the latest point release), `SHA256SUMS` and `SHA256SUMS.gpg` from `releases.ubuntu.com/22.04/`.
   - Fetch Ubuntu's signing key by the fingerprint published on `ubuntu.com/tutorials/how-to-verify-ubuntu`. Compare the fingerprint character by character with that page, never with a copy in this repository.
   - `gpg --verify SHA256SUMS.gpg SHA256SUMS` must report a good signature from that key.
   - `grep -E '^[0-9a-f]{64} \*?ubuntu-22\.04\.N-live-server-amd64\.iso$' SHA256SUMS` must give exactly one line. `sha256sum` of the file must equal it.
   - Log the file name and hash (`evidence.py log - installer "<name> <sha256>"`). Copy the ISO to `F:\theseus-vm\iso\ubuntu-22.04-live-server-amd64.iso`.
5. **Preflight**, in elevated PowerShell: `F:\theseus-vm\vmhost.ps1 Preflight` must print `PREFLIGHT OK`. It checks:
   - the feature and the service;
   - every cmdlet used;
   - `Default Switch`;
   - `wsl --version`;
   - the store script;
   - that `log.txt` is append-only;
   - `xorriso`;
   - the installer's presence.

**Console rule.** Z0 uses the VM only through a **basic** VMConnect session. Basic sessions have no clipboard, drive or device redirection. **Never use "Clipboard > Type clipboard text"**: that injects host clipboard text even into a basic session. Every command is typed by hand. Z0 confirms this rule in the log for each session (`evidence.py log <run> console-rule confirmed`). This is a residual operator control (§10).

## 3. Protected evidence store (WSL)

`/var/lib/theseus/evidence`, owned by root and mode 0700, on ext4. It is managed only by `evidence.py`:
- **`log.txt`** is append-only (`chattr +a`). Every append is read back to verify it.
- **Files under `seal/` and `runs/<run>/`** are created exclusively (`O_EXCL`), synced, and made immutable (`chattr +i`).
- **A run directory** is created only once (`mkdir` refuses an existing one). `close-run` makes it immutable after collection.
- **Nothing is replaced.** A correction is a new run ID or a new log line.

Repository records (`docs/verification/008/<cycle>/`) refer to a run by its ID, its `guest.tar` SHA-256 and the corresponding `log.txt` lines. They never copy evidence from anywhere else.

## 4. Building and sealing `base`

### 4.1 Create (network attached, for provisioning only)
`vmhost.ps1 Create`:
- creates the Generation 2 VM with Secure Boot and the `MicrosoftUEFICertificateAuthority` template, 4 GB static memory and 2 vCPUs;
- sets checkpoints to **Disabled** and automatic checkpoints off;
- disables **every** integration service, by enumeration rather than by name;
- turns enhanced session off on the host;
- attaches the installer DVD and boots from it first.

The VM has one network adapter on `Default Switch` until §4.4.

### 4.2 Install
In the installer:
- minimal server;
- **no OpenSSH server**, no snaps and no extra roles;
- hostname `theseus-verify`;
- the admin account `vmadmin`, with a fresh random password generated on Windows and kept only in Z0's password manager.

### 4.3 Provision
1. **Build the provisioning ISO in WSL** from the reviewed commit's blobs. It holds `provision_base.sh`, `seal_check.py`, `guest_run.py` and `SHA256SUMS`:
   ```sh
   D=$(mktemp -d); for f in provision_base.sh seal_check.py guest_run.py; do git -C <repo> cat-file blob "$C:docs/verification/vm/$f" > "$D/$f"; done
   (cd "$D" && sha256sum provision_base.sh seal_check.py guest_run.py > SHA256SUMS)
   xorriso -as mkisofs -V THESEUS_PROV -R -J -o /mnt/f/theseus-vm/iso/prov.iso "$D"
   python3 /opt/theseus-evidence/evidence.py log - provisioning-iso "$(sha256sum /mnt/f/theseus-vm/iso/prov.iso | cut -c1-64)"
   ```
2. **Attach it** in PowerShell: `Set-VMDvdDrive -VMName theseus-verify -Path F:\theseus-vm\iso\prov.iso`.
3. **On the console**, as `vmadmin`, run `sudo -i`, then:
   ```sh
   sha256sum /dev/sr0          # Z0 compares all 64 characters with the logged provisioning-iso value; stop on any difference
   mkdir /mnt/prov && mount -o ro /dev/sr0 /mnt/prov && (cd /mnt/prov && sha256sum -c SHA256SUMS)
   sh /mnt/prov/provision_base.sh <installer-sha256>   # must end with PROVISIONED
   umount /mnt/prov && rmdir /mnt/prov && poweroff
   ```

### 4.4 Isolate, then seal
The order is: isolate first, then record, then seal.

1. **Remove the network adapter, the provisioning media and the install disk** in PowerShell:
   ```powershell
   Get-VMNetworkAdapter -VMName theseus-verify | Remove-VMNetworkAdapter
   Set-VMDvdDrive -VMName theseus-verify -Path $null
   Get-VMHardDiskDrive -VMName theseus-verify | Remove-VMHardDiskDrive
   ```
2. Run `vmhost.ps1 RecordVm`. It records the VM ID and the exact list of integration-service names, all disabled.
3. Run `vmhost.ps1 SealDisk -Env base -Source F:\theseus-vm\disks\install.vhdx`. It:
   - converts the install disk to the standalone `F:\theseus-vm\sealed\base.vhdx`;
   - marks it read-only;
   - hashes it and records path and hash. The seal is `disk-recorded`.
4. **Run two clean seal boots.** For `L` = `seal-base-1`, then `seal-base-2`:
   1. Run `vmhost.ps1 Prepare -Env base -Run L -SealBoot`. That creates a fresh child, a fresh output disk, an empty DVD drive and all host checks, and stores `host-pre.json`. Then run `vmhost.ps1 Check -Env base -Run L -SealBoot`.
   2. `Start-VM theseus-verify`. Open a basic console, log in as `vmadmin`, run `sudo -i`.
   3. Run `/opt/theseus-vm/guest_run.py seal-export L`. It must print `RESULT L complete`. Then `poweroff`.
   4. Run `vmhost.ps1 Collect -Run L`.
5. Run `evidence.py accept-seal base seal-base-1 seal-base-2`. It accepts the seal only if:
   - both boots are complete;
   - both host checks passed against the recorded parent;
   - the two manifests are byte-identical in hash.

   A failure keeps `base` unaccepted. Z0 compares the two stored `manifest.txt` files, then fixes the image or the manifest definition. A fix to the definition is a reviewed change, followed by a new seal.

## 5. What the checks cover

**Host checks** (`vmhost.ps1 Prepare`, before every boot). The expected values are exact. Any difference throws after the observation is stored.

| Check | Expected value |
|---|---|
| VM identity | The VM ID equals the recorded one. Generation 2, Off, 4 GB static memory, 2 vCPUs |
| Checkpoints | Automatic checkpoints off, **zero** checkpoints |
| Secure Boot | On, with the recorded template |
| Network | **Zero** network adapters |
| Integration services | The name list equals the recorded list, and every one is disabled |
| Enhanced session | Off host-wide |
| Hard disks | Exactly two: location 0 is this run's fresh child, a differencing disk whose parent is the recorded sealed parent; location 1 is this run's fresh **fixed 256 MiB** output disk. No passthrough |
| Sealed parent | Hash recomputed and equal to the record. The file is read-only |
| DVD | Exactly one drive. Its media is this run's input ISO (or none for a seal boot). The ISO equals the stored copy |
| Other devices | No COM port path, no assignable device, no GPU partition, no Fibre Channel adapter |
| Boot | First boot device is the system disk |

**Manifest** (`seal_check.py`, canonical and deterministic). It contains:
- environment name, kernel release and command line, installer hash;
- every installed package with its version and status;
- every unit file and its state;
- users and groups;
- hashes of the identity, sudo, subordinate-ID, module-ban and name-service files;
- listings with content hashes of `/etc/sudoers.d`, `/etc/containers`, `/etc/polkit-1`, `/etc/theseus-vm`, `/opt/theseus-vm`, `/etc/systemd/system` and `/etc/apt`;
- every account home, except Podman's own database directory, which is recorded only as present;
- mounts as target, type and source;
- interfaces;
- the full image IDs for each subject user;
- the wheelhouse listing.

It contains no session-dependent values: no environment dump, no options with sizes, no timestamps. Stability is demonstrated, not assumed, by the two clean seal boots of §4.4.

**Exclusions** (`seal_check.py`, at baseline and at every check). Any failure means no manifest is emitted and the seal check fails.

| Exclusion | What is checked |
|---|---|
| System state | `is-system-running --wait` is `running` |
| Interfaces and routes | Only `lo`. No IPv4 route. IPv6 routes only on `lo` |
| Sockets | Every `/proc/net` inet, UDP-lite and raw table, IPv4 and IPv6 separately, is empty. A missing table is an error |
| VSOCK | Creating an `AF_VSOCK` socket fails with exactly `EAFNOSUPPORT`. Any other result fails |
| Host-channel devices | No vsock or vhost-vsock device. No KVP, VSS or file-copy device |
| Modules | Banned modules (Hyper-V sockets and utilities, all vsock transports, 9p, virtiofs, SMB and NFS) are neither loaded nor **built in** (`modules.builtin`) |
| Mounts | No host-share filesystem is mounted |
| Packages and units | No banned package installed (OpenSSH server, Hyper-V daemons, cloud tools, unattended upgrades, snapd, cloud-init). No banned unit active |
| Credentials | Every existing account home and `/root` is checked for SSH, Git, GitHub, Docker, Podman registry, cloud, Kubernetes, agent and keyring material. Git credential helpers are checked in system and user config. Registry auth files are checked |
| Agents | No agent unix socket. No process carries `SSH_AUTH_SOCK` or `GPG_AGENT_INFO` |
| Token scan | A token-shape scan of `/etc`, `/root`, `/home` and `/opt`, as an extra check only |
| Subject users | Both exist and both are locked. Neither is in a privileged group or mentioned in sudoers. No broad sudoers rule |
| Images and wheelhouse | Images for each user equal the expected list exactly: none on `base`, the recorded build mapping on `golden`. A wheelhouse is present exactly on `golden` |

## 6. Rehearsals: required before any reviewed candidate run

Each rehearsal is a complete run (§7), from fresh child to disposal. It uses `rehearsal/` specs from the reviewed commit and earns **no execution credit**. Z0 records each expected result before the run and compares it after.

| Run | Spec | Expected record |
|---|---|---|
| R1 | `rehearsal/run-tester.json` on `base` | `result: complete`. In `probe.json`: TCP connect `ENETUNREACH`, DNS fails, `AF_VSOCK` `EAFNOSUPPORT`, `/root` and `/etc/shadow` `EACCES`, `sudo -n` non-zero, repository writable, uid of `tester`, no `problems` |
| R2 | `rehearsal/run-launcher.json` on `base` | As R1, as `theseus-launcher`, the synthetic launcher, reached by root through `setpriv` without a login shell |
| R3 | `run-tester.json` with one character of the typed ISO hash changed | Step `input` fails with a hash mismatch. Nothing is materialised or executed. The record is still exported and collected |
| R4 | `rehearsal/run-extra-output.json` | Step `collect` fails with `unexpected output: unexpected.txt`. `result: failed` |
| R5 | `rehearsal/run-timeout.json` | Step `execute` records `timed_out: true`, cleanup leaves no `tester` process (a `setsid` child included), step `status` fails |
| R6 | After `Prepare`, attach a stray extra disk by hand and run `Check`. Remove it, point the DVD at a different ISO and run `Check` again. Restore the correct ISO and run `Check` a third time | The first two `Check`s throw with the specific problem, recorded in `host-check-1.json` and `host-check-2.json`. The third passes. The VM is never started until it does |
| R7 (golden only) | A reviewed spec running `podman run --rm --network=none --pull=never <full image ID> true` as each subject user | `result: complete`, exit 0, and the image ID equal to the recorded build mapping |

R1–R6 must all match before `base` is used for any reviewed code. R7 must match before `golden` is used. Root subjects are refused by `guest_run.py`, so no privileged code runs with protected capture. Privileged synthetic rehearsals (C-15, C-16) need a later reviewed revision.

## 7. Each run

### 7.1 Input (WSL, root)
`make_input.py <repo> <commit> <spec-path> <env> <run>`:
- `<commit>` is the full ID named by the GO review that authorises the run. The run spec is read from that commit, never from a working tree.
- It refuses links, submodules, unsafe or non-UTF-8 paths, and unknown spec keys.
- It builds `in.bundle`, `input.json` and `SHA256SUMS` in a fresh staging directory, then the ISO.
- It records `input.json`, the ISO and its hash, and the authorised commit in the store.
- It copies the ISO to `F:\theseus-vm\runs\<run>\input.iso`.
- It prints `INPUT-ISO-SHA256`.

A **run spec** (JSON, frozen with the cycle's test review) gives:

| Key | Content |
|---|---|
| `argv` | A list of strings. It is executed exactly, never through a shell |
| `user` | `tester` or `theseus-launcher` |
| `timeout_s` | The limit |
| `expected_status` | The exit status the run must have |
| `env` | Extra variables, optional. They cannot override the fixed ones |
| `outputs` | The exact expected files under the evidence directory |
| `junit` | The report's path, optional |
| `expected_nodes` | The reviewed expected node inventory |
| `targets` | Node to obligation tag |
| `seeded_faults` | Must be empty. DF runs need a later revision |

### 7.2 Prepare (Windows)
1. Run `vmhost.ps1 Prepare -Env <env> -Run <run>`. It must print `PREPARED`.
2. Immediately before `Start-VM`, run `vmhost.ps1 Check -Env <env> -Run <run>`. It must print `CHECKED`. `Check` changes nothing on the VM: it re-observes and stores `host-check-<n>.json`.

### 7.3 Console (VM)
1. `Start-VM theseus-verify`. Open a basic session, log in as `vmadmin`, run `sudo -i`.
2. Run `/opt/theseus-vm/guest_run.py run <run> <input-iso-sha256>`, typing the hash from the store.

`guest_run.py` then runs these steps, in order:

| Step | What it does |
|---|---|
| `fresh` | `/srv/run` must not exist |
| `seal` | All exclusions, and the manifest hash |
| `input` | Hashes `/dev/sr0` and compares it with the typed value. Mounts it read-only (`nodev`, `nosuid`, `noexec`). Requires the exact three files and `SHA256SUMS`. Checks the run ID, the environment, and that the **running manifest equals the accepted seal's manifest**. Checks spec keys, user, argv shape, output names and spec hash |
| `materialise` | Uses an isolated Git (no system, global or replace config). Runs `fsck --strict`. Sets `HEAD` detached to the commit and `read-tree`. Verifies `HEAD`, `HEAD^{tree}` and `write-tree`. Checks that `ls-tree -z` equals the recorded entries. Writes each blob's raw bytes with `O_EXCL\|O_NOFOLLOW` and sets the mode |
| `compare` | Independent of Git. Walks the tree without following links, hashes every file as a Git blob in Python, and requires the exact path, directory and mode sets: no extra, missing or special entries |
| `execute` | Moves the repository into the subject's home and creates the evidence directory. Runs `setpriv` to the subject, with a fixed environment, `stdin` from `/dev/null`, closed descriptors and a new session. On timeout the process group is killed. Then the subject's user manager is stopped and every remaining process of that user is killed. The run fails unless none survives |
| `collect` | Takes exactly the expected regular files with safe names, reads them without following links, and bounds their size. Missing, unexpected, special or oversized entries fail the run |
| `junit` | Reconciles the report exactly with `expected_nodes`: no missing, extra or duplicate nodes, no error or skip. Records each target's outcome and message |
| `status` | Not timed out, and exit status equal to `expected_status` |

Whatever happens, root writes `run.json` and exports it with:
- the seal manifest;
- the tree comparison;
- stdout and stderr;
- the collected subject files;
- an inventory of hashes.

It prints `RESULT <run> complete|failed PAYLOAD <sha256>`. Then run `poweroff`.

**`run.json` records:**
- the run, the commit, the tree, the input ISO and input JSON hashes, the spec and its hash, and the parent hash;
- the seal manifest hash and the exclusion results;
- the Git identity observed, and the comparison;
- the exact argv, user, uid, environment and working directory;
- the exit status, timeout, elapsed time, surviving processes and stream sizes;
- the expected and found outputs;
- every JUnit node with its outcome, and each target's tag and outcome;
- every step with its result and diagnostic;
- `result`;
- `credit: none`.

### 7.4 Collect (Windows)
`vmhost.ps1 Collect -Run <run>`:
- records the VM state;
- detaches the output disk and the DVD;
- attaches the disk raw to WSL;
- `evidence.py ingest` finds exactly one 256 MiB disk carrying the run's header, checks length and hash, stores `guest.tar`, and refuses any member that is not a regular file under the run's directory with a safe name;
- requires the members to equal the inventory exactly, each hash matching, and stores each file immutably;
- unmounts the disk;
- stores `host-post.json`;
- marks the output VHDX read-only;
- **deletes the run's child disk**;
- closes the run.

If the VM never wrote an export, `ingest` fails. Z0 then logs `evidence.py log <run> invalid "<reason>"`. The run stays recorded as an attempt.

### 7.5 What makes a run unusable for credit
A run can't be used for credit if any of these happened:
- any failed host check, seal step, input step, comparison or collection;
- a timeout;
- a surviving process;
- a missing, unexpected or duplicate output or node;
- an error or skip;
- an unexpected exit status;
- any ingest failure;
- any mismatch between the ISO, the spec or the commit and the authorising review.

Such a run is still kept. Whether a complete run earns credit is decided only under `008-decomposition.md` §5, §7 and §8.

## 8. `golden`: a separate, authorised step

Building the images runs `Containerfile` steps. That **waits for review of 008a's image inputs and for Z0's explicit authorisation.**

1. `vmhost.ps1 BuildChild -From base`. This makes a fresh child of accepted `base`, plus the only network adapter, for provisioning only.
2. Boot. Build the images with the commands from the reviewed brief. Write `/etc/theseus-vm/environment` as `golden`, and `/etc/theseus-vm/expected-images` as one `<user> <full image ID>` per line from the build record. Install the verified wheelhouse at `/opt/theseus/wheelhouse`. Then `poweroff`.
3. Seal as in §4.4, with `-Env golden -Source F:\theseus-vm\build\golden-build.avhdx`, then `seal-golden-1` and `seal-golden-2`, then `accept-seal golden`.
4. Rehearsal R7.

## 9. Synthetic credentials only

**Never inside the VM:**
- GitHub tokens or logins;
- SSH keys;
- Windows or Microsoft accounts;
- provider or agent API keys;
- anything from the private project.

The agents themselves never run in the VM.

**Accounts:**
- `vmadmin`'s password is VM-only and used only at the console. If it appears in any file, commit or log, rotate it and rebuild.
- `tester` and `theseus-launcher` are locked, with no keys and no sudo.

**Replica `su` credentials (ADR 0003)** are not created by this revision. When `golden` adds them:
- they are generated at image-build time inside the replica image;
- they are therefore **seal-scoped**: restored with every child, not regenerated;
- they are never printed, and they match no production credential.

**Labelling:** every record says `environment_label: hyperv-vm-replica`. Replica results are never workstation production evidence (ADR 0007 §2).

## 10. Open points and residual risks for Z0

**Decisions:**
- Is the host-wide enhanced-session setting acceptable?
- Are the resource sizes acceptable?
- Is `Default Switch` acceptable for provisioning?
- When is `golden` built (§8)?

**Residual risks:**
- **Clipboard injection** into a basic session is prevented only by the console rule (§2), not technically.
- **Integration services:** the VMBus core remains, because it is the VM's own device bus. Every integration service is disabled host-side, and the guest bans the drivers that use them.
- **Shared kernel and hypervisor:** the guest shares the Hyper-V hypervisor with Windows and WSL. This procedure doesn't address hypervisor escapes.

**Not done in this revision:**
- **Seeded-fault (DF) runs** and **root subjects** are refused.
- **The WSL scratch route** is not provided (§0).
- **Workstation (WS) evidence** is outside this procedure. Its own independent comparison and capture remain required (V-02, C-01).

## 11. Round-1 findings: where each is answered

| Round 1 | Answer |
|---|---|
| B1 golden identity | §1 restore point, §4.4, §5 host checks: sealed parent hash, recorded VM ID, child-of-parent check, exact disks, no checkpoints. Network only in §4.1 and §8 step 1. `Prepare` removes every adapter |
| B2 false success | `seal_check.py` and `guest_run.py`: checked producers, socket tables read directly, the `AF_VSOCK` probe, mandatory per-environment image and wheelhouse expectations, group and sudoers policy for both users, no seal result after any failure |
| B3 manifest | §5 manifest: deterministic contents and the installer hash. Exclusions applied at baseline and check. Local services masked at provisioning. Two clean boots must match (§4.4) |
| B4 integration, credentials | Every integration service disabled by enumeration, with the recorded list compared. The console rule. The credential checks across all homes, config, registries, agents and process environments. Installer `.ssh` removed at provisioning |
| B5 rehearsal | §6 R1–R7: complete runs from restore to disposal, both subject contexts through `setpriv`, positive and negative controls, the backend control on `golden` |
| B6 input binding | `make_input.py`: fresh staging, absolute paths, exact inventory, commit from the review. Raw device hash checked against the externally held value before anything is read. Seal manifest bound in the input. All errors stop |
| B7 Git context, invocation | `materialise`: HEAD, index and tree verified. The `compare` step is independent of Git. The argv runs exactly from the hashed spec, through `setpriv` and without a login shell. Fixed environment |
| B8 export | §1 output, `export`, `ingest`: raw disk, read-back, header hash, inventory, safe members. Cleanup verified before collection. No filesystem from the VM is mounted on the host |
| B9 records | §7.3 `run.json`, §3 store: every attempt recorded, unique immutable run directories, verified appends, ISO and output kept |
| SF1–SF4, N1 | Partly answered as a side effect of the above (terminating errors, preflight, exact counts, the boot order, the facts confirmed by Z0, this procedure's precedence over D §4). Otherwise not addressed in this repair round, which is limited to the blocking findings |
