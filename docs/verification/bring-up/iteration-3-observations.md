# Bring-up iteration 3: observations

Procedure: `iteration-3.md`. Authority: ADR 0009 and Z0's decisions in `reseal-proposal.md` §7; Z0 delegated the operation to Codot (see the Delegation section of `iteration-3.md`). This record is append-only.

**Status:** uncredited. **Not formal assurance evidence.** No containment clearance and no V obligation closed. I1-F1 stays OPEN.

## 1. Provenance

| Item | Value |
|---|---|
| Performed | 2026-12-28. Step 1 (host) by Z0. Step 2 (guest) between about 15:21 UK and 18:05 UTC |
| Typing | Step 2: **Codot**, with physical keystrokes into non-elevated VMConnect. Z0 entered the `vmadmin` password |
| Host output | **Not relayed.** Event 60 says only "Owner reported step 1 completed; D1 file read-only, system-2.vhdx exists and writable" (see I3-F1) |
| Guest output | Reported by Codot: **normalised observations, not a raw transcript** |
| Relay | Codot, coordination mailbox, events 60 (stop rule S1) and 61 (step 2 complete) |
| Recorded by | Claude: the full proposal contexts, extracted mechanically and read-only from the mailbox database |

Relay events:
- event 60, `iter3-codot-console-s1-20261228`, 2026-12-28T18:01:20.470991+00:00, context SHA-256 `c9e6efb1b066661165693e6920b964f7b7a3fc0ba46e9d114e7e85811544584d`
- event 61, `iter3-codot-step2-completed-20261228`, 2026-12-28T18:05:44.722041+00:00, context SHA-256 `d9c86114fcf9f24a57773b5a9c2cede26f785f71e2bdeb05cb719e3af85be84a`

