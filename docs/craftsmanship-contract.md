# Theseus code craftsmanship contract

Status: DRAFT, for independent review and then human approval. It applies from Phase 1. It adds no work to 008 (0A.R).

Craftsmanship is an architectural requirement of Theseus. Phase 1 code must be clean, readable, maintainable, robust and elegant. This contract separates two kinds of control:

- **A. Deterministic gates.** Z1 runs them and records the numbers. A PR that misses a threshold is refused.
- **B. Independent semantic review.** A provider that wrote no part of the candidate judges the qualities no tool can measure.

Numbers alone never establish elegance. Passing every gate only means the candidate can now be reviewed. It never means the candidate is accepted. A candidate is admitted only when every gate in Part A passes and the Part B review is GO.

## 1. Where authority lives

- Every quality configuration, threshold, exclusion and exception lives in `theseus-assurance`, under the policy (`policy/public/quality/`). It changes only through architecture contract §8.
- Gates run in Z2a, from the policy snapshot, with explicit config flags. Examples: `ruff --isolated --config /policy/...`, `pyright --project /policy/...`, `coverage --rcfile=/policy/...` and `lint-imports --config /policy/...`.
- These candidate files have no effect on any gate: `pyproject.toml` `[tool.*]`, `ruff.toml`, `setup.cfg`, `.coveragerc`, `pyrightconfig.json`, `.importlinter`, `conftest.py`, `pytest.ini`, `.ignore` and `.gitignore`. This is the 0A.R rule, INV-01, extended to every gate.
- Baselines are taken from the last admitted `develop` revision. They are kept in Z1's evidence store, never in the candidate.

## 2. Part A: deterministically enforced, per PR

Each threshold applies to the PR's changed code. Existing debt is listed in a baseline, and that list may only shrink.

| Property | How it is measured | Per-PR threshold |
|---|---|---|
| Formatting | `ruff format --check` | No differences |
| Linting | Ruff with the policy rule set: E, W, F, I, B, UP, SIM, C4, PT, N, RUF, PL subset, S | No new findings |
| Typing | Pyright: strict for `domain` and `application`, standard for `adapters` and `composition`. `enableTypeIgnoreComments = false` | 0 errors. No `Any` in a public signature in `domain` or `application` |
| Architecture | Import Linter contracts from architecture contract §4, plus its AST gates | 0 violations. No import cycles |
| Complexity | Ruff limits: C901 ≤ 10, PLR0912 branches ≤ 12, PLR0913 arguments ≤ 6, PLR0915 statements ≤ 50, PLR0911 returns ≤ 6. Z1 counts module length | No new or changed function over a limit. No new or changed module over 400 lines |
| Duplication | `pylint --disable=all --enable=duplicate-code`, with `min-similarity-lines = 8` and comments, docstrings and imports ignored | No new duplicate block |
| Coverage | `coverage.py` with branch coverage, measured by Z1 in Z2a from policy config. Changed lines come from Z1's own base-to-head diff | Changed executable lines in `src/` ≥ 95 % branch coverage. Total coverage ≥ 90 % and not below the baseline |
| Test strength | `mutmut` on the changed `domain` and `application` modules, within a fixed time bound | Mutation score ≥ 80 %. Every survivor is listed for the reviewer |
| Test form | Z1-side AST check | Every test asserts something: `assert`, `pytest.raises` or an approved helper. No `assert True` or constant assertions. No new `skip` or `xfail`. Frozen tests are not loosened (architecture contract §6) |
| Security | The secret scan, Ruff S rules, and `pip-audit` against a pinned advisory snapshot (lock file read as data) | 0 findings |
| Behaviour | The frozen accepted suite, the hidden suite in Z2b, and Hypothesis properties once the domain state machine exists | All pass |
| Dependencies | Z1 compares the base and head lock files | No new runtime dependency without an approved exception |

A gate that cannot run, or cannot be measured, counts as a FAIL (0A.R rule). It never counts as a skip.

## 3. Protections against gaming

| Risk | Protection |
|---|---|
| Unauthorised suppressions: `noqa`, `type: ignore`, `pyright: ignore`, `pragma: no cover`, `nosec`, `skip`, `xfail`, or file-level disables | Ruff runs with `--ignore-noqa`. Pyright runs with type-ignore comments disabled. The coverage config has no exclusion lines. Z1 counts every suppression token with `tokenize`, in both base and head. Any new one is refused unless it is listed in the exception ledger with a reason, an owner and an expiry date (0A.6) |
| Excluding code from measurement | Only the policy defines exclusions, as path globs. If new code appears outside the measured roots, it is reported. If it is executable, it is refused |
| Splitting or reshaping code to pass a metric | The quality report shows the reviewer every function that crossed a threshold in either direction, with LOC and call-graph deltas. Part B checks whether the split is genuine |
| Meaningless tests that raise coverage | The test-form check, the mutation score, and the frozen and hidden suites. Part B judges test design |
| Unnecessary abstractions | Z1 reports these signals: new modules; new ABCs or Protocols with one implementation; new indirection layers (functions that only forward); new dependencies. None of them refuses a PR by itself. Each must be justified in the PR and accepted in Part B |
| Changing the gate configuration | Config is policy. A candidate PR touching a protected path is refused. A policy change needs §8: an independent review and Z0's signed approval. Any baseline reset needs the same |
| Silent weakening of a metric over time | Thresholds only tighten without §8. Baselines only shrink. Every accepted increment's numbers are kept (§5) |

