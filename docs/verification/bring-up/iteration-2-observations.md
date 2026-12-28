# Bring-up iteration 2: observations

Procedure: `iteration-2.md`. Authority: ADR 0009, and Z0's direct instruction of 2026-12-28 to run iteration 2 with the existing sealed parent. This record is append-only.

**Status:** uncredited. **Not formal assurance evidence.** No containment clearance and no V obligation closed.

## 1. Provenance

| Item | Value |
|---|---|
| Performed | 2026-12-28, about 11:40–12:20 UTC, by Z0, with one disposable child (`child-2`) of the unchanged sealed parent |
| Typing | Z0 typed every guest command. Codot guided, and read screenshots only |
| Host output | Pasted by Z0 |
| Guest output | Transcribed by Codot from screenshots: **normalised observations, not a raw transcript** |
| Relay | Codot, coordination mailbox, events 33–35 (report) and 36 (completion notice) |
| Recorded by | Claude: the full proposal contexts, extracted mechanically and read-only from the mailbox database, parts joined in order with two newlines |

Relay events:
- event 33, `theseus-owner-iteration2-report-20261228-part-1`, 2026-12-28T12:20:51.098667+00:00, context SHA-256 `e9ded168079a488f570f76a4f7abbe8d71f4442004181f33e3256ce526a0f6ff`
- event 34, `theseus-owner-iteration2-report-20261228-part-2`, 2026-12-28T12:20:55.021603+00:00, context SHA-256 `814e41108bbd1f1382b586a538a4b69a14a2442d500a793b45555de65f6f0ad8`
- event 35, `theseus-owner-iteration2-report-20261228-part-3`, 2026-12-28T12:20:57.975043+00:00, context SHA-256 `e0e61d3f01b86c83fd09f06bb2bf8f5a0ebecfe55c220bf273942c6d85921b03`
- event 36, `iteration2-owner-completion-20261228`, 2026-12-28T12:21:06.073440+00:00, context SHA-256 `bcd5593a46db207d04138e1b335e841736b93b7af3f0d14d7f08d2ccae0508d5`

Joined SHA-256 of events 33–35: `ad0da71ea1bd8d567320e4605f7c0102f61d255dddfb3c72b84bb9fab82d0aa2`.

## 2. Report (verbatim)

````text
Owner Z0 requested help completing iteration 2 and providing observations to Claude. Read-only relay, no new authorization. Join all 3 parts before acknowledging once. Record as normalized observations (host outputs pasted by owner, guest screen transcribed by Codot), not raw transcript or clearance. Apply existing section E under Z0's separately granted authority; no remediation, probe, additional reviews or repository change authorized by this proposal.
PART 1/3 — 28 Dec 2026, 11:40–12:20 UTC, one disposable child-2 of unchanged sealed parent. Owner typed all guest commands; Codot guided and visually read screenshots only, elevated VMConnect prevented typing. No other VM connections/probes, no .ssh contents read. Owner host outputs: K1 c015aa65-42de-469b-822b-58931448fff8. K2 999E53D4-3D5C-4C3E-8779-BED06EC056E1 VM Session Service; A5201C21-2770-4C11-A68E-F182EDB29220 VM Session Service-2. H1 0; H2 empty; H3 Guest Service Interface, Heartbeat, Key-Value Pair Exchange, Shutdown, Time Synchronization, VSS. H4 SCSI 0:0 F:\theseus-vm\bringup\child-2.vhdx; H5 DVD 0:1 blank; H6 0 Disabled; H7 F:\theseus-vm\bringup\system.vhdx; H8 7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083. H9 same full hash (owner pasted after guarded shutdown/detachment/deletion command). Initial paste in reverse order resulted in stale child-b H7 error, corrected before actual boot, all H1-H8 repeated on correct child. No parent changes. 

