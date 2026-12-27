# Proposal: can a guest reach the host over Hyper-V sockets? (revision 2)

Status: **blocked at the review limit** (round 2: CHANGES, 3 blocking: B6 the stop rule, B7 registry ownership, B8 ownership of what clean-up removes; `docs/reviews/vsock-proposal-round2-codex.md`). Not revised further. Escalated to Z0. The text below is kept unchanged as the record.

Earlier status: **proposed**, revision 2.
- It answers Codex's round-1 review (`docs/reviews/vsock-proposal-codex.md`, CHANGES). This is round 2 of 2.
- Execution needs an independent GO **and** Z0's separate approval. Neither the review nor this document authorises execution, a reseal, a driver change or closing I1-F1.
- Bounds (ADR 0009) still apply: it earns no credit; it runs within the bring-up's limit of 5 iterations or 7 days from 2026-12-26; no repository code, candidate, runner, hidden tests or credentials enter any VM.
- It answers finding I1-F1 in `iteration-1-observations.md`.

## 1. What this can and cannot establish (round 1, B1)

Socket creation (I1-F1) is not a connection, and a failed connection is not isolation. This experiment has three possible outcomes:

| Outcome | Condition | What it means |
|---|---|---|
| **Connectivity demonstrated** | In the trial configuration, the guest connects to the test listener, and the host records the matching acceptance | A guest-to-host Hyper-V socket path exists with integration services disabled. **Escalate to Z0.** Evidence is preserved even if a later clean-up check fails |
| **Connectivity not observed** | Both positive controls pass, and the trial fails to connect to that one listener under the recorded conditions | That one listener could not be reached under those conditions. **The wider isolation question stays unresolved.** I1-F1 is **not** accepted on this result alone |
| **Inconclusive** | A control fails, setup can't be verified, there's an unexpected connection (§6), or host and guest disagree | Nothing is concluded. Stop, clean up, record |

What Z0 does with each outcome (for example, accepting a residual risk or choosing a remedy) is a separate decision (§8).

## 2. Background (checked by Codex in round 1)

1. A Linux guest connects with `AF_VSOCK`/`SOCK_STREAM` to CID 2, over `hv_sock`.
2. Port `P` maps to the service ID `PPPPPPPP-facb-11e6-bd58-64006a7986d3`:
   - `0x5EA1` gives `00005ea1-facb-11e6-bd58-64006a7986d3` (the test service);
   - `0x5EA2` gives `00005ea2-…` (the negative control, never registered).
3. The host needs the service ID registered under `GuestCommunicationServices` (this registration is **host-wide**), and an `AF_HYPERV` listener bound to `(VMId, service ID)`.
4. Guest Service Interface and the Hyper-V socket transport are distinct mechanisms. Disabling integration services is **not** assumed to disable `hv_sock`.

## 3. Environment (round 1, B2, S2, B5)

**One disposable test VM, `theseus-vsock-test`, one VM ID throughout.** It is matched to `theseus-bringup` in every respect:
- Generation 2;
- the same Secure Boot template;
- 4 GB static memory and 2 vCPUs;
- no network adapter;
- checkpoints disabled, with zero checkpoints;
- a basic console session.

It uses a **fresh differencing child** of the sealed parent for each boot. The sealed `theseus-bringup` VM itself is not used or changed.

| Boot | Integration services | Role |
|---|---|---|
| P1 | **All enabled.** The complete list is recorded (H3/H2) | Positive control before the trial |
| T | **All disabled**, as sealed (H2 prints nothing) | The trial |
| P2 | All enabled, the same list as P1 | Positive control after the trial |

Only the integration-service set differs between boots. No conclusion is drawn about which individual service accounts for any difference (round 1, S2).

