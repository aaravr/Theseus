# 008 prerequisites: verification from an agent context

Date: 2026-12-26, 20:15 to 20:20 UTC. Verifier: claude (Opus). Context: an agent process as the owner's user (`aaravr`, uid 1000), headless (`not a tty`), after WSL restarted at 19:16. Read-only: every probe only attempts access and records the error. Nothing was configured or weakened.

## Results

| Test | Expected (brief) | Observed | Result |
|---|---|---|---|
| W1 cached sudo | `sudo -n -u root true` and `sudo -n -u theseus-launcher true` fail with "a password is required" | Both: `sudo: a password is required`, rc 1. The drop-in `/etc/sudoers.d/90-theseus-no-cache` exists (root, 0440). An agent cannot read it, as intended | **Pass, partly.** Not yet run immediately after Z0 has used sudo. The drop-in's content (no `NOPASSWD`, `timestamp_timeout=0`, `timestamp_type=tty`) is not visible to an agent, so Z0 must confirm it |
| W2 Windows interop | Known-present `wsl.exe`, `cmd.exe` and `powershell.exe` fail with `exec format error`, or binfmt not registered | All three exist and are executable. Each fails with `WSL ERROR: UtilAcceptVsock: accept4 failed 110` (a timeout), rc 1. `WSLInterop` is still registered in binfmt_misc and `enabled`. `/etc/wsl.conf` is correct and there are no `/mnt` entries on `PATH`. Positive control: `/bin/true` runs | **Deviation.** The denial is real but has a different signature from the brief's: the Windows side refuses the connection, while the Linux handler is still registered |
| W2 before-evidence | All three run before interop is off | `~/w2-before.txt` (19:14:55): `wsl.exe` printed `theseus-launcher`, and `cmd.exe` printed `Microsoft Windows [Version 10.0.26300.10251]`. Nothing was recorded for `powershell.exe` | **Incomplete.** PowerShell is recorded as not captured |
| W3 launcher filesystem | Reading and writing under `/home/theseus-launcher` fails with "permission denied" | Mode 700, ext4. `ls`, read and write each fail with `Permission denied` | **Pass** for the home folder. The mirror, policy, image store and runner path guard do not exist yet |
| W4 container management | Every privileged endpoint refuses. The owner is not in `docker`. Docker Desktop integration is off. The launcher's `/run/user` is mode 700 | No `/var/run/docker.sock`. The owner is not in `docker` (the group has no members). There is no `/mnt/wsl/docker-desktop` and no `docker` binary. `localhost:2375` and `2376` refuse connections, and there is no `daemon.json`. The only socket is the owner's own rootless Podman (`/run/user/1000/podman/podman.sock`, connectable, out of scope as the agent's own user). `/run/user/1001` does not exist | **Pass.** The launcher's positive control (its own Podman) and the 700 check wait for a launcher session. Lingering is deferred |
| W5 `su` | Authentication failure | `su -c 'id -un' theseus-launcher` and `root`: `su: Authentication failure`, rc 1 | **Pass** |
| W5 `pkexec` | polkit not authorised | `Error executing command as another user: No authentication agent found.`, rc 127 (with `--disable-internal-agent`). Without that flag: `Error creating textual authentication agent` (no tty) | **Deviation.** polkit wanted authentication and there was no agent to provide it. The command did not run, but this is not the "not authorised" signature |
| W5 `machinectl` | polkit or access denied | Not installed | **Absent** |
| W5 `systemd-run --uid` | Interactive authentication required | `--uid=theseus-launcher` and root: `Failed to start transient service unit: Interactive authentication required.`, rc 1 | **Pass** |

## Finding outside W1 to W5

**F1. A root agent gateway listens on localhost.** `openclaw-gateway` runs as **root** (pid 562, started with WSL at 19:16:55) and listens on `127.0.0.1:18789` and `[::1]:18789`. Any agent process can connect to it. An agent gateway that executes tools as root would be a direct route from Z1 to root, around every W1 to W5 control. It was not probed further, because connecting could trigger actions. Also listening: Ollama on `127.0.0.1:11434`, as user `ollama`. It is a model API, with lower risk, but it is reachable by agents.

## What Z0 needs to do or decide

1. **F1, Z0's decision (2026-12-26): leave it as it is for now.** `openclaw-gateway` stays running as root and reachable on localhost. This is a known open route around W1 to W5 and must be closed before 008's receipts are relied on.
2. **W1:** run `sudo true` in your terminal, then tell me straight away, so I can repeat the probe with a fresh grant. Confirm the drop-in's content with `sudo cat /etc/sudoers.d/90-theseus-no-cache`.
3. **W2 signature:** either amend the brief to accept the Windows-side refusal, or unregister the handler at boot (as root: `echo -1 > /proc/sys/fs/binfmt_misc/WSLInterop`, run from a boot unit) to get the expected `exec format error`.
4. **W5 `pkexec`:** either amend the brief to accept "authentication required, no agent" as polkit's denial, or add a polkit rule that returns `no` for non-owner contexts.
5. **W2 before-evidence:** PowerShell is not captured. Accept that gap, or re-enable interop for one capture.

## Addendum, W4: root's user-manager Podman units (2026-12-27, append-only)

This adds to the W4 row above and changes nothing in it. It is **not** a remediation increment. Z0's instruction: open one only if an actual isolation failure is shown.

**What Z0 observed, as root, after the WSL restart at 2026-12-26 23:52:22Z:** root's user manager (enabled by lingering) has `podman.service` and `podman.socket` enabled. No user timers.

**What Claude observed, unprivileged (uid 1000, read-only, no connection attempted), 2026-12-26 23:54–00:03Z:**
- `/run/user/0` is `drwx------ root root`.
- `stat /run/user/0/podman/podman.sock` fails with `Permission denied`, so the socket can't even be named from an agent context.
- TCP listeners: only `127.0.0.53:53`, `10.255.255.254:53` (DNS) and `127.0.0.1:11434` (Ollama). Nothing on `2375`, `2376` or `18789`. There is still no `/var/run/docker.sock`.

**Assessment.** This is a new privileged endpoint: root's rootless-style Podman API, socket-activated. It belongs in W4's endpoint inventory, but no isolation failure is shown. The path is behind a mode-700 root directory, and it exposes no TCP listener. The W4 connection probe (C-10: a complete listener inventory, systemd `ListenStream` included) must list `podman.socket` in root's user manager. It must also confirm the socket's `ListenStream` is the default `%t/podman/podman.sock` and not a TCP address. Inspecting that needs root. Until then W4's inventory for this unit is **INCOMPLETE**, as C-10 requires, and not failed.

**Note on F1.** OpenClaw is absent from root's enabled, linked and masked unit lists. Root lingering stays enabled (Z0's decision). That is why root's user manager still starts these units at boot.
