# 008 plan round 4 — 05ec42a

- W1 restoring the timeout leaves terminal caches separate. Seed a matching headless test context and check both root and launcher authorization.
- W2 missing executables or inaccessible mounts can mimic denial. Record the interop-specific failure for known paths and repeat the same probe with interop enabled in a replica.
- W3 clarify that agent read/write denial covers launcher files (§1). Rejecting /mnt/f policy is another denial. Show the same harmless mounted fixture accepted with only the path guard relaxed (§6).
- W4 socket visibility proves no connection. Test agent connections to privileged Docker/Podman endpoints, including configured TCP listeners, with a connectable inert substitute as reversal.
- W5 sudo does not control these switches. Require per-route controls and reversals for installed tools, recording absent tools separately. The owner conditions fit §§1, 5, 7–8.

VERDICT: CHANGES
