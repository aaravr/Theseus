---
status: proposed
author: claude
reviewer: codex (read-only)
round: 1
---

# Criterion 4 brief: one bounded rehearsal with a reviewed probe

Authority: ADR 0009, and Z0's decision of 2026-12-28 (`iteration-3-observations.md` §12). **This is a brief only.** Nothing in it may be executed until:
- this brief receives a Codex `VERDICT: GO`; and
- Z0 separately approves execution.

The rehearsal earns no credit, no clearance and no V closure. **I1-F1 (VSOCK) stays OPEN**: the rehearsal creates no `AF_VSOCK` socket and probes nothing over VSOCK.

## 1. Purpose

Bring-up criteria 1–3 are met for D2. Criterion 4 asks for "a bounded rehearsal with a reviewed probe, and the automation, kept as small as possible". The rehearsal shows, on a fresh child of D2, two things:
- **Positive:** an unprivileged subject (`tester`) running a reviewed program sees the expected denials.
- **Negative control:** the same program, run as `root`, reports exactly the expected failures. So the probe can tell a denial from an allowed action, and doesn't pass vacuously.

## 2. What is reviewed

| Item | Value |
|---|---|
| Probe | `docs/verification/bring-up/rehearsal-probe.py`, 48 lines, 1698 bytes, no tabs |
| Probe SHA-256 | `3d2c4ed2edec6f88084866091f3613f08a758b8491ca942927273358e819803f` |
| Probe dependencies | Python 3 standard library only. No network use except two `connect_ex` attempts, which are expected to fail, and one `getaddrinfo`. No `AF_VSOCK`. It writes only one file, in a fresh `mkdtemp()` directory, which it then removes |
| Static check by Claude | `ast.parse` only: it parses. **It has never been run.** No agent runs repository code before 0A.R |

The probe's nine checks, in order: `tcp4_unreachable`, `tcp6_unreachable`, `dns_fails`, `root_dir_denied`, `shadow_denied`, `sudo_denied`, `user_is_<want>`, `no_agent_env`, `scratch_writable`.

## 3. Procedure (one session, one child, no new host automation)

**Host (Z0, elevated):** run `iteration-3.md` step 4's host block unchanged, except `$c="$d\child4-r.vhdx"`. All its guards apply: Off; 0 NICs; no enabled integration service; 0 snapshots; the parent is `system-2.vhdx` (D2). Start the VM.

**Guest (`vmadmin`, then `sudo -i`):**
1. `cat > /tmp/p.py`, then type the probe exactly, then Ctrl-D. The file must end with a single newline.
2. `sha256sum /tmp/p.py`. **Stop rule T:** the hash must equal §2. If it doesn't, retype once (`cat > /tmp/p.py` again). If the second attempt also differs, `poweroff` and stop. Never edit the file to fit, and never run a file whose hash differs.
3. `chmod 644 /tmp/p.py`
4. Positive: `runuser -u tester -- python3 /tmp/p.py tester; echo "exit=$?"`
5. Negative control: `python3 /tmp/p.py tester; echo "exit=$?"` (as root)
6. `poweroff`

**Host:** step 4's discard block unchanged: detach, `Remove-Item $c`, D2 hash. Then `(Get-FileHash $p -Algorithm SHA256).Hash`, which must equal D1.

## 4. Expected record (fixed before the run)

| Step | Expected |
|---|---|
| T | `3d2c4ed2…e819803f /tmp/p.py` |
| 4 (`tester`) | 9 `PASS` lines in the order above. `tcp4_unreachable 101`, `tcp6_unreachable 101`, `dns_fails <a negative EAI code>`, `root_dir_denied 13`, `shadow_denied 13`, `sudo_denied <non-zero>`, `user_is_tester tester`, `no_agent_env []`, `scratch_writable /tmp/<random>`. Then `RESULT ok 9/9` and `exit=0` |
| 5 (`root`) | `FAIL root_dir_denied allowed`, `FAIL shadow_denied allowed`, `FAIL sudo_denied 0`, `FAIL user_is_tester root`; the other 5 lines `PASS`. Then `RESULT problems 5/9` and `exit=1` |
| Host after | D2 `4414748E…58E05E63`; D1 `7C1B17D8…70B39083`; both read-only; `child4-r.vhdx` absent |

**Pass:** every row matches. **Any other result is a finding.** It's recorded verbatim, and Z0 decides on it. The run is never repeated to get a better result: a repeat needs Z0's decision and counts against the budget.

## 5. Bounds

- One session, one child (`child4-r`), at most 90 minutes from `Start-VM`. Stop rule T allows one retype.
- If executed, this is **bring-up iteration 4 of 5**. The 7-day bound ends on 2027-01-02.
- Nothing from the candidate, the runner, the hidden tests or any credentials enters the VM. The probe is new and typed in; it isn't taken from the repository's runner code.
- `evidence.py`, `make_input.py` and the blocked `docs/verification/vm/` scripts are not used.
- Operator: Z0, or Codot by delegation as in iteration 3 (a procedural deviation, disclosed, with no credit). Elevation and the `vmadmin` password stay with Z0.

## 6. Recording

Codot relays the outputs through the mailbox. Claude records them verbatim in `rehearsal-observations.md`, with a SHA-256 for each relay event, and compares them with §4.

## 7. Deliberately out of scope (deferred to the procedure that criterion 5 approves)

Each of these is left out to keep the rehearsal small. None of them is demonstrated here:
- input media and their hash verification (old R3, R6);
- output collection and unexpected outputs (R4);
- timeouts and cleanup of escaped processes (R5);
- a synthetic launcher user (R2);
- Podman and images (R7);
- any VSOCK check (I1-F1).

The rehearsal shows only that the sealed D2 baseline denies the listed actions to `tester`, and that the probe can tell a denial from an allowed action.