**Parent safeguards** (round 1, B5):
- **Before anything:** D1 is the authoritative value. The parent is read-only (`IsReadOnly` True), and H8 equals D1.
- **For each boot, before starting:**
  - no NIC (H1);
  - checkpoints disabled, 0 checkpoints (H6);
  - the only system disk is that boot's fresh child (H4);
  - the child's parent is the sealed parent (H7);
  - no installation media (H5);
  - the integration-service set recorded (H2, H3).
- **Never:** attach the parent directly, clear its read-only attribute, merge a child or create a checkpoint.

## 4. Temporary host resources (round 1, N2, B3)

| Resource | Scope | Removed by |
|---|---|---|
| `theseus-vsock-test` VM, its configuration and three child disks | Disposable VM resources, under `F:\theseus-vm\vsock-test` | Clean-up steps C3–C5 |
| Registry subkey `{00005ea1-facb-11e6-bd58-64006a7986d3}` under `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Virtualization\GuestCommunicationServices`, `ElementName` `theseus-vsock-test` | **Host-wide.** Any VM on this host could address this service ID while the key exists. Only a listener makes it answer, and the listener binds to one VM ID | C2 |
| The `AF_HYPERV` listening socket | Bound to the test VM's ID only; attended; one connection; times out | C1 |

**This is a change to the production host.** Z0 decides whether the host-wide registration is acceptable. If it isn't, the alternatives are a disposable Hyper-V host, or deferring the experiment.

**Pre-run inventory and collision rules.** Run in elevated PowerShell (64-bit, the native registry view):

```powershell
$root='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Virtualization\GuestCommunicationServices'
'{00005ea1-facb-11e6-bd58-64006a7986d3}','{00005ea2-facb-11e6-bd58-64006a7986d3}' | ForEach-Object { "$_ $(Test-Path "$root\$_")" }   # R0: both False
```

- **Abort** if either ID shows `True`, if the command fails, or if who owns a key is uncertain.
- Then create the test key only with `New-Item "$root\{00005ea1-facb-11e6-bd58-64006a7986d3}"`, with no `-Force`, so the command fails if the key exists. Then set `ElementName`.
- Record that this session created it. Never overwrite or remove a key this session didn't create.
- The negative ID stays absent throughout. Re-check it in C2.

**Interpreter check before registering anything:** `py -3.12 -c "import socket;print(socket.AF_HYPERV, socket.HV_PROTOCOL_RAW)"`. Abort if it fails.

## 5. Procedure for each boot (P1, T, P2) (round 1, B2, S1, S3)

1. Create the fresh child, attach it, and record H1, H2, H3, H4, H5, H6 and H7. Start the VM, open the basic console, log in as `vmadmin` and run `sudo -i`.
2. Record `$id=(Get-VM -Name theseus-vsock-test).VMId.Guid` and `(Get-VM -Name theseus-vsock-test).State`. The state must be `Running`, and exactly one VM must have that name.
3. Start the listener with `$id`. Wait for its `READY` line, which shows the bound address.
4. In the guest, run the probe. Record its whole output.
5. Record the listener's output: `ACCEPTED` and the peer, or `NO CONNECTION`. Reconcile the peer with `$id`.
6. Power off, detach the child, discard it, and move on to the next boot. A listener that is still running is stopped first (C1).

**Listener** (host, Python ≥ 3.12, attended):

```python
import socket, sys, uuid
vm = str(uuid.UUID(sys.argv[1])); svc = "00005ea1-facb-11e6-bd58-64006a7986d3"
special = {"00000000-0000-0000-0000-000000000000", "ffffffff-ffff-ffff-ffff-ffffffffffff",
           "90db8b89-0d35-4f79-8ce9-49ea0ac8b7cd", "e0e16197-dd56-4a10-9195-5ee7a155a838",
           "a42e7cda-d03f-480c-9cc2-a4de20abb878", "36bd0c5c-7276-4223-88ba-7d03b654c568"}
if vm in special: sys.exit("refused: wildcard or special VM ID")
s = socket.socket(socket.AF_HYPERV, socket.SOCK_STREAM, socket.HV_PROTOCOL_RAW)
try:
    s.bind((vm, svc)); s.listen(1); print("READY", vm, svc, flush=True); s.settimeout(180)
    c, a = s.accept(); print("ACCEPTED", a, flush=True); c.close()
except socket.timeout:
    print("NO CONNECTION within 180 s", flush=True)
finally:
    s.close(); print("CLOSED", flush=True)
```

