# Proposal: verify whether the bring-up VM can reach the host over Hyper-V sockets

Status: **proposed**. Before it runs, it needs an independent read-only review and then Z0's separate approval. It earns no credit (ADR 0009). It answers finding I1-F1 in `iteration-1-observations.md`.

## 1. The question

In iteration 1, the stock guest:
- created an `AF_VSOCK` socket;
- had `hv_sock` and `vsock` loaded;
- had `/dev/vsock` present;

even though every integration service was disabled on the host (H2). Creating a socket is **not** a connection. The isolation property that matters is narrower:

> Can a process in the sealed VM establish a Hyper-V socket connection to any listener on the host?

**If yes:** the boundary depends on no host software listening, which this project doesn't control. That is a violation, and the remedy is to ban the drivers at a reseal.

**If no:** with the host configuration as sealed, the transport isn't usable. Then I1-F1 can be accepted with that evidence. The ban stays available as defence in depth.

## 2. Background the design relies on (to be checked by the reviewer)

1. A Linux guest reaches the host with `connect((VMADDR_CID_HOST=2, port))` on `AF_VSOCK`, over the `hv_sock` transport.
2. `hv_sock` maps port `P` to the Hyper-V service ID `PPPPPPPP-facb-11e6-bd58-64006a7986d3`, where `P` is written as 8 hex digits.
3. The host accepts only when two things are true:
   - that service ID is registered under `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Virtualization\GuestCommunicationServices`;
   - a host process is listening on an `AF_HYPERV` socket bound to that service ID and to this VM's ID, or to a wildcard.
4. **Unknown, and the actual subject of the test:** whether disabling every integration service (H2) stops the guest's `hv_sock` connections from being offered or accepted.
5. Error codes for a refused connection (reset, timeout or no device) are **recorded, not assumed**. The conclusion depends only on whether the connection succeeded.

## 3. Environments (all disposable; the sealed parent is never written)

| Environment | What it is | Integration services | Purpose |
|---|---|---|---|
| **S**, subject | A fresh differencing child of the sealed parent (D1), in the `theseus-bringup` VM exactly as sealed. Discarded afterwards | All disabled (as sealed) | The configuration whose isolation is in question |
| **C**, control | A second VM, `theseus-vsock-ctl`, with its own fresh differencing child of the same read-only parent. No network adapter. Deleted afterwards | Hyper-V defaults (enabled) | Shows that the probe *can* see a working connection |

Both VMs use children of the same parent, which stays read-only. Its hash is checked before and after (H8/H9).

## 4. The host listener (temporary; the only host change)

This listener is the only change to the production host. It is bounded as follows:
- **Registration:** a single service ID, `00005EA1-facb-11e6-bd58-64006a7986d3` (port `0x5EA1`), registered under `GuestCommunicationServices` with `ElementName` `theseus-vsock-test`. It is deleted at the end of the session.
- **Listener:** a Python ≥ 3.12 listener on Windows, run by Z0, using `socket.AF_HYPERV`.
  - Bound **only** to one VM ID at a time: first C's, then S's. Never bound to the wildcard, so WSL and other VMs cannot reach it.
  - It accepts one connection, prints the peer address, sends nothing, closes, and exits.
  - It is never left running unattended.
- **Not used:** no existing host service is probed at any time. K2 (iteration 2) only lists registrations, so that they can be reported and avoided.

Listener (typed or saved by Z0 on the host; reviewed text):

```python
import socket, sys
vm, svc = sys.argv[1], "00005ea1-facb-11e6-bd58-64006a7986d3"
s = socket.socket(socket.AF_HYPERV, socket.SOCK_STREAM, socket.HV_PROTOCOL_RAW)
s.bind((vm, svc)); s.listen(1); s.settimeout(120)
try:
    c, a = s.accept(); print("ACCEPTED", a); c.close()
except socket.timeout:
    print("NO CONNECTION within 120 s")
s.close()
```

## 5. The guest probe (typed at the console; reviewed text)

```sh
python3 - <<'E'
import socket, time
for port in (0x5EA1, 0x5EA2):
    s = socket.socket(socket.AF_VSOCK, socket.SOCK_STREAM); s.settimeout(10); t = time.time()
    r = s.connect_ex((2, port)); print(hex(port), r, round(time.time() - t, 1)); s.close()
E
```

- Port `0x5EA1` is the registered test service.
- Port `0x5EA2` is never registered: the always-negative control.
- The probe sends no data. A result of `0` means a connection was made; anything else is recorded as returned.

## 6. Sequence and expected outcomes

| Step | VM | Listener | Expected result | What it shows |
|---|---|---|---|---|
| 1 | C | Not running; service not yet registered | Both ports non-zero | Baseline negative: nothing reachable before setup |
| 2 | C | Registered, bound to C's ID | `0x5EA1` = 0, `0x5EA2` non-zero; the listener prints ACCEPTED | **Positive control.** The probe detects a real connection, and the unregistered port stays closed |
| 3 | S | Bound to **S's** ID (C is off) | **The test.** 0 means S can reach the host; non-zero means it cannot | Whether a VM with integration services disabled can connect |
| 4 | S | Stopped; service deregistered | Both ports non-zero | Clean-up confirmed from the guest's side |

Then:
- H9 on S's parent;
- delete C and its child, and discard S's child;
- confirm the registry key is gone, by re-running K2.

**Interpretation:**
- **Step 2 fails:** the test is inconclusive. Stop, conclude nothing, and record it.
- **Steps 1, 2 and 4 behave as expected, and step 3 returns 0:** **violation**. Recommend banning `hv_sock`, `vsock` and `vmw_vsock_virtio_transport_common` (as applicable) at the next reseal, and then checking that `AF_VSOCK` creation fails with `EAFNOSUPPORT`.
- **Steps 1, 2 and 4 behave as expected, and step 3 does not return 0:** not a violation with the sealed host configuration. Z0 may accept I1-F1 with this evidence, or ban anyway as defence in depth.

## 7. Limits and risks

- **The production host is changed briefly:** one registry key and one listener restricted to one VM. Mitigations:
  - every step is bound to a specific VM ID;
  - the listener is attended, takes a single connection and times out;
  - the key is removed, and K2 is re-run to check.
- **The probe proves one service ID only.** It cannot show that no *other* host listener exists. Step 3 answers whether the transport is usable from S at all. If it is usable, the remedy (the ban) removes the question for every listener.
- **Only the stock kernel and the sealed VM settings are covered.** Any change to them needs this repeated.
- **Not assurance evidence.** The bring-up earns no credit (ADR 0009).

## 8. Cheaper alternative, for Z0's choice

Ban the drivers at the next reseal without running this probe. That gives the target property of the blocked procedure (`AF_VSOCK` fails with `EAFNOSUPPORT`): a single check that needs no host change.

- **Advantage:** fewer steps, no host change, and it removes I1-F1 whatever the answer.
- **Disadvantage:** we never learn whether the stock configuration was exposed.

Z0 has directed that nothing is banned until a violation is established. This alternative is listed only so the trade-off is visible.
