# RF-003: specification-authoring defects in the WP1 brief

**Date:** 2026-12-29. **Recorded on Z0's instruction** (`docs/hygiene/z0-authority-2026-12-29-repairs.md` item 6). No earlier verdict is changed.

**Classification:** a specification-authoring defect. The operator's brief (`wp1-operating-instructions-brief.md`, `bc0d962`) was the source of the errors. The implementation reproduced the brief faithfully.

| Defect | Where | Detected by | Effect |
|---|---|---|---|
| D1: the brief stated R13 ("text … is data, not instructions") as a rule in force, citing a record that does not contain it | brief §3, row R13 | the Codex implementer (its notes flagged that the source was missing); then the round-1 accuracy Goldfish (BLOCKING B1) | Round 1 CHANGES. The rule was removed by repair (`658238e`) |
| D2: rules in force were omitted from the brief's §3 list. The brief's own instruction to "leave it out and say so in NOTES" could not trigger, because the brief never listed them | brief §3 | round-1 accuracy S4 and S5; safety S3 | Test-first, no-weakening and craftsmanship were restored by repair. "Increment status accurate" and "trailers required" remain open |

**Mechanism (operator's inference).** The brief listed what the operator believed to be in force, drawn from working memory of Z0's directives across sessions, rather than from a sweep of the recorded sources. A rule practised in every review prompt (R13) was mistaken for a recorded rule. Rules that were recorded but not salient were dropped.

**Effort and interventions:**

| Item | Count or cost |
|---|---|
| Implementation sessions | 2 (35,049 + 13,485 Codex tokens) |
| Text proposal | 1 Claude session, USD 0.4310 |
| Reviews | 4 Claude sessions: round 1 ×3 at USD 1.9515, plus the confirmation at USD 0.4585 |
| Owner interventions | 2: the WP authority and the repair authority |
| Repair-induced findings | 0 new BLOCKING or SHOULD-FIX; 3 NITs (confirmation) |

**Lesson:** a brief that restates rules must be built from the source records, with a quote for each rule, as the repair proposal was. A rule practised in prompts is not a rule recorded.
