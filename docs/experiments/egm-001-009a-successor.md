# EGM experiment 001 · 009a-successor implementation

This is the first implementation assisted by the Elephant–Goldfish model (EGM). Z0 recorded it on 2026-12-28.

**It is one observation, not evidence of comparative effectiveness.** There's no control, no baseline and no repetition, and the task is small. No conclusion about EGM against single-reviewer review is drawn from it.

## Setup

- **Brief:** `docs/increments/009a-successor-ledger.md`. It was authored by Codex in a read-only session, reviewed once by Claude (GO, with one should-fix and one nit) and approved by Z0 at 357fb62.
- **Coder:** Codex, in two read-only sessions (tests first, then code), with no execution. The final messages were split mechanically into files and committed verbatim.
- **Elephant:** the Claude operator session. It holds context, writes no code and issues no verdict.
- **Goldfish:** four fresh headless Claude sessions:
  - each limited to Read, Grep and Glob, with no shell;
  - started with `--permission-mode plan --no-session-persistence --strict-mcp-config`;
  - each given only the brief, the approval record and the candidate diff with its files.

  They were run in parallel. The roles were comprehension, two antagonistic reviews, and readiness.
- **Combination rule:** GO only if the comprehension matches and none of the four raises a blocking finding.

## Results

| Goldfish | Result | Blocking | Should-fix | Nits |
|---|---|---|---|---|
| Comprehension | MATCHES | 0 | — | 11 ambiguity notes |
| Antagonistic 1 | GO | 0 | 2 | 9 |
| Antagonistic 2 | GO | 0 | 2 | 7 |
| Readiness | GO | 0 | — | 4 notes, plus 1 CANNOT TELL |

- **First-pass acceptance:** yes. Round 1 gave GO, and no repair round was used out of the approved budget of two review rounds with one repair.
- **Overlap:** both antagonistic instances independently found the import-path dependency, and the "tests first" order that can't be seen from a flat diff. Only instance 1 found the six untested validity rules, now recorded as RO-1 to RO-6. Only instance 2 raised the dataclass-equality type-confusion nit and the unasserted L8 start state.
- **What the Goldfish couldn't establish,** which the Elephant then checked from the repository:
  - the commit order: tests at 30e14da, then code at ae3769b;
  - the Python version: `pyproject.toml` requires `>=3.12`;
  - the absence of any pytest configuration, which makes `python -m pytest` from the repository root the required invocation.

## Elapsed time (UTC, 2026-12-28, from commit times and file mtimes)

| Phase | Start | End | Duration |
|---|---|---|---|
| Codex tests session | 21:01:38 | 21:04:31 | 2 min 53 s |
| Codex code session | 21:05:05 | 21:06:32 | 1 min 27 s |
| Four Goldfish, in parallel | 21:07:31 | 21:11:41 (the slowest) | 4 min 10 s. The individual sessions took 2:50, 3:05, 3:23 and 4:10 |
| Combining and recording | 21:11:41 | 21:12:39 | about 1 min |
| **Approval to static acceptance** | 21:01:11 | 21:12:39 | **about 11.5 min** |

## Review and coding costs

| Session | Measure |
|---|---|
| Codex brief authoring (before approval) | 30,801 tokens (Codex log) |
| Codex tests | 26,529 tokens |
| Codex code | 26,958 tokens |
| Four Claude Goldfish | **Not captured.** The sessions ran without JSON output or session persistence, so neither token use nor cost was recorded. Future Goldfish runs will use `--output-format json` to record usage. |

## Human interventions

These are counted from Z0's messages between the start of authoring and acceptance.

| # | Intervention | Effect |
|---|---|---|
| 1 | Chose Codex as author after Gemini failed with HTTP 402, credits depleted | Unblocked authoring |
| 2 | Approved the brief to `todo`, assigned roles, required S1, and set the review budget | Started implementation |
| 3 | During implementation, asked for EGM reviews and gave the reference link | Changed the review method before round 1 began |

No human intervention was needed during the review itself.

**Elephant actions,** none of them judgements:
- splitting Codex output mechanically into files;
- auditing commands (Codex ran only reads);
- checking the commit order, Python version and pytest configuration in the repository;
- one correction to its own review record, replacing a mistyped hash prefix with full hashes before pushing.

## Limitations

- The Goldfish and the Elephant are the same model family (Claude). The Goldfish were independent of the Elephant's context, not of the model.
- Static review only. No outcome above implies that the tests pass.
- The cost picture is incomplete (see above).
- n = 1.

## Addendum (Z0, 2026-12-28): later dimension-specific assessments

**Observation.** All four initial Goldfish reviews passed the implementation, with no blocking finding. A later **targeted craftsmanship** Goldfish then found:
- complexity violations above the baseline maxima: `apply` CC 34 and cognitive 42; `_valid` CC 17 and cognitive 14;
- duplicated validation rules.

It judged the ledger DOES NOT MEET BASELINE (CO-1, CO-2). A targeted **security** Goldfish found one material integrity issue (M1, the double iteration in `fold`) and an append/replay divergence (L1). The general-purpose reviews had not reported either.

**Reading.** The initial four were instructed against the brief's acceptance contract, which named no complexity limits. They found what they were asked to find. A review dimension that isn't asked for isn't reliably covered. This is one observation (n = 1, same model family), not a measured effect.

**Incremental cost and value per dimension:**

| Dimension | Sessions | Cost | Elapsed | Tokens (output / cache read / cache write) | Incremental value |
|---|---|---|---|---|---|
| Correctness (comprehension, 2× antagonistic, readiness) | 4 Claude | not captured | 4 min 10 s in parallel | not captured | GO; RO-1..RO-6 (untested rules); commit-order and environment gaps |
| Security (targeted) | 1 Claude | $0.73 | 3 min 34 s | 21,427 / 79,550 / 35,599 | M1 (material, fail-open integrity), L1 (material, poisoned log), L2–L5 |
| Craftsmanship (targeted) | 1 Claude | $0.90 | 4 min 12 s | 26,846 / 44,760 / 44,075 | CO-1, CO-2 (baseline violations), duplicated rules, two approved exceptions (E1, E2) |

Value is stated as the distinct findings each dimension alone contributed. The correctness Goldfish costs weren't captured, so there's no total and no per-finding cost.

**Policy consequence (Z0).** For future implementation increments, craftsmanship compliance is a **required acceptance dimension**, not an optional assessment after acceptance (craftsmanship baseline §6).

**Subsequent costs on 009b (brief phase, Codex), for comparison:**

| Session | Tokens |
|---|---|
| Round 1 correctness | 26,524 |
| Round 1 craftsmanship | 16,747 |
| Round 2 correctness | 18,135 |
| Round 2 craftsmanship | 18,476 |
| Round 3 correctness confirmation (owner-authorised exception) | 17,159 |