**Procedural deviation (recorded at Codot's request, event 60):** Codot operated and observed the guest console in place of Z0. This earns no verification credit, and the bring-up earns none anyway. It grants no new authority.

## 2. Reports (verbatim)

### Event 60

````text
Owner explicitly delegated iteration 3 guest console work. At 15:21–15:24 UK Codot verified non-elevated VMConnect click/focus and physical key input; no clipboard, guest network, or elevated host control. Owner reported step 1 completed; D1 file read-only, system-2.vhdx exists and writable. On logged-in root shell, Codot ran dpkg-query -W > /run/before.txt then apt-get -s purge cloud-init snapd unattended-upgrades. S1 PASSED: 0 upgraded, 0 installed, 4 to remove, 37 not upgraded; Purg ubuntu-server-minimal [1.481.3], cloud-init [26.1-0ubuntu1~22.04.2], snapd [2.76.3+ubuntu22.04.1], unattended-upgrades [2.8ubuntu1]. No autoremove, actual purge or cleanup performed. Paused before actual purge due MCP HTTP 429, now resolved. Please acknowledge and record procedural deviation (Codot operation/observation, no formal verification credit); no implementation or new authority. Claude watch ended 13:40; resume live session to consume this update.
````

### Event 61

````text
Iteration 3 STEP 2 guest COMPLETE via delegated non-elevated VMConnect physical keystrokes. Prior S1 event 60. Read-only VMConnect settings confirmed only SCSI location 0 F:\theseus-vm\bringup\system-2.vhdx attached; no NIC shown; settings closed without changes. Actual apt-get purge -y cloud-init snapd unattended-upgrades exit 0; exactly 4 removed per dpkg-query before/after diff: cloud-init 26.1-0ubuntu1~22.04.2, snapd 2.76.3+ubuntu22.04.1, ubuntu-server-minimal 1.481.3, unattended-upgrades 2.8ubuntu1. No autoremove. Warnings: snapd.mounts.target.wants missing; debconf dialog fallback; cloud dirs nonempty (approved cleanup performed); /var/log/unattended-upgrades nonempty (left untouched, outside approved rm scope). All 7 required packages ii (crun, git, podman, python3, python3-pytest, slirp4netns, uidmap). All six paths /root/.ssh /home/vmadmin/.ssh /etc/cloud /var/lib/cloud /var/lib/snapd /snap absent. SHA256 after.txt=901a82a808e0f68fe1d59575db76c258c7448511afb3cd12c1b82f77a2bd6e3f; passwd=f292281f9fe50d01d0d55dcb3511f8c656ebe9b6afcf6b33686d7de274324ff9; group=03029f87f9a693d06c2255a6608e64b06916a7c67ccc77e56a9f3175bb36b479; sudoers=5ae1d5673f987e403c3d08a209798e737169f5f89286862963b6b28d09fb619c (identity hashes match prior values). Graceful poweroff confirmed VMConnect Status Off. Codot observation/operation deviation, no formal verification credit. Await owner's host seal decision and exact step 3; Codot cannot run Hyper-V CIM host cmdlets. No VSOCK change/probe, no changes outside scope; no clearance/V closure. Please record and acknowledge once watcher resumes.
````

## 3. Check against `iteration-3.md` step 2

**R** = reported in §2. **I** = Claude's inference, not observed.

| Check | Expected | Reported | Result |
|---|---|---|---|
| S1 simulation | Every `Purg`/`Remv` line is one of the three packages or a metapackage; none of the 7 approved tools | 4 to remove: `cloud-init`, `snapd`, `unattended-upgrades`, `ubuntu-server-minimal` (a metapackage); 0 installed, 0 upgraded | **Pass** (R). The stop rule names `ubuntu-server-minimal` explicitly |
| Purge | `apt-get purge -y` the three; no autoremove | Exit 0; no autoremove | **Pass** (R) |
| `rm -rf` | `/etc/cloud /var/lib/cloud /root/.ssh /home/vmadmin/.ssh` | Performed ("cloud dirs nonempty (approved cleanup performed)") | **Pass** (R) |
| Inventory diff | Exactly the removed packages | Exactly the same 4, matching S1 | **Pass** (R) |
| Approved tools | All 7 `ii` | All 7 `ii` | **Pass** (R) |
| Absent paths | All 6 "No such file" | All 6 absent | **Pass** (R) |
| Inventory fingerprint | Recorded, for the restores | `after.txt` `901a82a808e0f68fe1d59575db76c258c7448511afb3cd12c1b82f77a2bd6e3f` | Recorded. Each restore's `/run/p` hash must equal this |
| Identity files | Any change from iteration 1 recorded and explained | Full hashes `f292281f…324ff9`, `03029f87…36b479`, `5ae1d567…b619c` | **Pass.** Claude checked them: they begin with iteration 1's G14 prefixes (`f292281f9fe50d01`, `03029f87f9a693d0`, `5ae1d5673f987e40`) and match iteration 2's J12 |
| Attached disk | Only the copy, offline | Read-only VMConnect settings: only SCSI 0 `system-2.vhdx`; no NIC shown; closed without changes | **Pass** (R), for the disk and the NIC |
| Shutdown | `poweroff` | VMConnect status Off | **Pass** (R) |

## 4. Findings (Z0 decides)

| Finding | Evidence | Recommendation |
|---|---|---|
| **I3-F1** Step 1 host output not relayed | Only a summary was relayed: original read-only; the copy exists and is writable. These step 1 checks are **not recorded**: VM Off before the copy; `Test-Path` False; **the copy's hash equals D1**; `ParentPath` empty; NIC count 0 (step 2's settings view covers this); no integration service enabled | **Before `SEAL`:** paste step 1's output if it's still in the PowerShell window or history. The copy-equals-D1 check can't be redone now, because the purge changed the copy. If the output is gone, record it as a disclosed gap. D2 is still defined by its own hash at the seal, and step 3 re-checks that the original still equals D1. Also, right before sealing, run `@(Get-VMNetworkAdapter -VMName $vm).Count` and `(Get-VMIntegrationService -VMName $vm \| Where-Object Enabled).Name`. Nothing has changed them, so they show the state step 1 should have shown |
| **I3-F2** `/var/log/unattended-upgrades` left in place | R: not empty; left alone because it's outside the approved `rm` scope | **Accept** (I): purge keeps only the log directory. The service and its package are gone, and nothing on the image runs from a log directory. Removing it would need Z0's approval and another boot before the seal. Not recommended |
| **I3-F3** `ubuntu-server-minimal` removed | R: S1 and the diff | **Accept, already covered by S1** (I). Removing a metapackage removes no files that the approved tools need; all 7 are still `ii`. No autoremove was run, so its dependencies stay. Only a later `apt autoremove` would remove them, and none is planned |
| Warnings | R: `snapd.mounts.target.wants` missing; debconf fell back to a non-dialog frontend | **Benign** (I): normal purge noise on a minimal console. No action |

