# 008 plan round 5 — 89fd361

- §9 resolves W1, W3 and W4 with both sudo targets, launcher file denials and a path-only reversal, and socket/TCP connection probes. No scope expansion found.
- W2 gives a pre-change launcher result only for `wsl.exe`. Repeat each known-path probe, including `cmd.exe` and `powershell.exe`, with interop enabled in a replica (§6).
- W5 lists installed tools separately, but `su` uses PAM. A polkit grant cannot reverse its denial. Use a disposable PAM fixture and verify the target identity.

VERDICT: CHANGES