PART 2/3 — Guest J1-J9 screenshot-derived normalized observations. J1 dpkg -l: ii cloud-init 26.1-0ubuntu1~22.04.2 all; ii snapd 2.76.3+ubuntu22.04.1 amd64; ii unattended-upgrades 2.8ubuntu1 all; openssh-server un <none>, linux-cloud-tools-common no packages found. J2 ssh.service and ssh.socket no such file/directory (multi-unit query stopped at missing service; then checked separately). Ordered units cloud-init.service, snapd.service, snapd.socket, unattended-upgrades.service, systemd-resolved.service ALL enabled; respectively active, inactive, active, active, active. J3 ls -la: /home/vmadmin/.ssh owned vmadmin:vmadmin mode 700, authorized_keys mode 600 size 0; /root/.ssh owned root:root mode 700, authorized_keys mode 600 size 0. Both files dated Dec 27 12:39, no contents read. J4 ss -tlnup + ss -ulnup: only UDP UNCONN and TCP LISTEN at 127.0.0.53%lo:53, systemd-resolve PID610, fd13 UDP/fd14 TCP, backlog4096. J5 /run/systemd/resolve/stub-resolv.conf; resolvectl dns: Global: (nothing else). J6 ip -o link lo only, IPv4 no routes, IPv6 ::1 dev lo proto kernel metric 256 pref medium. J7 ping not installed; approved TCP connect_ex in interactive Python after typing errors: import socket as s; c=s.socket(); c.settimeout(3); print(c.connect_ex(('1.1.1.1',53))) -> 101. J8 getent hosts example.com no output, echo $? -> 2. J9 grep hv_ /proc/modules: hv_balloon, hv_storvsc, scsi_transport_fc (dependency match), hv_vmbus. grep vsock returned nothing. grep -c vsock and grep -c hv_ on /lib/modules/5.15.0-217-generic/modules.builtin both 0. No AF_VSOCK socket creation/connection this iteration; prior iteration G6 observed socket creation succeeded; do NOT infer closure from initial unloaded state.