**Probe** (guest console; negative port first, so that an unexpected success can't use up the listener):

```sh
python3 - <<'E'
import socket, time, errno
for port in (0x5EA2, 0x5EA1):
    t = time.monotonic(); s = None
    try:
        s = socket.socket(socket.AF_VSOCK, socket.SOCK_STREAM); s.settimeout(60)
        r = s.connect_ex((2, port))
        print(hex(port), r, "OK" if r == 0 else errno.errorcode.get(r, "?"), round(time.monotonic() - t, 1))
    except Exception as e:
        print(hex(port), "EXC", type(e).__name__, e, round(time.monotonic() - t, 1))
    finally:
        if s: s.close()
E
```

**Timeouts** (round 1, S1):
- A result of `EAGAIN`, `EWOULDBLOCK` or `ETIMEDOUT` after about 60 s is an *observation limit*, not a refusal.
- That attempt is repeated **once**, with a freshly started listener confirmed `READY`.
- A second timeout is recorded as such. In P1 or P2, it makes the run **inconclusive**.

## 6. Expected results and unexpected-outcome rules (round 1, S3)

| Boot | `0x5EA2` (never registered) | `0x5EA1` (test) | Listener |
|---|---|---|---|
| P1 | Non-zero | 0 | ACCEPTED, peer = `$id` |
| T | Non-zero | **Observed value** | ACCEPTED (connectivity demonstrated) or NO CONNECTION (not observed) |
| P2 | Non-zero | 0 | ACCEPTED, peer = `$id` |

**Stop probing at once, preserve the observation, and go to clean-up** if any of these happens:
- a success on `0x5EA2`;
- guest and host disagree (the guest gets 0 with no ACCEPTED, or ACCEPTED with a non-zero guest result);
- the peer doesn't match `$id`;
- the VM ID changes between boots;
- any parent safeguard fails.

The outcome is then **inconclusive**, except that a trial success on `0x5EA1` with matching host evidence is still recorded as **connectivity demonstrated**.

## 7. Clean-up: unconditional (round 1, B4)

Clean-up applies after completion, abort, exception or interruption, including a lost host session, which is resumed by running these steps from the top. Each step is attended and recorded. A failure is recorded separately, and nothing further is attempted until Z0 resolves it.

| # | Step | Check |
|---|---|---|
| C1 | Stop any listener: close its window, then confirm no `python` process with the listener's arguments is left | `Get-Process` shows none |
| C2 | Remove **only** the key this session created | R0 shows both `False` again |
| C3 | Power off `theseus-vsock-test`; detach any child | `(Get-VM ...).State` is `Off`; no hard disk attached |
| C4 | `Remove-VM theseus-vsock-test -Force`; delete its folder and children | `Get-VM` doesn't list it; the folder is gone |
| C5 | Parent integrity | `IsReadOnly` is True, H9 = D1 |

## 8. Disposition: Z0's separate decisions (round 1, S4)

- **Connectivity demonstrated:** report it to Z0 as a violation of the intended boundary. The remedy (which drivers to ban, a reseal, and how to check a stronger socket-family prohibition) is a separate decision with its own verification. A module ban does not by itself guarantee `EAFNOSUPPORT`, for example if a transport is built in. Iteration 2's J9 records whether it is.
- **Not observed:** the isolation question stays open. Z0 may accept the residual risk, with this evidence and the passive observations, for the uncredited bring-up, or choose a remedy.
- **Inconclusive:** no conclusion. Z0 decides whether to repeat it within the bring-up bound.
