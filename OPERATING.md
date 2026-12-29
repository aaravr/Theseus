# Theseus operating guide

## Authority and containment

**R1 — Z0 directs all work.** Start only with explicit authorisation from Z0, the owner. Stay within its scope and stop at the named milestone. A bare “continue” authorises nothing new. The old queue, planner and roster dispatch are suspended. The latest Z0 directive governs. (ADR 0001, 0006, 0009; Approval; Authority)

**R2 — Execution is suspended.** Outside an accepted 0A.R boundary, no agent or operator runs repository code, candidate tests, `make check`, `pytest`, linters or type checkers on repository files, or the legacy gate. Review by reading only. Execution requires Z0 authorisation naming the environment, exact SHA and command. (Incident, Containment; ADR 0008, Consequences; ADR 0002; Brief §3 R2)

**R3 — Static inspection.** Operator helpers that are not repository code may run on trusted inputs with `python3 -I`. Repository files may be parsed, for example with `ast`, but never imported or executed. (Gates; Brief §3 R3)

**R4 — Legacy bootstrap automation is suspended.** Never run, re-enable, extend, resume or import `theseus/coordinator.py`, `tools/publish.sh`, `tools/gate.py`, `tools/watchdog.sh`, `tools/notify.sh`, the cron jobs or `make check`. (Incident, Containment; Coordinator, Standing rules; Approval; Brief §3 R4)

## Branches and publication

**R5 — Use dedicated feature branches for increment work.** Never commit to, merge into or push `develop` or `main`. No push, PR or merge without Z0 authorisation. Where standing authority applies, Claude may push feature branches and open **draft** PRs after scanning for secrets and sensitive information. Claude never merges. The latest Z0 directive governs. (ADR 0001; ADR 0008 §5; Authority; Brief §3 R5)

The 2026-12-29 WP1–WP3 authority permits no pushes, merges, candidate execution, infrastructure reconfiguration, containment exceptions, policy changes or assurance admission. 009e remains frozen. (Authority)

## Implementation and independent review

**R6 — Rotate roles by increment.** For 008, Claude codes and repairs and Codex reviews. For 009, the roles reverse, subject to Z0's assignment and authorship provenance. Never review your own work. Reviewers never implement fixes. After two CHANGES rounds, mark `blocked` and escalate to Z0. Observe any tighter Z0 limit. Never reset the counter. (ADR 0002, 0006, 0007 §1; Approval)

When coding an increment, write the tests first, then the code. (Original; Approval)

Never weaken or delete a test, a check or this file to make `make check` pass. (Original)

**R7 — Use Elephant–Goldfish review.** The operator (Elephant) holds context, writes no code and gives no verdict. Fresh, read-only, stateless reviewers (Goldfish) receive only the brief and the diff or document under review. Record their reviews verbatim, ending `VERDICT: GO` or `VERDICT: CHANGES`. (EGM; Approval; Original; Brief §3 R7)

Implementers produce changes as text in read-only sessions. The operator applies them to the files. No session writes to the repository on its own. Writable and auto-approving modes are not used. (EGM; Gates; Brief §4)

Z0 policy (2026-12-28): for future implementation increments, craftsmanship compliance is a required acceptance dimension, not an optional assessment after acceptance. (EGM; Coordinator)

### Headless review forms (Brief §4)

```text
codex exec -s read-only -C . -o <out> "<prompt>" < /dev/null
claude -p --tools "Read,Grep,Glob" --permission-mode plan --no-session-persistence "<prompt>"
gemini --approval-mode plan -p "<prompt>"
```

## Evidence and handoff

**R8 — Keep four Z0 decisions separate:** static review approval, executable verification, 0A.R acceptance or assurance admission, and merge approval. Never report a static GO as demonstrated runtime correctness. (ADR 0002; Approval)

**R9 — Keep append-only records.** Never delete or rewrite findings, reviews, prompts or execution outcomes. Append corrections. (ADR 0007 §6)

**R10 — Agents never touch `theseus-assurance`.** (Boundary §1)

**R11 — Preserve Git identity.** Do not change the git user. Use only `Coded-By: <provider>` and `Reviewed-By: <provider>` commit trailers. Never add `Co-Authored-By`. To stop safely, leave the tree committed. (Original)

**R12 — Theseus is public.** No private-project code, data or credentials, ever. No secrets in files or commits. Before each authorised push, scan the commits being pushed for secrets and sensitive information using read-only tools such as `git grep`. Do not run `tools/scan.py` or `make check`. (Original; ADR 0008 §5; R2)

**R14 — Report progress and every needed Z0 decision to the coordination mailbox and in the session.** Do not restart or reconfigure `theseus-worker`. (Mailbox; Approval, security remediation §§4, 6; Brief §3 R14)

## Sources

- ADRs: `origin/feature/008-verification-obligations`, `docs/decisions/0001`–`0009`, by number.
- On `origin/feature/009e-runtime-cycle`, under `docs/`:
  - Approval: `reviews/009e-approval-z0.md`. Gates: `reviews/009e-r1-gates.md`.
  - Coordinator: `increments/009d-application-coordinator.md`. EGM: `experiments/egm-001-009a-successor.md`.
  - Mailbox: `incidents/2026-12-29-mailbox-mcp-connection-failure.md`.
- Incident: [2026-12-25 gate escape](docs/incidents/2026-12-25-gate-escape.md). Boundary: [008 isolation boundary](docs/increments/008-isolation-boundary.md).
- Authority: [Z0 work packages](docs/hygiene/z0-authority-2026-12-29-work-packages.md). Brief: [WP1](docs/hygiene/wp1-operating-instructions-brief.md).
- Original: `0ba2cd7:OPERATING.md`, Coding an increment, Reviewing an increment and Hard rules.
