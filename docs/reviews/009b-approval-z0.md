# 009b approval record

## Brief approval (readiness for implementation)

**Approved brief commit:** `ee8b3cb` (`docs/increments/009b-execution-policy.md`, round 3). The commit recording this approval changes only the brief's front matter (`status: todo`, `coder`, `reviewer`) and adds review records. The candidate interval for code review runs from that approval commit (exclusive) to the last implementation commit, so Done-when criterion 2 applies to implementation commits only.

**Brief reviews and Z0 disposition, quoted verbatim:**

1. Round 2 craftsmanship (Codex, fresh read-only, `docs/reviews/009b-brief-round2-codex-craftsmanship.md`, revision `7401e11`):
   > The remaining recommendations do not prevent implementation within the approved baseline.
   >
   > VERDICT: GO
2. Round 2 correctness (Codex, `docs/reviews/009b-brief-round2-codex-correctness.md`) was CHANGES (B1). The budget of two rounds with one repair was exhausted and the brief was escalated.
3. Z0's escalation disposition, 2026-12-28:
   > Approve one narrowly scoped 009b repair and one bounded Codex correctness confirmation.
   >
   > The repair is limited to B1 and the recorded should-fix items. Explicitly permit the necessary datetime import and synthetic Facts fixtures, while distinguishing legitimate ledger projections from deliberately constructed boundary-test states.
   >
   > Preserve the exhausted original repair budget and record this as an owner-authorised exception. No further repair is authorised. Craftsmanship GO remains recorded for the previously reviewed revision; confirm that the narrow changes do not invalidate its scope.
4. Round 3 correctness confirmation (Codex, fresh read-only, `docs/reviews/009b-brief-round3-codex-correctness.md`, revision `ee8b3cb`):
   > **SCOPE PRESERVED**
   >
   > VERDICT: GO

**Notes:**
- The original repair budget stays exhausted. Round 3 is an owner-authorised exception, not a budget extension. No further brief repair is authorised.
- The round-3 review's one NIT (the brief names both prior N1 items, which the Z0 excerpt does not list; the changes are editorial) is recorded and not repaired.
- Craftsmanship GO applies to revision `7401e11`; the round-3 confirmation states the changes preserve its scope. It is not a fresh craftsmanship review of `ee8b3cb`.

**Roles:** Claude codes (`Coded-By: claude`); Codex reviews in fresh read-only sessions. Correctness and craftsmanship are both required acceptance dimensions.

**Implementation constraint (Z0):** 009b must not rely on unresolved ledger behaviour. It reads `Facts` fields only and never calls `fold`, `append`, `apply` or the codec (see `docs/reviews/009a-successor-ledger-obligations.md` on `feature/009a-successor-ledger`).

## Code review GOs

Candidate: `5188be0` (tests `edb8c4f`, code `3214fca`, the single repair `5188be0`). Round 1: both CHANGES (shared B1, P12 literal oracle). Round 2, quoted verbatim:

1. Correctness (`docs/reviews/009b-code-round2-codex-correctness.md`):
   > All five round-1 correctness findings are resolved. This is a static correctness GO only.
   >
   > VERDICT: GO
2. Craftsmanship (`docs/reviews/009b-code-round2-codex-craftsmanship.md`):
   > Craftsmanship satisfies baseline §§1–5 at candidate `5188be0`. … No complexity exception is required.
   >
   > VERDICT: GO

**009b is statically accepted** (correctness and craftsmanship, both required).

## Status

- **Executable verification:** pending.
- **Assurance admission:** pending.

Static brief approval only. No executable verification, assurance admission, containment clearance or V-closure is claimed.
