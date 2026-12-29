# WP1 bounded repair: independent confirmation (Claude Goldfish; accuracy, safety, readiness)

- **Reviewer:** Claude (`claude -p`), a fresh, stateless, read-only session (`--tools Read,Grep,Glob --permission-mode plan --no-session-persistence --strict-mcp-config --setting-sources project`). It is not the session that proposed the repair text.
- **Candidate:** `658238e`.
- **Exposure:**
  - candidate, round-1 and previous files;
  - the repair and full diffs, and the non-docs diffstat;
  - the round-1 reviews and outcome;
  - the brief and both Z0 authorities;
  - the repair proposal and the Codex notes;
  - the sources.
- **Cost:** USD 0.4585; duration 63264 ms; output tokens 6629. Prompt sha256 `7e76b5ad5aa5f0d5b4606b00affa12cfe84a10d57558fc5986278942d5df9691`.

The confirmation follows verbatim.

---

# Independent confirmation of the WP1 bounded repair (ACCURACY, SAFETY, READINESS)

I checked `candidate/OPERATING.md` against `round1-candidate/OPERATING.md`, `repair.diff`, `previous/OPERATING.md`, the sources, the brief and both Z0 authorities. The candidate differs from round 1 only by the hunks in `repair.diff`. `full.diff` and `implementation-diffstat.txt` show that only `OPERATING.md` and `README.md` changed against the base, so this is a documentation-only change.

## 1. Accuracy

**B1 is resolved.** R13 is gone (`repair.diff:26`), and nothing in `candidate/` mentions "R13" or "data, not instructions" any more.

**Test-first** (`candidate/OPERATING.md:23`): "When coding an increment, write the tests first, then the code."
- **Source:** `previous/OPERATING.md:22`, inside the section `## Coding an increment` (`:20`).
- **Scope:** the opening "When coding an increment" turns the old section heading into a condition, so the rule applies to the same work as before. It isn't broadened.
- **Wording:** the sentence is the original, word for word. It drops "Keep the change small…", which Z0 did not ask to restore, so this isn't narrowing.
- **Citations:** "Approval" is supported by `sources/E-reviews_009e-approval-z0.md:451` ("test-first requirements … remain unchanged"). Faithful.

**No weakening** (`candidate/OPERATING.md:25`): "Never weaken or delete a test, a check or this file to make `make check` pass."
- **Source:** `previous/OPERATING.md:23`. In the original, "it" refers to `make check`, and the candidate spells that out.
- **Scope:** both the objects ("a test, a check or this file") and the purpose clause ("to make … pass") are kept, so it is neither broadened nor narrowed.
- **"This file":** it still means OPERATING.md.
- This also covers the "operating instructions" part of Z0's request (`z0-authority-2026-12-29-repairs.md:15`). Faithful.

**Craftsmanship** (`candidate/OPERATING.md:31`):
- **Source:** the sentence is word for word `sources/E-experiments_egm-001-009a-successor.md:100`.
- **Date:** "Z0 policy (2026-12-28)" is correct. It comes from the addendum heading at `:80` and the "Policy consequence (Z0)" label.
- **Scope:** "future implementation increments" is kept, so the rule isn't applied backwards.
- **Citations:** "Coordinator" (`sources/E-increments_009d-application-coordinator.md:144`) is a 009d-specific instance that supports it.
- **Dropped citation:** "(craftsmanship baseline §6)" is left out because it isn't in sources/. That is a citation omission, not a change in meaning. Faithful.

**Remaining rules:** R1–R12 and R14 are byte-identical to round 1, whose sources were already reviewed. The repair added nothing to them.

**Nothing new:** the repair adds no numbered rule, no permission and no source entry. "Original", "Approval", "EGM" and "Coordinator" were all defined already (`candidate/OPERATING.md:59–64`).

## 2. Safety

- The three restored paragraphs contain no instruction to execute anything. Line 25 names `make check` only as the thing the prohibition protects. R2 (`:7`), R4 (`:11`) and R12 (`:51`) still forbid running it.
- Test-first (`:23`) asks for writing, not running. That fits R7's text-only implementer model (`:29`).
- The repair doesn't touch the push/PR/merge rules (`:15–17`), the read-only command forms (`:35–39`), the writable-mode prohibition (`:29`) or R10 on `theseus-assurance` (`:47`).
- `README.md` has no run, install or cron commands (`candidate/README.md:15`).

## 3. Readiness

- A fresh agent reading only `candidate/OPERATING.md` can tell what it may do:
  - work only under Z0 authority;
  - read and parse files, but not execute them;
  - write tests before code when it is coding.
- It can also tell what it may not do:
  - run anything;
  - push or merge without authority;
  - weaken tests or this file;
  - skip craftsmanship review on future increments;
  - touch `theseus-assurance`.
- The file is 65 lines, within the brief's 70-line target. The restored rules don't contradict any other rule.

## Findings

**BLOCKING:** none.

**SHOULD-FIX:** none in the repair scope.

**NIT-1** (`candidate/OPERATING.md:25`): this is for the owner's awareness only. Z0 required the original scope, so the repair can't change it.
- The prohibition keeps its original purpose clause, "to make `make check` pass".
- `make check` is suspended (R2, R4), so the rule doesn't literally cover weakening a test or OPERATING.md for some other reason, such as getting a review GO or a future 0A.R verification to pass.
- Round-1 safety S3 noted that "this file" protected OPERATING.md from self-editing. Under the original scope, that protection is limited in the same way.
- A wider rule would need a new Z0 decision.

**NIT-2** (`candidate/OPERATING.md:51–53`): the numbering jumps from R12 to R14.
- Leaving the gap was deliberate. It keeps the "Brief §3 R14" citation and the append-only records unambiguous (`wp1-repair-proposal-claude.md:66`).
- A fresh agent may still wonder where R13 went. Nothing in the file explains the gap.

**NIT-3** (`candidate/OPERATING.md:23, 25`): the restored rules are unnumbered paragraphs placed between R6 and R7.
- A reader could take them as part of R6, the role-rotation rule.
- This follows the existing unnumbered-paragraph style (`:17`, `:29`) and doesn't change their meaning.

I'm not re-raising any round-1 SHOULD-FIX or NIT from outside the repair scope. None of them reaches BLOCKING under this repair.

VERDICT: GO
