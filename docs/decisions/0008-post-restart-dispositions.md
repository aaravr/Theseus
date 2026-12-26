# ADR 0008: Z0's dispositions after the Hyper-V restart

Date: 2026-12-26. Decided by Z0. Status: in force. Supplements ADR 0006 and 0007.

**Context.**
- Z0 restarted Windows to enable Hyper-V.
- Afterwards Z0 confirmed `Microsoft-Hyper-V-All` as Enabled and the `vmms` service as Running, from an elevated PowerShell on the workstation.
- Four items were waiting for Z0:
  - the decomposition round-2 CHANGES, with the review budget exhausted;
  - the blocked craftsmanship contract;
  - F1, the root OpenClaw gateway;
  - pushing branches and opening PRs.

**Decisions.**
1. **VM procedure review.** Codex reviews `docs/verification/vm-procedure.md` statically and read-only. A GO approves the document only. VM creation, any execution and any credit remain separate Z0 decisions.
2. **Decomposition round 2.** Z0 does not order a third repair round. The seven BLOCKING findings of `docs/reviews/008-decomposition-round2-codex.md` become the verification obligations V-01 to V-07 in `docs/increments/008-decomposition.md` §8:
   - Traceability is kept: one V obligation per finding, citing its source and the obligations it gates. SF1 is carried in V-04, and the nit is fixed.
   - Existing acceptance conditions are kept unchanged. They include the three-step 0A.R completion, W2 and W5 staying INCOMPLETE until demonstrated, DZ never converting evidence, and the component budgets.
   - No work dependent on an open V obligation earns credit.
   - The briefs keep their current status until Z0 moves them.
3. **Craftsmanship contract.** It is parked until Phase 1. The draft, both reviews and every unresolved finding are preserved unchanged. They are neither repaired nor dropped. It adds no work to 0A.R.
4. **F1 (root OpenClaw gateway).** Resolve now. Z0 had killed the process before the restart. Z0 asked for a check that it had not come back. It had come back. The check and the persistence mechanism are recorded in `docs/verification/f1-openclaw-2026-12-26.md`. F1 stays open until the service is disabled and absence is confirmed after a further reboot.
5. **Push and PRs.** Claude may push feature branches and open **draft** PRs. Before each push, the commits being pushed are checked for secrets and sensitive information. Claude never pushes directly to `develop` or `main`, and never merges blocked work. This narrows nothing else in `OPERATING.md`.

**Consequences.**
- The briefs 008a to 008c can be reviewed against §8, not re-litigated against DR2.
- Containment is unchanged: no agent runs repository code until 0A.R passes.
