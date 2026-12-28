# 009b code review — Craftsmanship, round 1

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`) over a scratch input folder: brief, approval record, baseline (d13eabe), candidate diff c761677..3214fca, the commit-order log, the candidate files in full and `ledger.py` (fb781b7) as the referenced read-only contract. Inclusion of `ledger.py` goes beyond the brief's list of review materials and is disclosed here. Commands run (audited): four read-only `ls`/`cat`/`grep`/`sed` calls. Tokens: 22,896. Started 2026-12-28T22:30:26Z; an earlier launch at about 21:46Z stalled waiting on stdin, produced no review, and was stopped (logs kept in evidence under `aborted-stdin/`). Evidence: `~/theseus-evidence/codex-logs/codex-009b-code-r1/`. Recorded verbatim below; the operator did not filter it.

---

## Metrics table

Manual static estimates using baseline §5. **Bold** indicates a production metric above target. No production function exceeds a maximum.

Logical lines exclude docstrings, comments and blank lines. Comprehension clauses count toward cyclomatic complexity. For cognitive complexity, I conservatively count comprehension loops and filters as nested flow. Nesting depth counts statement blocks as specified.

### Production — `files/policy.py`

| Function | Line | Logical lines | Cyclomatic | Cognitive | Depth | Params |
|---|---:|---:|---:|---:|---:|---:|
| `_in_range` | 56 | 1 | 2 | 1 | 0 | 2 |
| `PolicyConfig.__post_init__` | 68 | 3 | 3 | 3 | 2 | 0 |
| `_control_error` | 147 | 8 | **7** | **9** | 1 | 3 |
| `_read_controls` | 160 | 10 | 4 | 7 | 2 | 2 |
| `_role` | 178 | 1 | 1 | 0 | 0 | 1 |
| `_charge` | 183 | 7 | 5 | 5 | 1 | 2 |
| `_charges` | 194 | 2 | 4 | 4 | 0 | 1 |
| `_attempts` | 204 | 2 | 4 | 4 | 0 | 2 |
| `_evaluation` | 210 | 5 | 5 | 5 | 0 | 3 |
| `evaluate` | 225 | 4 | 2 | 1 | 1 | 3 |
| `_approved` | 238 | 4 | 5 | 4 | 1 | 1 |
| `_terminal` | 249 | 7 | 4 | 3 | 1 | 3 |
| `_hold` | 262 | 7 | 4 | 3 | 1 | 2 |
| `_last_exit` | 273 | 2 | 3 | 3 | 0 | 2 |
| `_launch` | 279 | 10 | **6** | 6 | 1 | 1 |
| `decide` | 293 | 14 | **6** | 5 | 1 | 3 |
| **Target ceiling** | | **25** | **5** | **7** | **2** | **4** |
| **Maximum** | | **40** | **8** | **10** | **3** | **5** |

- `files/policy.py:150–157` — `_control_error` combines three exact-class guards with three conditional expressions. Its complexity is justified by the compact control vocabulary.
- `files/policy.py:281–290` — `_launch` directly implements the five launch rows.
- `files/policy.py:297–310` — `decide` preserves visible precedence through five guard clauses. Further extraction would weaken readability.

**Module length:** `files/policy.py:1–310` is 310 physical lines, ten above target and below the 400-line cohesion assessment threshold. Cohesion is satisfactory. No exception is required.

### Test helpers — `files/test_policy.py`

These estimates are informational. Baseline §5 explicitly exempts tests from production limits.

| Helper | Line | Logical lines | Cyclomatic | Cognitive | Depth | Params |
|---|---:|---:|---:|---:|---:|---:|
| `_result` | 61 | 3 | 2 | 1 | 1 | 1 |
| `_closes` | 68 | 1 | 3 | 2 | 0 | 3 |
| `projection` | 72 | 20 | 7 | 13 | 3 | 2 |
| `synthetic_capacity_state` | 107 | 1 | 1 | 0 | 0 | 1 |
| `counts` | 116 | 1 | 1 | 0 | 0 | 1 |
| `assert_rejected` | 123 | 3 | 1 | 0 | 0 | 4 |
| `_before_after` | 319 | 2 | 2 | 1 | 0 | 2 |
| `import_findings` | 388 | 10 | 12 | 20 | 3 | 1 |

`projection` and `import_findings` have the highest reading cost. Both remain understandable within their respective fixture and AST-probe responsibilities. Their complexity does not require an exception.

## Structure

| Baseline | Assessment |
|---|---|
| §1 Hexagonal boundaries | Pass. `files/policy.py:13–18` imports only permitted modules and public ledger types. No routing dependency, I/O, clock, randomness, provider logic or ledger operation. |
| §2 Explicit dependencies | Pass. `files/policy.py:20–28,61–71,225–232,293–310` exposes the required inputs explicitly, uses immutable constants and validates configuration at construction. |
| §3 Typed domain state | Pass. `files/policy.py:31–141` uses enums, frozen dataclasses and a closed decision union. Functions and fields are annotated. Temporary counting collections remain internal. Expected control failures return typed rejections. |
| §4 Design balance | Pass with recommendations below. The decision helpers represent cohesive groups of rows. There are no speculative ports, registries or policy interpreters. |
| §5 Complexity | Pass. Three production functions exceed individual targets, all within maxima. No exception requested or granted. |

**Cohesion and readability.** The module has one coherent responsibility. Control validation, counting and decision selection are readily distinguishable. `_role` centralizes the required ledger conversion. `_charge` centralizes outcome accounting. `_terminal`, `_hold` and `_launch` preserve the specification's vocabulary and ordering without artificial per-row fragmentation.

The module docstring (`files/policy.py:1–11`) states the ledger precondition clearly. The decision-helper docstrings provide useful traceability to the brief. The public evaluation contract could document its counting semantics more fully.

The fixture notation (`files/test_policy.py:72–104`) makes histories concise while keeping the expected decisions visible. The separately named synthetic helper (`files/test_policy.py:107–113`) clearly distinguishes capacity boundaries from ordinary projections.

The candidate log establishes tests first (`edb8c4f`), followed by production (`3214fca`). The interval contains only the two authorized files.

## BLOCKING

**B1 — P12 uses the implementation as its own expected evaluation.**

`files/test_policy.py:432–441`, specifically lines 437–438.

The first `evaluate` result becomes the expected value for the second invocation. A consistently incorrect evaluation passes this comparison. The approved brief explicitly requires literal expected values (`brief.md:150`) and the same literal result twice for both functions (`brief.md:168`).

The narrow repair is to compare both evaluations against an independently written literal:

```python
expected = Evaluation(
    paused=False,
    repair_used=1,
    failover_used=0,
    failover_limit=4,
    attempts_in_step=0,
    max_step_attempts=0,
)
assert evaluate(facts, controls, CONFIG) == expected
assert evaluate(facts, controls, CONFIG) == expected
```

This is a test-oracle craftsmanship defect against an explicit acceptance requirement. It requires no production restructuring.

## SHOULD-FIX

**S1 — Repeated scanning in attempt aggregation.**

`files/policy.py:204–207`.

`charged.count(step.step)` scans the complete attempt list for every step. For *S* steps and *A* charged attempts, this costs O(S × A), potentially quadratic in history length.

Accumulate counts by step in one pass using a local typed dictionary, then emit counts in step order. This preserves the current division of responsibilities and the single classification rule. The brief specifies no performance maximum, so this is non-blocking.

**S2 — Document the two attempt-count lifetimes.**

`files/policy.py:97–104,225–232`.

`Evaluation` has no class docstring, and `evaluate` does not explain that `attempts_in_step` describes the last step while `max_step_attempts` covers the entire history. This distinction determines whether historical exhaustion overrides approval. A short contract docstring would make the public API safer to consume without consulting the brief.

## NIT

**N1 — Redundant representation-based assertion.**

`files/test_policy.py:144–150`.

The exact four-element expected sequence already rejects constant decisions and verifies distinct outcomes. The additional `repr` uniqueness assertion introduces an unnecessary dependency on textual representation. Remove it.

**N2 — Improve naming of the attempt accumulator.**

`files/policy.py:206–207`.

`charged` contains step numbers. `charged_steps` would make the aggregation easier to read if the current implementation remains.

## Verdict

The production design satisfies baseline §§1–5 without a complexity exception. The required P12 literal evaluation oracle is missing, which prevents acceptance in this round.

Static review only. No code or tests were executed. Executable verification and assurance admission remain pending.

VERDICT: CHANGES