## 4. Part B: independent craftsmanship review

The reviewer comes from a provider that wrote no part of the candidate. They are chosen by roster rotation (OPERATING.md and architecture contract §5). Z1 launches them, and they receive the brief, the diff and Z1's quality report. Their verdict is captured from their own output.

Every review includes this table, one row per criterion. Each row has a rating of **meets**, **concern** or **blocking**, plus evidence: `file:line` references and a one-sentence reason. A "meets" with no evidence counts as not reviewed, and the review is incomplete.

| Criterion | The question |
|---|---|
| Single responsibility, cohesion | Does each module, class and function have one reason to change? |
| Open/closed, Liskov, interface segregation, dependency inversion | Do the abstractions follow the ports in architecture contract §4? Are interfaces as small as their callers need? |
| Coupling | Does a change here force a change elsewhere? Are the dependency directions respected in spirit, not only by Import Linter? |
| DRY | Is knowledge duplicated, even where the text differs? |
| KISS, YAGNI | Is there a simpler design that meets the brief? Is anything built for a need the brief does not state? |
| Abstraction quality | Is each abstraction earned by at least two real uses, or by a boundary in architecture contract §4? |
| Domain expressiveness | Do names and types say what the brief says? Are invalid states unrepresentable where that is cheap? |
| Readability | Can a new reader follow the main path without help? Do comments explain why, not what? |
| Robustness | Are failures typed and handled at the right layer? Is every external effect bounded, and are partial states impossible? |
| Test design | Do the tests check behaviour, not implementation? Does each fail for one reason? Do they cover the edges the brief implies? Are mutation survivors explained? |

The rules:

- Any **blocking** row makes the verdict CHANGES. A **concern** must be fixed, or accepted with a written reason in the review.
- Metric results are evidence for Part B, never a substitute for it. The reviewer must not rate a row "meets" only because a gate passed.
- The coder may not rebut a finding by changing a threshold. That is a §8 policy change, made separately.
- Role rotation is unchanged. The repair limit is unchanged: two CHANGES rounds, then `blocked`.

## 5. Evidence for every accepted increment

For each admitted increment, Z1 stores a **quality record** in the hash-chained evidence store. It uses the same binding as gate receipts (architecture contract §5). The record holds:

- every gate's value, threshold and delta against the baseline
- the suppression and exception ledger as used
- coverage and mutation summaries
- the abstraction signals
- the digest of the Part B review record

The record is kept for the life of the project. It is the input to the next increment's baseline. There is no separate database or dashboard.

## 6. Phase 1 entry criteria (craftsmanship)

Phase 1 may start only when all of the following hold, in addition to the Phase 0A and 0B exit tags:

1. Z0 has approved this contract.
2. The quality policy is in `theseus-assurance`, approved under §8: the configurations, thresholds, exclusions, an empty exception ledger, and the Part B template.
3. Every Part A gate that applies on day one runs in the 0A.R runner. Each has non-vacuous tests: a compliant fixture passes; a violating fixture is refused for the specific reason; removing that one control in the replica admits the violating fixture. A candidate copy of the gate's config must have no effect.
4. The suppression counter and the test-form check have the same three tests.
5. The baseline is recorded from the admitted `develop` revision at entry.
6. One dry-run review of a small fixture PR has been done with the Part B template, by a provider that did not write the fixture.

## 7. Minimum toolchain, by stage

| Stage | Adds | Already present |
|---|---|---|
| 0A.R (008, unchanged) | Nothing | Ruff (lint), pytest and the secret scan, in Z2a |
| Before Phase 1 (0A.2–0A.8, alongside the planned gates) | Ruff format; Pyright; `coverage.py`; `pip-audit` (already in the contract); the suppression counter and test-form check (standard library, in the runner) | — |
| When `src/theseus` exists | Import Linter; the Ruff complexity rules; Z1's changed-line coverage; Hypothesis | — |
| When `domain` exists | `mutmut` on changed modules; `pylint` limited to `duplicate-code` | — |

These are excluded unless a later reviewed need appears: hosted or self-hosted quality platforms, dashboards, extra databases, more linters overlapping Ruff, and cognitive-complexity or maintainability-index scores. Every new tool is pinned in the gate image lock, offline, as for 0A.R.
