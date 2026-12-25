# 008 plan round 6 — 83f5433

- §9 W2 now repeats all three probes. Pass '$PSVersionTable.PSVersion' literally to PowerShell so a WSL shell cannot expand the variable and invalidate the enabled control.
- §9 W5 correctly switches `su` to PAM, but “allows it” still omits the target identity check. In the §6 replica, record `id -u` through `su` and compare it with the intended target UID.

VERDICT: CHANGES
