# ADR 0002: coder and reviewer rotate by increment

Date: 2026-12-26. Decided by Z0. Status: in force.

**Decision.** For 008, Claude codes and repairs, and Codex reviews. For 009, the roles reverse. A reviewer never implements fixes. A provider substitution keeps review independence, authorship provenance and the existing repair limit: two CHANGES rounds, then `blocked` and escalation to Z0. The counter is never reset.

**Kept separate:** static review approval, executable verification by Z0, and formal acceptance (0A.R).
