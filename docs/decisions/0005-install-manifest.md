# ADR 0005: a minimal protected installation manifest

Date: 2026-12-26. Decided by Z0. Status: in force (provisional until 0A.6 signing).

**Decision.** `/etc/theseus/install.json` (root, 0444) binds:
- the approved assurance revision
- the runner tree
- the policy tree
- the Containerfile and lock blobs
- the pinned base image
- the built image ID
- the installed runner path

It is established through the human-approved installation procedure. `describe-install` only computes the values. Z0 compares each one against independently known values before writing the manifest, and the runner's own output is not treated as proof of trust. Before every run, and when it rechecks a receipt, the runner refuses any mismatch: in the revision's objects, the installed runner's bytes, the image ID, or the image labels. No signing infrastructure is added before 0A.6.

Code: `drafts/assurance/runner/assurance/install.py`. Procedure: README §B.
