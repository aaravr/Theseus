# WP1 review, round 1: Claude Goldfish, accuracy

- **Reviewer:** Claude (`claude -p`), a fresh, stateless, read-only session (`--tools Read,Grep,Glob --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`), started in an input folder holding only the bundle below.
- **Exposure:** the brief, the Z0 authority, the candidate and previous `OPERATING.md` and `README.md`, the diff (`0ba2cd7..2c7fc7f`), the diffstat (`bc0d962..2c7fc7f`), the Codex implementer notes, the entry-point files and the cited sources (ADRs 0001, 0002, 0006–0009; the incident record; `008-isolation-boundary.md`; five records from `feature/009e-runtime-cycle`). No operator conclusions were given.
- **Candidate:** `2c7fc7f` (Codex implementation, applied verbatim by the operator).
- **Cost:** USD 0.9318; duration 176501 ms; output tokens 17503.
- **Prompt sha256:** `081b2a5a1ed2644f133e202a9f7085154f3cbca980c8239fea7196b6d59582a2` (the prompt is in the evidence store).

The review follows verbatim.

---

# Goldfish review: WP1 candidate, accuracy and traceability (antagonistic)

I read every file in the bundle: the brief, the Z0 authority, the candidate and previous files, `candidate.diff`, the implementer notes and all of `sources/`. `diffstat.txt` shows only `OPERATING.md` and `README.md` changed, so A4 holds. Below, each candidate rule is checked against its cited source text.

## BLOCKING

**B1: R13 has no source in any existing record or Z0 directive.**
- **Evidence:** `candidate/OPERATING.md:47` cites only "(Brief §3 R13)".
- **The named source doesn't support it.** The brief (`wp1-operating-instructions-brief.md:46`) names the mailbox incident. That incident (`sources/E-incidents_2026-12-29-mailbox-mcp-connection-failure.md:1-39`) says nothing about treating documents, PRs, mailbox messages or tool output as data. A grep of `sources/` for "instruction" finds no such rule anywhere.
- **The second named source can't be checked.** The brief's other source is "Z0's review rules as applied in every recorded review". No recorded review or approval in `sources/` states it. That includes `E-reviews_009e-approval-z0.md`, whose many verbatim Z0 directives never state it.
- **The implementer agrees** (`implementer-notes-codex.md:21`): "The brief is the only verified source."
- **Why it blocks A2.** The higher authority requires that "Every rule it states must trace to an existing record or Z0 directive" (`z0-authority-2026-12-29-work-packages.md:35`), and it forbids policy changes (`:26`). The brief is the operator's document, not a Z0 directive. A rule whose only support is the brief citing itself is an added rule, which A2 (`brief:71`) forbids.
- **This is not the implementer's fault.** §4.1 told Codex to state R1–R14. But the conflict can't be settled at this level, and under the WP1 budget a CHANGES verdict escalates to Z0. Z0 must either confirm R13 as a directive or have it removed and recorded in NOTES.

## SHOULD-FIX

**S1: R2's execution exception is looser than ADR 0006 and ADR 0008.**
- **Evidence:** `candidate/OPERATING.md:7`: "Execution requires Z0 authorisation naming the environment, exact SHA and command."
- **What the sources say:**
  - ADR 0008 Consequences: "no agent runs repository code until 0A.R passes" (`sources/adr-0008-post-restart-dispositions.md:27`). It has no exception.
  - ADR 0006: tests are executed "only in a separately established disposable environment, by Z0" (`sources/adr-0006-008-decomposition.md:15`).
- **The gap:** the candidate's wording would let an agent execute once Z0 has authorised it. The "environment, SHA, command" triple also appears in no record. The brief's §3 has the same wording, and since Z0 can always issue a new directive, I don't treat it as blocking.
- **Fix:** state who executes and where (ADR 0006, ADR 0007 §2), or flag the gap to Z0.

**S2: R3 generalises a permission from a single observation and is internally ambiguous.**
- **Evidence:** `candidate/OPERATING.md:9`. The source (`sources/E-reviews_009e-r1-gates.md:15-16`) records one operator script, `gate_009e.py`, with a pinned hash, run with `-I` "as a parser only".
- **The gap:** the candidate turns this into a general permission for any operator helper. "On trusted inputs" sits awkwardly beside parsing candidate files, which are untrusted inputs. Permissions are the direction where broadening is riskier.