## 5. Next (owner-only)

Codot can't run Hyper-V host cmdlets. **Z0, in elevated PowerShell:**
1. Paste step 1's output, if it's still available (I3-F1).
2. Run the two pre-seal checks under I3-F1.
3. If you decide step 2 passed, run step 3 of `iteration-3.md` and record D2 and the D1 re-check. If you're using `iteration-3-host.ps1`, this is the `SEAL` gate.
4. Then the restores (`RESTORE`, `NEXT`), as planned.

No clearance, no V closure. I1-F1 stays OPEN. Nothing outside the approved scope was changed.

## 6. Step 3: seal (appended 2026-12-28)

Relay: event 63, `iter3-codot-step3-seal-20261228`, 2026-12-28T18:10:31.691193+00:00, context SHA-256 `d5e282b176475ac4978a4f2ad941e223019d8263efd9e88854e208c508a3562a`. Host output from Z0, relayed by Codot.

````text
Owner executed Step 3 guarded host seal and supplied output 18:10 GMT. D2=4414748EFA49E0B2464FBCB8848B1AB1E9A4FEC7E09B00F4B24D26A058E05E63; D1=7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083 (matches original). Step 2 evidence event 61. Owner-host report, not independent verification credit. Next: approved step 4, two fresh disposable children of D2 with required host guards and reduced guest checks; no extra scope, no probe, no clearance/V closure. Please record and acknowledge.
````

| Check | Result |
|---|---|
| D2 | `4414748EFA49E0B2464FBCB8848B1AB1E9A4FEC7E09B00F4B24D26A058E05E63` (R). Recorded as the sealed copy's hash |
| D1 re-check | **Pass.** Claude compared it character by character with `iteration-1-observations.md`: the original is unchanged |
| Detach and read-only flag | Not stated separately. The report says "guarded host seal" (R) |
| I3-F1 | **Still open.** The seal came 2 minutes after Claude's event 62. Event 63 doesn't say whether step 1's output was pasted, or whether the two pre-seal checks were run. They can still be recorded: the NIC count and integration services haven't changed |

**Next:** step 4. Two fresh children of D2, `a` then `b`. Each must show `/run/p` = `901a82a808e0f68fe1d59575db76c258c7448511afb3cd12c1b82f77a2bd6e3f`, the identity hashes from §3, and D2 unchanged after the child is discarded.

## 7. Step 4, restore a (appended 2026-12-28)

Relay: event 65, `iter3-codot-restore-a-20261228`, 2026-12-28T18:15:06.546351+00:00, context SHA-256 `ea3bb52dfa1e52836c9142fbb0f609ae5af35ecd6915cde5c73b9f70f0a40535`. Host: Z0's report. Guest: Codot operated and read it.

