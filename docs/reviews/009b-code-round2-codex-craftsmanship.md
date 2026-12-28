# 009b code review — Craftsmanship, round 2

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`) over a scratch input folder: brief, approval record, baseline (d13eabe), implementation diff c761677..5188be0, repair diff 600cad0..5188be0, commit-order log, candidate files in full, the round-1 report for this dimension, and `ledger.py` (fb781b7) as the referenced read-only contract (disclosed). Commands run (audited): three read-only `ls`/`cat`/`grep`/`sed`/`wc` calls. Tokens: 23,237. Run 2026-12-28T22:32:28Z–22:33:21Z (both in parallel). Evidence: `~/theseus-evidence/codex-logs/codex-009b-code-r2/`. Recorded verbatim below; the operator did not filter it.

---

## Round 1 disposition

| Finding | Disposition | Evidence |
|---|---|---|
| B1 — P12 self-referential evaluation oracle | **Resolved** | `files/test_policy.py:435–442` constructs an independent literal `Evaluation` and checks both invocations against it. |
| S1 — Repeated scanning in attempt aggregation | **Resolved** | `files/policy.py:212–218` accumulates charges in a typed dictionary, then returns counts in step order. |
| S2 — Document attempt-count lifetimes | **Resolved** | `files/policy.py:98–105,239–243` documents both lifetimes, historical exhaustion and the evaluation rejection contract. |
| N1 — Representation-dependent assertion | **Resolved** | `files/test_policy.py:137–149` retains the exact lifecycle sequence and removes the `repr` assertion. |
| N2 — Attempt accumulator naming | **Resolved** | `files/policy.py:214–218` replaces `charged` with `per_step` and identifies the loop variable as `step_number`. |

All five round-one craftsmanship findings are resolved.

## Repair regression assessment

**No regression identified by static inspection.**

- **Attempt aggregation** (`files/policy.py:202–233`). Every charge originates from an assignment associated with a ledger step. Initializing every step to zero preserves uncharged steps. Incrementing only `_Charge.attempt` preserves classification. Returning counts in ledger order preserves the last-step and historical-maximum calculations, including empty history. Aggregation now takes O(S + C) time for S steps and C classified outcomes, under ordinary dictionary complexity assumptions.
- **P1** (`files/test_policy.py:137–149`). Removing representation uniqueness preserves the stronger exact-sequence oracle.
- **P5** (`files/test_policy.py:225–247`). The added timeout history exercises pause invariance with nonzero attempt counts. The comparison of complete evaluations after normalizing `paused` also covers the historical maximum.
- **P12** (`files/test_policy.py:432–455`). The literal evaluation correctly accounts for one CHANGES verdict, one granted failover, zero consumed failovers and zero attempts. Both provider histories preserve the same provider repetition pattern under renaming and independently require `Launch(CODER, 3)`.
- **Bookkeeping** (`repair.diff`, `candidate-log.txt`). The changes record round two and pending verification and admission. The implementation remains confined to the two authorized policy files. The log establishes tests first, production second, then the single repair.

## Baseline §§1–4

| Section | Assessment | Evidence |
|---|---|---|
| §1 Rings and purity | Pass | `files/policy.py:1–18,186–233,308–325`. Only permitted imports and read-only ledger types. No routing dependency, external operations, provider selection or ledger execution. |
| §2 Explicit dependencies | Pass | `files/policy.py:20–28,61–71,236–247,308–325`. Explicit inputs, immutable constants and frozen configuration validated at construction. |
| §3 Strict typing and frozen values | Pass | `files/policy.py:31–149,155–180,202–247`. Annotated functions and fields, closed enums, frozen records and typed outcomes. Mutable counting structures remain internal. No `Any` or untyped record crosses the boundary. |
| §4 Design balance | Pass | `files/policy.py:155–233,253–325`. Cohesive validation, classification, aggregation and decision helpers. No speculative interfaces, duplicated accounting rules or artificial per-row decomposition. |

### Cohesion, naming and documentation

The module has a coherent responsibility. `_role` centralizes ledger role conversion, `_charge` owns outcome classification, and `_charges` owns assignment association. The repaired `_attempts` remains focused on aggregation.

`_terminal`, `_hold` and `_launch` expose meaningful groups of decision rows. `decide` retains readily inspectable precedence.

The module precondition (`files/policy.py:8–10`), configuration contract (`:63–71`), evaluation lifetimes (`:99–105`) and decision-helper docstrings (`:267,278,295`) provide useful guidance without introducing another representation of the decision table.

## Baseline §5 — Production metrics

Manual static measurements for `files/policy.py`. Logical lines exclude docstrings, comments and blanks, with wrapped statements counted once. As in round one, cognitive estimates conservatively count comprehension loops and filters as nested flow. Depth counts statement blocks.

Bold values exceed a target. No value exceeds a maximum.

| Function | Lines | Logical lines | Cyclomatic | Cognitive | Depth | Params |
|---|---|---:|---:|---:|---:|---:|
| `_in_range` | 56–58 | 1 | 2 | 1 | 0 | 2 |
| `PolicyConfig.__post_init__` | 68–71 | 3 | 3 | 3 | 2 | 0 |
| `_control_error` | 155–165 | 8 | **7** | **9** | 1 | 3 |
| `_read_controls` | 168–180 | 10 | 4 | 7 | 2 | 2 |
| `_role` | 186–188 | 1 | 1 | 0 | 0 | 1 |
| `_charge` | 191–199 | 7 | 5 | 5 | 1 | 2 |
| `_charges` | 202–209 | 2 | 4 | 4 | 0 | 1 |
| `_attempts` | 212–218 | 5 | 5 | 5 | 2 | 2 |
| `_evaluation` | 221–233 | 5 | 5 | 5 | 0 | 3 |
| `evaluate` | 236–247 | 4 | 2 | 1 | 1 | 3 |
| `_approved` | 253–261 | 4 | 5 | 4 | 1 | 1 |
| `_terminal` | 264–274 | 7 | 4 | 3 | 1 | 3 |
| `_hold` | 277–285 | 7 | 4 | 3 | 1 | 2 |
| `_last_exit` | 288–291 | 2 | 3 | 3 | 0 | 2 |
| `_launch` | 294–305 | 10 | **6** | 6 | 1 | 1 |
| `decide` | 308–325 | 14 | **6** | 5 | 1 | 3 |
| **Target ceiling** | | **25** | **5** | **7** | **2** | **4** |
| **Maximum** | | **40** | **8** | **10** | **3** | **5** |

The three functions above individual targets retain defensible cohesion.

- `_control_error` (`files/policy.py:155–165`) keeps the three exact-class checks and their corresponding rejection conditions together.
- `_launch` (`files/policy.py:294–305`) directly represents the five launch rows.
- `decide` (`files/policy.py:308–325`) keeps precedence visible through ordered guards.

The repaired `_attempts` reaches the cyclomatic and nesting targets while eliminating the repeated scan.

**Module length:** 325 physical lines (`files/policy.py:1–325`), above the 300-line target and below the 400-line cohesion assessment threshold. The additional documentation and aggregation logic preserve cohesion.

No complexity exception is required.

## Test oracle quality

The suite remains readable and appropriately independent of production decision logic.

- P1–P4 (`files/test_policy.py:137–220`) use explicit lifecycle decisions, budget boundaries and historical exhaustion cases.
- P5–P7 (`:225–297`) exercise pause invariance, rejection reasons and indexes, and overlapping decision conditions.
- P8 (`:302–343`) independently enumerates literal charge deltas for every role/outcome combination.
- P9–P10 (`:349–373`) distinguish synthetic capacity states from ordinary histories and check configuration bounds and immutability.
- P11 (`:378–426`) includes positive and negative controls for the import probe.
- P12 (`:432–455`) now has independent literal expectations for both public functions, reconstructed input snapshots and matched provider-renaming histories.

The fixture builder (`:72–104`) and AST probe (`:388–404`) remain the most involved test helpers. Their responsibilities are clear, and production complexity limits do not apply to tests.

## Findings

**BLOCKING:** None.

**SHOULD-FIX:** None.

**NIT:** None.

## Acceptance

Craftsmanship satisfies baseline §§1–5 at candidate `5188be0`. The single repair resolves all round-one craftsmanship findings without an identified regression.

Static review only. No repository code, tests, linters or builds were executed. Executable verification and assurance admission remain pending. This verdict covers craftsmanship only.

VERDICT: GO