**S3: R14 drops a qualifier and adds an unsourced element.**
- **Evidence:** `candidate/OPERATING.md:49`.
- **Qualifier dropped:** the source says "Do not restart the worker … without separate authority" (`sources/E-reviews_009e-approval-z0.md:581`). The candidate makes this absolute.
- **Element added:** "and in the session" appears in no source.
- **Citation gap:** "every needed Z0 decision" is supported by the Authority record (`z0-authority…:24`, "owner decisions required"), but R14 doesn't cite it.
- Both changes are stricter, not weaker, so not blocking. They should be cited or flagged.

**S4: Rules in force were dropped without the NOTES entry that brief §2 requires.**
- **Test-first** was dropped. Sources: previous `OPERATING.md:22`, ADR 0006 "small test-driven cycles" (`sources/adr-0006…:14`), and the Z0 directive "test-first requirements … remain unchanged" (`sources/E-reviews_009e-approval-z0.md:451`).
- **Never weaken or delete a test or check** was dropped (previous `OPERATING.md:23`).
- **Craftsmanship as a required acceptance dimension** is missing. It is a Z0 policy consequence (`sources/E-experiments_egm-001-009a-successor.md:100`).
- None of these conflicts with F1–F5. The brief says rules without a §3 source are left out "and say so in NOTES". `implementer-notes-codex.md:24` only says "Removed the conflicting … instructions", which is inaccurate for these three.

**S5: R11 narrows a rule the brief says to keep "unchanged in meaning".**
- **Stop-safely rule:** `candidate/OPERATING.md:43` drops "and the increment's status accurate" (previous `OPERATING.md:36`). Increment status (`blocked`, `done`) is still used by ADR 0006, 0008 and 0009.
- **Trailer rule:** the original required a `Coded-By` trailer on coding commits and `Reviewed-By` on GO (previous `:24`, `:29`). "Use only … trailers" no longer says they are required.

## NIT

- **N1: "The latest Z0 directive governs" is promoted to a general rule.** `candidate/OPERATING.md:5` puts it in R1, but brief R5 scopes it to publication. It's harmless given that Z0 directs all work, but it is a broadening.
- **N2: R5 weakens "Where Z0 has granted standing authority" to "Where standing authority applies".** See `candidate/OPERATING.md:15` and brief `:38`.
- **N3: "Claude never merges" is stricter than its source.** `candidate/OPERATING.md:15` follows the brief, but ADR 0008 §5 says "never merges blocked work" (`sources/adr-0008…:23`).
- **N4: R7 narrows what Goldfish reviewers receive.** `candidate/OPERATING.md:23` says "only the brief and the diff or document". EGM also supplied the approval record and the candidate files (`sources/E-experiments_egm-001…:15`).
- **N5: The Claude review command omits `--strict-mcp-config`.** EGM used it (`sources/E-experiments_egm-001…:14`), but the form at `candidate/OPERATING.md:31` doesn't have it. The brief §4 form omits it too.
- **N6: Line 25's rules come from brief §4.3, not §3.** "Writable and auto-approving modes are not used" (`candidate/OPERATING.md:25`) is required by the brief but isn't a §3 rule. It is cited honestly.
- **N7: R10's citation could be stronger.** `candidate/OPERATING.md:41` cites "Boundary §1", whose front matter is `status: proposed` (`sources/008-isolation-boundary.md:2`). Add a citation to the owner's "Mandatory conditions" (`:113`), which states the rule as an owner condition.
- **N8: R6 omits "Original" in its citation.** "Never review your own work" (`candidate/OPERATING.md:21`) comes from previous `OPERATING.md:13`. The added qualifier "subject to Z0's assignment and authorship provenance" is well supported (ADR 0006 `:16`; 009d `:12-13`).
- **N9: R12 lists only the secrets scan.** Every Z0 publication directive also requires scope checks, exact-SHA reconciliation and fast-forward pushes only (`sources/E-reviews_009e-approval-z0.md:165-172`). R1's "latest directive governs" covers this.

## Rules that trace correctly

- **R4:** the incident covers the coordinator, `publish.sh`, `gate.py` and `make check`. 009d covers the coordinator. The approval record forbids "legacy automation reactivation".
- **R8:** ADR 0002 plus the approval record.
- **R9:** ADR 0007 §6, verbatim in substance.
- **Line 17:** matches the Authority record (`:22`, `:26`).
- **R1 and R5:** trace correctly apart from N1 and N2.

## A2 assessment

A2 fails only because of R13 (B1). The other gaps the implementer flagged (R1–R5, R7, R14) are cases where the brief's wording is broader or stricter than its primary records. The candidate reproduces the brief faithfully and never weakens containment, so none of them blocks.

VERDICT: CHANGES
