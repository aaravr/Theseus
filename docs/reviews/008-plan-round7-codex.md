# 008 plan round 7 — e53a19d

- §9 W2 single-quotes `$PSVersionTable.PSVersion` so the Linux shell passes it literally.
- §9 W5 runs `id -un` through each switch, including `su`, and requires the intended account name. This verifies the effective identity by name instead of numeric UID. Neither change introduces a contradiction.

VERDICT: GO
