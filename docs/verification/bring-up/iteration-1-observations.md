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
