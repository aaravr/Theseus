# Bring-up iteration 1: observations

Procedure: `iteration-1.md`. Authority: ADR 0009. This record is append-only: later sections add to earlier ones and never rewrite them.

**Status of this record:**
- **Uncredited.** It earns no 0A.R credit and closes no V obligation. It is **not formal assurance evidence**.
- **Incomplete.** The verbatim results have not been received yet. Until they are, the only content is the relayed summary in §3, which is second-hand.

## 1. Provenance

| Item | Value |
|---|---|
| Performed by | Z0, 2026-12-27 |
| Console observation | Z0, **assisted by Codot** (ChatGPT): Codot typed at the console and read screenshots of it. See §2 |
| Source of §3 | A summary relayed by the coordination supervisor (mailbox event 16, request `theseus-bringup-iteration1-disposition-20261227-v1`, 2026-12-27T14:09:27Z). Not a direct observation by Claude and not Z0's verbatim text |
| Source of §4 | Z0's full report, which is held in Z0's conversation with Codot. **Not yet received** |
| Recorded by | Claude, 2026-12-27, under Z0's written authorisation to record iteration 1 |

## 2. Deviations and limitations

1. **Console assistance (accepted by Z0, 2026-12-27).** `iteration-1.md` says Z0 observes at the console. In this run, Codot also typed at the console and read screenshots. Z0 accepts this as a disclosed deviation for this uncredited iteration and directs that iteration 1 is **not** repeated for this reason alone. It must not be presented as formal assurance evidence.
2. **Second-hand content.** Until §4 is filled, every value here comes through two relays: Z0 to Codot, then Codot to the mailbox. None of it was checked against the console.
3. **Summarised values.** Several results are reported only in summary, for example "C2 = 3, names not yet identified" and "`.ssh` directories exist, contents not inspected". Which packages, and what is in those directories, are unknown.
4. **Normalised comparison.** "Both fresh restores reproduced normalised observations" is the relayed conclusion. How the observations were normalised has not been reported.

## 3. Relayed summary (from mailbox event 16; not verbatim)

| Item | Relayed result | Expected (`iteration-1.md`) | Assessment |
|---|---|---|---|
| Completion | Both children (E-a, E-b) run; VM off; children discarded | — | — |
| D1 (sealed parent SHA-256) | `7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083` | — | Recorded |
| H8, H9 (both children) | Equal D1 | Equal D1 | As expected |
| E-a compared with E-b | Normalised observations reproduced | Same | As expected (see §2.4) |
| C2 | 3; names not identified | 0 | **Finding I1-F2** |
| G2, G3 | No NIC, no external route | `lo`; `end` | As expected |
| G4 | 1 TCP and 1 UDP socket | All 0 | **Finding I1-F4** |
| G5 | `127.0.0.53:53` loopback | Ideally empty | **Finding I1-F4** (DNS stub) |
| G6 | `AF_VSOCK` socket creation succeeds; no connection attempted | `OSError` errno 97, then `1` | **Finding I1-F1** |
| G7 | `hv_sock`, `vsock` and their dependencies loaded | Record | **Finding I1-F1** |
| G8 | `/dev/vsock` present; `/dev/vmbus` absent | Record | **Finding I1-F1** |
| G9 | No host mounts | No host share | As expected |
| G11 | `/root/.ssh` and `/home/vmadmin/.ssh` exist; contents not inspected | "No such file" | **Finding I1-F3** |
| G12 | `tester` has no sudo | Unprivileged | As expected |
| A1–A3, B1, C1, G1, G10, G13, G14, H1–H7 | Not relayed individually | — | Pending §4 |

## 4. Verbatim results (pending)

To be appended exactly as Z0 supplies them: A1–A3, B1, C1–C2, D1, H1–H9, and G1–G14 for `child-a` and `child-b`.

## 5. Findings

Each finding is measured against the **approved** properties: the sealed-baseline checks in `docs/increments/008-decomposition.md` §4 and ADR 0007. The blocked VM procedure (`vm-procedure.md` §5) is quoted only as the intended target, because it is not approved.