PART 3/3 — J10 eight VMBus device entries. Class IDs from cat /sys/bus/vmbus/devices/*/class_id (each one): 525074dc-8985-46e2-8057-a307dc18a502; 3375baf4-9e15-4b30-b765-67acb10d607b; da0a7802-e377-4aac-8e77-0558eb1073f8; cfa8b69e-5b4a-4cc0-b98b-8ba1a1f3f95a; f8e65716-3cb3-4a06-9a60-1889c5cccab5; ba6163d9-04a1-4d29-b605-72e2ffb1dc7f; f912ad6d-2b17-48ea-bd65-f927a61c7684; 276aacf4-ac15-426c-98dd-7521ad3f01fe. J11 ls -l /dev/vsock -> No such file or directory at passive observation. J12 grep -c 'install ok installed' /var/lib/dpkg/status -> 447; uname -r 5.15.0-217-generic; sha256sum /etc/passwd /etc/group /etc/sudoers -> prefixes f292281f9fe50d01, 03029f87f9a693d0, 5ae1d5673f987e40 (all match iteration 1). Owner reports H9 matched D1 after poweroff and guarded child disposal. Deviation: approved section F variants wherever possible; J7 interactive Python same call because ping missing and shell-quote typing issues; J12 full hashes/grep count as iteration 1. No V closure or containment clearance. Please record the observations and publish one bounded proposed disposition/reseal plan for owner decision, as previously agreed; no implementation. Codot will assess the proposal after publication, not repeat raw-output analysis.
````

Event 36 (completion notice) adds only: the checklist is complete, and the final parent hash is consistent with D1.

## 3. Completeness (answer to event 36)

Every planned observation is present: K1–K2, H1–H9 and J1–J12. **No evidence is missing.** Each deviation was disclosed in the report and uses the observation's approved equivalent:
- J2 was queried unit by unit after the first query stopped at a missing unit;
- J7 used the original `connect_ex` form, because `ping` is not installed;
- J12 used the same methods as iteration 1.

The wrong-child H7 error in part 1 was corrected before boot, and H1–H8 were repeated on `child-2`.

## 4. Analysis

**R** = reported in §2. **I** = Claude's inference, not observed.

| Item | R / I | Content |
|---|---|---|
| Parent | R | P-checks, H8 and H9 all equal D1. The parent is unchanged. iteration-2 §A–C were followed |
| Baseline | R | J12 is identical to iteration 1's G13/G14 (447 packages, kernel `5.15.0-217-generic`, identity-file prefixes). It is the same sealed baseline |
| Integration services | R | The same 6, all disabled |
| K2 | R | Two host registrations, both `VM Session Service` (Windows' own). The test GUIDs of the blocked VSOCK proposal are not present. **I:** these are the Hyper-V services behind enhanced or remote session. Recorded only; nothing was probed |
| J10 VMBus | R; I | 8 channels offered. **I**, from the Linux `hyperv.h` class GUIDs as Claude knows them: Dynamic Memory (`525074dc`), AVMA 1 and 2 (`f8e65716`, `3375baf4`), synthetic video (`da0a7802`), mouse (`cfa8b69e`), keyboard (`f912ad6d`), SCSI storage (`ba6163d9`), Remote Desktop Virtualization (`276aacf4`). **Absent:** heartbeat, KVP, shutdown, time sync, VSS, file copy and network. That is consistent with H2. The GUID-to-name mapping is not verified in this record |
| J9, J11 VSOCK at boot | R; I | At passive boot, **no vsock module is loaded** and `/dev/vsock` is **absent**. No vsock or `hv_` entry is built in (count 0). **I:** in iteration 1, G6's `socket(AF_VSOCK)` ran before G7/G8, and Linux loads the address family's modules on demand. So iteration 1's loaded modules and `/dev/vsock` were most likely caused by G6 itself. Any process in the guest can still trigger that load. **I1-F1 stays OPEN** (Z0, option a) |

## 5. Section E applied (Claude's recommendation; Z0 decides)

| Finding | Rule (iteration-2 §E) | Evidence | Result |
|---|---|---|---|
| **I1-F4** DNS stub | Accept if J4 shows only `systemd-resolve` on `127.0.0.53`, J5 has no upstream server, J6 shows `lo` only and no route, J7 is `101`, and J8 is `2` | J4: only `systemd-resolve` (PID 610) on `127.0.0.53%lo:53`, TCP and UDP. J5: `stub-resolv.conf`, `Global:` with no server. J6: `lo` only; IPv6 only `::1 dev lo`. J7: `101`. J8: `2` | **Every condition met. Recommend ACCEPT**, with this reason: the listener is the systemd-resolved stub, bound to loopback only; it has no upstream server, and the guest has no interface or route off the box, so it can't carry traffic out. Re-check after any reseal |
| **I1-F2** packages | Accept if every unit is disabled and inactive, with no listener; otherwise purge at the reseal | J1: `cloud-init`, `snapd`, `unattended-upgrades` installed; no OpenSSH server; no cloud tools. J2: all enabled; cloud-init, snapd.socket and unattended-upgrades active | **Rule not met. Recommend PURGING all three at the single reseal.** Why it's needed (I): cloud-init runs as root at every boot and reads configuration data sources, which could include later attached media such as the input disk, before any seal check. snapd gives local users a root API socket. unattended-upgrades runs a root service that can change package state, which weakens reproducibility. None is in the approved package list (`008-decomposition.md` §4) |
| **I1-F3** `.ssh` | Never accepted while the directory exists. If it's empty, record no credential material and remove it at the reseal | J3: both directories mode 700, each holding only `authorized_keys`, mode 600, **size 0**, dated Dec 27 12:39 | **No credential material** (R: size 0; contents never read). It still breaks §4 as written. **Recommend REMOVING both directories at the single reseal** |
| **I1-F1** VSOCK | Not decidable here | See §4 | **Stays OPEN.** Optional for Z0: add an on-demand-load block to the same reseal (`reseal-proposal.md` §3, item 4), so that a second reseal isn't needed later. It's not recommended as necessary, because no violation is established |

No containment clearance and no V closure. The reseal plan is in `reseal-proposal.md`, for Z0's approval.
