# ADR 0004: the gate image is built offline from a verified wheelhouse

Date: 2026-12-26. Decided by Z0. Status: in force.

**Context.** Codex round 1 ruled hash checks alone insufficient. They constrain the accepted bytes, not the build's network destinations or credentials.

**Decision.** On a trusted machine, Z0 compiles a fully pinned and hashed lock (transitive dependencies included, binary only, CPython 3.12 x86_64 manylinux). Z0 downloads exactly those wheels, verifies their hashes against the lock, and transfers the wheelhouse to `theseus-launcher`. `image/build.sh` re-verifies every wheel and builds with `--network=none --pull-never`, with no index and no source builds. The Containerfile and lock are read from the approved revision's Git objects.

Procedure: `drafts/assurance/README.md` §A.
