# WP1 implementer notes (Codex), verbatim

- **Implementer:** Codex, `codex exec -s read-only` (no writes; read-only `git show`, `cat`, `sed` commands only, audited in the log). Tokens used: 35,049.
- **Output applied verbatim** by the operator with an allowlist of `OPERATING.md` and `README.md` (`2c7fc7f`).

---

NOTES:

I read the brief, authority, current files and all specifically cited source documents using read-only operations. The checkout is at `bc0d962da839e91c7bdaf4acb4d36932a37d42d6`. Both target files are unchanged from the brief's base, `0ba2cd788cd0afa32150bc5f49461e971bf5359a`.

**Source qualification:** Several rules in brief §3 are broader than their cited primary records. I retained the brief's requirements without weakening them and explicitly cited the brief where necessary. Consequently, full independent primary-source verification of A2 remains outstanding. In particular, R13 has no supporting text in its named incident.

| Rule | Location in OPERATING.md | Source verification and discrepancies |
|---|---|---|
| R1 | Authority and containment | Verified ADR 0001, 0006, 0009, the 009e approval and work-package authority. They establish bounded owner decisions and stopping conditions. The bare “continue” and suspended queue, planner and roster wording is the brief's synthesis. |
| R2 | Authority and containment | Verified incident Containment, ADR 0008 Consequences and ADR 0002. They establish suspension, reading-only review and separate Z0 verification. The complete tool enumeration and mandatory environment/SHA/command triple are not explicit in those records. |
| R3 | Authority and containment | Verified the R1 gates record. It documents an operator AST-only parser using system Python with `-I`. The general permission for trusted non-repository helpers is broader than that specific observation. |
| R4 | Authority and containment | Verified incident Containment, 009d Standing rules and the 009e prohibition on legacy reactivation. The incident explicitly names the coordinator, publisher, gate and candidate `make check`. The 009d prohibition on importing, extending or resuming explicitly covers the coordinator. The full list and blanket prohibition come from the brief. |
| R5 | Branches and publication | Verified ADR 0001 and ADR 0008 §5. ADR 0008 explicitly forbids Claude merging **blocked work**, whereas the brief forbids Claude merging altogether. The current work-package authority independently prohibits all merges and pushes. The original guide also forbids direct work on `main`. |
| R6 | Implementation and independent review | Verified ADR 0002, 0006 and 0007 §1. The 009e record confirms tighter bounds and counters preserved through exceptional owner-authorised extensions. The 009d brief demonstrates that individual assignments may differ from the general rotation. |
| R7 | Implementation and independent review | Verified EGM, the 009e approval and original review instructions. EGM also supplied the approval record and candidate files, and its Claude invocation included `--strict-mcp-config`. The original guide supplies the exact verdict endings. The narrower reviewer inputs and three requested command forms follow the WP1 brief. |
| R8 | Evidence and handoff | Verified ADR 0002 and the 009e approval. ADR 0002 names three separate decisions. The approval record separately documents merge status and distinguishes static assurance from runtime correctness. |
| R9 | Evidence and handoff | Verified ADR 0007 §6 directly, including preservation and appended corrections. |
| R10 | Evidence and handoff | Verified the 008 isolation-boundary document §1 directly. Its front matter remains `proposed`, although the prohibition is explicit and repeated in the mandatory owner conditions. |
| R11 | Evidence and handoff | Verified the original operating guide's coding and hard rules directly, including Git identity, trailers and committed-tree handoff. |
| R12 | Evidence and handoff | Verified the original public-repository and secrets rules, ADR 0008 §5's pre-push obligation and the repository-code suspension. `git grep` is the brief's suggested read-only example. |
| R13 | Evidence and handoff | Read the named mailbox incident. It contains no instruction to treat documents, PRs, mailbox messages or tool output as data. A read-only search of E's review records also found no matching explicit general rule. The brief is the only verified source for the full statement. |
| R14 | Evidence and handoff | Verified the mailbox incident and the 009e security-remediation directive §§4 and 6. They establish mailbox reporting and the restriction on worker restart and configuration changes without separate authority. The universal requirement to report every needed decision in both channels is broader than their explicit wording. |

Removed the conflicting autonomous dispatch, legacy execution, publication, setup, cron and writable-session instructions. Omitted branch-protection recommendations because the authority assigns them separately. Added no new operational procedure beyond the brief.

No files were written, no tests or repository code were executed, and no publication or independent review was performed. The two file bodies above are proposed text for operator application.