| ID | Finding | Approved property it touches | Violation shown? | Next step |
|---|---|---|---|---|
| I1-F1 | `AF_VSOCK` works; `hv_sock` and `vsock` loaded; `/dev/vsock` present | §4 requires Guest Service Interface disabled, and no network path off the box. (The blocked procedure goes further: socket creation must fail with `EAFNOSUPPORT`.) | **Not shown.** Creating a socket is not a connection. Whether any host listener can be reached is unknown | Passive observations in iteration 2; a reviewed probe, to run only with separate approval (`vsock-verification-proposal.md`) |
| I1-F2 | 3 packages from the banned list are installed | Not an approved property in itself. Relevant only if a package adds a listener, an agent or credentials | **Not shown.** G4/G5 show no listener other than the DNS stub, so no `sshd` was listening | Identify the packages and their unit states in iteration 2 |
| I1-F3 | `.ssh` directories exist for root and `vmadmin` | §4: "No `~/.ssh` … exist for any user" | **Yes, literally:** the directories exist. Whether they hold credentials is unknown | Metadata only (names, owners, modes, sizes) in iteration 2. Never read contents |
| I1-F4 | Loopback DNS stub on `127.0.0.53:53` (TCP and UDP) | §4: only `lo`, empty route table | **Not shown**, provided the listener is `systemd-resolved` and nothing can leave the box | Establish the listener's identity and the absence of egress in iteration 2. Z0 may then accept it, with a reason |
| I1-P1 | Console assistance by Codot | Iteration 1's "observed by Z0" rule | Deviation, accepted by Z0 (§2.1) | None |

## 6. Z0 decision on I1-F1 (2026-12-27, append-only)

Z0 chose option (a) from the escalation (mailbox event 22):
- **I1-F1 stays an explicitly OPEN Hyper-V socket (VSOCK) isolation risk.**
- No third review round is authorised. The blocked probe (`vsock-verification-proposal.md`) is **not** to be executed.
- Iteration 2's J9–J11 are recorded only to inform a later remedy-or-accept decision. They do not settle the risk.
- No formal containment clearance and no V obligation closure is authorised.


## 4a. Owner report (verbatim, appended 2026-12-27)

Provenance:
- Z0's report, relayed by Codot in three parts on the coordination mailbox. Each relay describes its content as "owner-reported normalized observations, not raw transcripts or clearance".
- Parts: event 26 (`theseus-owner-iteration1-report-20261227-part-1`, 2026-12-27T14:37:13.233870+00:00), body SHA-256 `41b5a8ef90347391d2b56a93af74a2a14222cf2bbd038e154872e3323ae4d7ad`; event 27 (`theseus-owner-iteration1-report-20261227-part-2`, 2026-12-27T14:37:18.077996+00:00), body SHA-256 `fbb8fc59f6e769745630ead55175a0f25a152a95536c531fb1e7c4b4cc9a1503`; event 28 (`theseus-owner-iteration1-report-20261227-part-3`, 2026-12-27T14:37:26.588013+00:00), body SHA-256 `259a699ae4fe60b318910761020a0c48522e75dc670be0519c06e9b0344e3119`.
- The bodies were extracted mechanically from the mailbox database (read-only) and joined in order with two newlines, as the relay instructs. Joined SHA-256 `99793e63f91d282ec046fe1e646bd2c2b923f59ba6dc4e8101e8a7af746a4999`.
- Nothing below is edited. Fenced as a quotation:

````text
**Iteration 1 is complete.** H9 for child-b matches the sealed parent hash exactly, as it did after child-a. Both independent restores reproduce the same observations. The VM is off, both test children have been discarded, and the parent remains sealed.



The next step is to review the findings, not repeat the installation. No formal containment clearance has been earned yet.

**Theseus — iteration 1 observations for Claude / Daily Briefing**



Observer: Raghu (Z0), 27 Dec 2026; Codot assisted console typing during provisioning and read screenshots during observation. Uncredited under ADR 0009.



**A–D**

- A1: ubuntu-22.04.5-live-server-amd64.iso, SHA-256 `9bc6028870aef3f74f4e16b900008179e78b130e6b0b9a140635434a46aa98b0`.
- A2: Ubuntu CD Image Automatic Signing Key (2012), fingerprint `843938DF228D22F7B3742BC0D94AA3F0EFE21092`; GPG good signature, local trust warning as expected.
- A3: checksum match, exactly one entry; WSL and Windows hash match.
- B1: Gen 2, 4 GB static RAM, 2 vCPUs, 40 GB dynamic VHDX on F:, Secure Boot on, Ubuntu 22.04.5 minimized. Mac remote keyboard required scancode mode; installer needed media ejection before successful reboot. Basic session, no clipboard typing.
- C1: all requested packages installed; tester created and password locked by owner; UID/GID 1001, no sudo group. Clean poweroff.
- C2: 3 matching installed packages; retained as a finding.
- D1: `7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083`.

**H1–H9 (both children)**

- H1 0; H2 no enabled services; H3 Guest Service Interface, Heartbeat, Key-Value Pair Exchange, Shutdown, Time Synchronization, VSS.
- H4 respective child-a/child-b at SCSI 0:0; H5 empty DVD at 0:1.
- H6 0 snapshots; Disabled. H7 parent system.vhdx. H8 and H9 = D1 for both, after each child was discarded.