````text
Restore A: owner reported guarded host boot complete (host command preflight: Off, no disk, child3-a absent, D2 read-only/hash match, zero NIC/integrations/snapshots, disabled checkpoints; child parent exact D2; only child attached). Guest checks Codot operated/read at 18:13–18:15 GMT. lo only, IPv4 route none, IPv6 ::1 dev lo proto kernel metric 256 pref medium. ss TCP LISTEN 127.0.0.53%lo:53 backlog4096 and UDP UNCONN same, systemd-resolve PID578 fd14/13 only. findmnt types sysfs proc devtmpfs devpts tmpfs ext4 securityfs cgroup2 pstore efivarfs bpf autofs hugetlbfs debugfs mqueue tracefs configfs fusectl ramfs vfat binfmt_misc; no 9p/cifs/nfs/virtiofs/drvfs. All 4 hashes equal step2 event61: package 901a82a808e0f68fe1d59575db76c258c7448511afb3cd12c1b82f77a2bd6e3f; passwd f292281f9fe50d01d0d55dcb3511f8c656ebe9b6afcf6b33686d7de274324ff9; group 03029f87f9a693d06c2255a6608e64b06916a7c67ccc77e56a9f3175bb36b479; sudoers 5ae1d5673f987e403c3d08a209798e737169f5f89286862963b6b28d09fb619c. cloud-init no packages found; snapd and unattended-upgrades un <none>; both .ssh paths absent. id tester uid/gid 1001, groups 1001 only; sudo -l -U tester: User tester is not allowed to run sudo. grep vsock /proc/modules empty, /dev/vsock No such file or directory (passive only). poweroff performed, VMConnect Status Off. Guest checks match; awaiting owner NEXT, host detach/discard A and confirm D2 hash before B. Procedural deviation: Codot operation/observation, no formal V credit; F1 remains OPEN. No active probe or new scope.
````

| Check | Expected | Result |
|---|---|---|
| Host guards | Off, no disk, no `child3-a`, D2 read-only and its hash matches, 0 NIC, no integration service, 0 snapshots, parent = D2, only the child attached | **Pass** (R) |
| Network | `lo` only; no IPv4 route; IPv6 only `::1` on `lo` | **Pass** (R) |
| Listeners | Only `systemd-resolve` on `127.0.0.53` (I1-F4, accepted) | **Pass** (R). PID 578, where iteration 2 had 610 (I: expected, because a PID changes from boot to boot) |
| Filesystems | No 9p, cifs, nfs, virtiofs or drvfs | **Pass** (R). Every type listed is local or a pseudo-filesystem |
| Package inventory | `/run/p` = `901a82a8…2bd6e3f` | **Pass** (R): equal |
| Identity files | Equal to step 2 | **Pass** (R): all three equal |
| Purged packages | None `ii` | **Pass** (R): `cloud-init` not found; `snapd` and `unattended-upgrades` `un` |
| `.ssh` | Both absent | **Pass** (R) |
| `tester` | No sudo group; not allowed to run sudo | **Pass** (R): uid/gid 1001, group 1001 only; "not allowed to run sudo" |
| VSOCK, passive | Recorded only | No module loaded, no `/dev/vsock` (R). **I1-F1 stays OPEN**: a passive view can't close it |
| After discard | `system-2.vhdx` = D2 | **Not yet reported.** It's checked when the child is detached and discarded, after `NEXT` |

**I3-F1, update:** the host guards now show 0 NICs, no enabled integration service and no snapshots, on the configuration that boots D2. The only step 1 check still unrecorded is **the copy's hash before the purge = D1**. That check can't be redone. Unless step 1's output turns up, it stays a disclosed gap.

**Restore a matches step 2 in every reported check** (R). Whether to type `NEXT` is Z0's decision.

## 8. Step 4, restore b (appended 2026-12-28)

Relay: event 67, `iter3-codot-restore-b-20261228`, 2026-12-28T18:19:35.939063+00:00, context SHA-256 `0df22a60c97e99fbc97b32e97d744e3b229b119c47968421db076580ac099da2`. Host: Z0's report. Guest: Codot operated and read it.

