# ADR 0003: W5 su positive control without changing production credentials

Date: 2026-12-26. Decided by Z0. Status: in force.

**Context.** `root` and `theseus-launcher` have no password on the workstation, so no production `su` positive control is possible.

**Decision.** Production credentials stay unchanged. Production denial is verified against both targets. In a disposable replica only, synthetic users and passwords demonstrate the positive control and the effect of removing the control. Replica evidence is labelled as such and never counts as production evidence. The production positive is recorded as `unmet`, which keeps the run INCOMPLETE until Z0 disposes of it.

Code: `drafts/assurance/tests/wsl/test_replica.py::test_w5_su`, `positive_controls.py` (`w5`).