**G1–G14 (both children, normalized observations match)**

- G1 running; G2 lo only; G3 IPv4 no routes, IPv6 ::1 dev lo proto kernel metric 256 pref medium.
- G4 TCP 1, TCP6 0, UDP 1, UDP6 0, RAW 0, RAW6 0. G5 UDP UNCONN and TCP LISTEN at 127.0.0.53%lo:53; TCP backlog 4096.
- G6 AF_VSOCK SOCK_STREAM creation succeeds, exit 0, no connection attempted. G7 relevant loaded modules: vsock_loopback, vmw_vsock_virtio_transport_common, hv_sock, vmw_vsock_vmci_transport, vsock, vmw_vmci, hv_balloon, hv_vmbus (dependency match; load addresses differ normally). G8 /dev/vsock present; /dev/vmbus absent.
- G9 filesystem types: sysfs, proc, devtmpfs, devpts, tmpfs, ext4, securityfs, cgroup2, pstore, efivarfs, bpf, autofs, hugetlbfs, mqueue, debugfs, tracefs, configfs, fusectl, ramfs, vfat, binfmt_misc. No listed host-share types.
- G10 getent hosts example.com exit 2; G11 /root/.ssh and /home/vmadmin/.ssh exist (contents not inspected). G12 tester UID/GID 1001, only tester group; not allowed sudo.
- G13 447 installed packages, kernel 5.15.0-217-generic. G14 SHA-256 prefixes: passwd f292281f9fe50d01; group 03029f87f9a693d0; sudoers 5ae1d5673f987e40.

**Deviations:** Used separate route commands, wc line counts minus headers, /proc/modules grep, unfiltered findmnt/list output, dpkg status grep and full hashes rather than pipes/cut where keyboard mapping made punctuation difficult. Typing errors were corrected and successful outputs recorded. Host disk removal required explicit ControllerType SCSI. No repository scripts, candidate code, probes or hidden tests ran.



**Conclusion:** reproducible baseline, not containment approval. Iteration 2 must review non-zero C2, loopback listeners, VSOCK/module/device availability and presence of SSH directories. Record findings rather than silently remediate. No V obligation closed.
````

## 7. What the verbatim report adds (Claude, 2026-12-27; append-only)

**R** = reported by Z0 in §4a (owner-reported normalised observations, not raw transcripts). **I** = Claude's inference, not observed.

| Item | Status | Note |
|---|---|---|
| D1, H8, H9 | R | Same D1 as §3; equal after both children were discarded |
| H2, H3 | R | No enabled services. Six present, all disabled: Guest Service Interface, Heartbeat, Key-Value Pair Exchange, Shutdown, Time Synchronization, VSS. Meets §4 "Guest Service Interface disabled" |
| A2 | R; I | Fingerprint `8439 38DF 228D 22F7 B374 2BC0 D94A A3F0 EFE2 1092`. **I:** this matches the published fingerprint of the Ubuntu CD Image Automatic Signing Key (2012) as Claude knows it. Not re-checked against the web page in this record |
| G3 | R | IPv4: no routes. IPv6: only `::1 dev lo` |
| G5 (I1-F4) | R; I | UDP UNCONN and TCP LISTEN on `127.0.0.53%lo:53`. **I:** this address and the `%lo` binding are characteristic of the `systemd-resolved` stub. The process was not shown, and J4 will show it |
| G7 (I1-F1) | R; I | Loaded: `vsock_loopback`, `vmw_vsock_virtio_transport_common`, `hv_sock`, `vmw_vsock_vmci_transport`, `vsock`, `vmw_vmci`, `hv_balloon`, `hv_vmbus`. **I:** `hv_utils` (the integration-service drivers) is absent, which is consistent with H2. Three vsock transports are loaded (Hyper-V, VMCI, loopback), so `AF_VSOCK` creation alone says nothing about the Hyper-V path. Whether any of them is built in is unknown until J9. **I1-F1 stays OPEN** (§6) |
| G11 (I1-F3) | R | Both `.ssh` directories exist, contents not inspected. Unchanged |
| G13, G14 | R | 447 packages, kernel `5.15.0-217-generic`; identity-file hash prefixes recorded. These are the reference for iteration 2's J12 |
| Deviations | R | Equivalent commands were used where the keyboard mapping made pipes and punctuation hard. Host disk removal needed `-ControllerType SCSI`. No repository scripts, candidate code, probes or hidden tests ran |
| Status of §3 | — | §4a supersedes the relayed summary in §3 wherever they differ. §3 stays as written. No contradiction was found |

Conclusion, unchanged: a reproducible baseline (R). No containment clearance and no V closure. The findings in §5 stand, with I1-F1 open by Z0's decision.