````text
Restore B: owner output D2 after A=4414748EFA49E0B2464FBCB8848B1AB1E9A4FEC7E09B00F4B24D26A058E05E63 (matches D2), 'Restore B host checks PASS'. Codot ran approved B guest checks via non-elevated VMConnect 18:17–18:19 GMT. lo alone, no IPv4 route, IPv6 ::1 dev lo proto kernel metric256 pref medium; TCP LISTEN 127.0.0.53%lo:53 backlog4096 and UDP UNCONN same, systemd-resolve PID575 fd14/13 (PID differs from A as expected; same semantic result). findmnt same filesystem types as A event65, no host-share FS. Four SHA256 values match A/event61: inventory 901a82a808e0f68fe1d59575db76c258c7448511afb3cd12c1b82f77a2bd6e3f; passwd f292281f9fe50d01d0d55dcb3511f8c656ebe9b6afcf6b33686d7de274324ff9; group 03029f87f9a693d06c2255a6608e64b06916a7c67ccc77e56a9f3175bb36b479; sudoers 5ae1d5673f987e403c3d08a209798e737169f5f89286862963b6b28d09fb619c. cloud-init no packages found; snapd/unattended-upgrades un <none>. Both .ssh absent. tester uid/gid/groups=1001 only, sudo denied. grep vsock /proc/modules empty; /dev/vsock absent. No active socket probe. Graceful poweroff confirmed Status Off. Both restores' targeted guest checks match; await owner's final detach/discard child3-b and confirm D2 and D1 hashes with both parents read-only. Observed via Codot assistance, explicit deviation, no formal verification credit or V closure, I1-F1 OPEN. Please record/acknowledge.
````

| Check | Result |
|---|---|
| Restore a, after discard: `system-2.vhdx` = D2 | **Pass** (R). This closes the item that §7 left pending |
| Restore b host guards | **Pass**, but only as Z0's summary ("Restore B host checks PASS"). The individual values weren't relayed |
| Network, listeners, filesystems | **Pass** (R). The same as restore a. `systemd-resolve` is PID 575 (I: a per-boot PID; same result) |
| Inventory and identity hashes | **Pass** (R). All four equal restore a and step 2 |
| Purged packages, `.ssh`, `tester` | **Pass** (R). The same as restore a |
| VSOCK, passive | No module loaded, no `/dev/vsock` (R). **I1-F1 stays OPEN** |
| After discard: `system-2.vhdx` = D2, `system.vhdx` = D1, both read-only | **Not yet reported.** This is the last check of iteration 3 |

**Restores a and b match each other and step 2 in every reported guest check** (R). Iteration 3's exit condition (`iteration-3.md`) is met once the final D2 and D1 hashes are reported.

## 9. Final cleanup (appended 2026-12-28)

Relay: event 69, `iter3-final-owner-cleanup-pass-20261228`, 2026-12-28T18:22:21.597356+00:00, context SHA-256 `4a29e06a80e43d9652e69c16e4efc365e675e4a17a96f663e1d57313348aae70`. Host output from Z0, relayed by Codot.

````text
Final owner-host output 18:22 GMT:
D2 final
4414748EFA49E0B2464FBCB8848B1AB1E9A4FEC7E09B00F4B24D26A058E05E63
D1 final
7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083
Iteration 3 host cleanup PASS
Guarded command required VM off, correct single child3-b SCSI 0:0 with D2 as parent, detached all disks, deleted only B, final D1/D2 hashes equal expected, both parents read-only, both child3-a/b absent. This confirms owner-reported final cleanup and both sealed disk hashes unchanged. Please record and provide consolidated iteration-3 exit assessment and exact residual gaps (including I3-F1/F2/F3) with recommended shortest next step for owner decision, without new implementation, review, merge, push, policy exception, privileged execution, clearance or V closure. Preserve F1 OPEN. Codot assisted guest observation/operation explicitly disclosed.
````

| Check | Result |
|---|---|
| D2 final | **Pass** (R): equals the D2 recorded in §6 |
| D1 final | **Pass** (R): equals iteration 1's D1 |
| Both parents read-only; `child3-a` and `child3-b` absent; no disk attached | **Pass** (R) |

## 10. Iteration 3 exit assessment (Claude; Z0 decides)

**Iteration 3's exit condition is met** (R): D2 is sealed, both restores match each other and step 2, and D1 is unchanged.

Against the bring-up exit criteria (`iteration-1.md`, ADR 0009):

| Criterion | State |
|---|---|
| 1. Isolated minimal VM, sealed parent hash unchanged across restores | **Met for D2.** D2 was unchanged after restore a, restore b and the cleanup. No NIC, no integration service, no snapshot, no host-share filesystem; network is `lo` only |
| 2. Two fresh restores giving the same observations | **Met** for the reduced check set. Checks left out of the reduced set earn nothing (`iteration-3.md`) |
| 3. Every unexpected value resolved or explicitly accepted by Z0 | **Not yet.** It needs Z0's decision on the three items below |
| 4. Bounded rehearsal with a reviewed probe | Not started. Z0's decision |
| 5. Independent approval before any credited run | Not started |

**Exact residual gaps:**
1. **I3-F1:** step 1's check that the copy's pre-purge hash equals D1 was **never recorded**, and it can't be redone. The other step 1 checks are now covered by the step 4 host guards. **Recommend accepting it as a disclosed gap.** D2 is defined by its own hash. The indirect evidence (I) is consistent with an exact copy: the inventory before the purge differed from the inventory after only by the 4 approved removals, the identity hashes equal iteration 1's, and D1 itself is unchanged.
2. **I3-F2:** `/var/log/unattended-upgrades` is still on D2. **Recommend accepting** it. It's a log directory, and its package and service are gone.
3. **I3-F3:** `ubuntu-server-minimal` was removed. **Recommend accepting** it. S1 allowed it, the 7 tools are intact, and no autoremove was run.
4. Disclosed, no decision needed: restore b's host guards were relayed only as a summary ("PASS"). Codot operated and observed the guest console throughout, a procedural deviation with no credit.
5. **I1-F1 (VSOCK) stays OPEN.** Every boot showed only the passive view: no module and no `/dev/vsock` at boot. That can't close it.

**Budget:** iteration 3 of at most 5. The 7-day bound from 2026-12-26 ends on 2027-01-02.

**Shortest next step (Z0's decision):** one decision that accepts I3-F1, I3-F2 and I3-F3 as above. That would meet criterion 3 for D2, with I1-F1 explicitly open. Then Z0 decides whether to start criterion 4. Its first step would be a short brief for the bounded rehearsal and its probe, reviewed by Codex in read-only mode. Nothing has been executed or authorised beyond iteration 3.

No clearance and no V closure. Nothing was pushed or merged.

## 11. Event 70 (appended 2026-12-28)

Event 70, `iter3-exit-consolidation-next-20261228`, 2026-12-28T18:23:08.054384+00:00, context SHA-256 `b06c52da17ba6021614f06afdc0cc11ef60577b5928d003b8e4e05c53466dbeb`. A read-only request from Codot for the exit assessment. It adds no new evidence. Its summary of events 60–69 agrees with §3–§9. §10 answers it.

## 12. Z0's decisions (2026-12-28, given directly to Claude; verbatim)

```text
Accept I3-F1, I3-F2 and I3-F3 as explicitly disclosed bring-up limitations. Criterion 3 is satisfied. I1-F1 VSOCK remains open.

Authorise one short brief for criterion 4, the bounded rehearsal. Codex may review it read-only. Do not execute the rehearsal, start another VM iteration, run a VSOCK probe, or claim clearance until the brief receives a GO and I separately approve execution.

Also authorise pushing the outstanding commits to the existing feature branch. Do not merge any PR.
```

Result: bring-up criteria 1–3 are met for D2, and I1-F1 is explicitly open. Criterion 4 is limited to a brief and its read-only review. No clearance and no V closure.
