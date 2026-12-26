# Theseus code craftsmanship contract

Status: DRAFT, **parked until Phase 1** by Z0's disposition (2026-12-26, ADR 0008). Blocked after two CHANGES reviews (`docs/reviews/craftsmanship-round{1,2}-codex.md`). Their unresolved findings are preserved unchanged and must be dispositioned when Phase 1 opens. Nothing here is in force. It applies from Phase 1. It adds no work to 008 (0A.R). Revised after `docs/reviews/craftsmanship-round1-codex.md`.

Craftsmanship is an architectural requirement of Theseus. Phase 1 code must be clean, readable, maintainable, robust and elegant. This contract separates two kinds of control:

- **A. Deterministic gates.** Z1 launches and observes them. A PR that misses one is refused.
- **B. Independent semantic review.** A structured, evidence-based review judges the qualities no tool can measure. It is done by a provider that wrote no part of the candidate.

**Numbers alone never establish elegance.** Passing every gate only means a candidate can now be reviewed. A candidate is admitted only when every Part A gate passes and Z1 accepts a complete Part B review with verdict GO (§5).

## 1. Authority

- **Policy.** Every quality configuration, threshold, rule list, exclusion, baseline rule and approved helper lives in `theseus-assurance` (`policy/public/quality/`). It changes only through architecture contract §8. Tightening a threshold counts as a change too, as does a baseline reset.
- **Exceptions.** The authoritative record is the exception entries in `docs/exceptions/` (a protected path, architecture contract §3). An entry counts only at the revision approved under §8, as recorded by the active assurance revision. Each entry names:
  - its rule and its file;
  - the finding's identity (§2.3);
  - its reason and its owner;
  - its expiry.

  Z1 refuses a candidate that depends on an expired exception. As architecture contract §8 requires, **a candidate that depends on any time-limited exception never receives success**.
- **Protected.** This contract is itself a protected path. The same change that approves it adds it to the protected-path list in architecture contract §3.
- **Baselines** are computed by Z1 from the PR's actual merge base, which must be the last admitted `develop` revision (the PR is up to date). They are never taken from an unmerged or merely green PR. Z1 keeps them in its evidence store.

## 2. Part A: deterministic gates

### 2.1 Where each gate runs

| Zone | Gates |
|---|---|
| **Z1, outside any candidate execution** | Tree and diff analysis (rename-aware); the suppression and exception match; the finding-identity comparison (§2.3); the duplicate-window comparison; the dependency comparison; `pip-audit` on the lock as inert data; frozen-test change flagging; module length; the test-form AST check; collection completeness; the coverage arithmetic on Z2a's raw data; review completeness (§5) |
| **Z2a, the candidate container** | Ruff (format and lint), Pyright, Import Linter, pytest with `coverage.py`. All run from the policy snapshot with explicit flags: `--isolated --config`, `--project`, `--rcfile`, `-c`, and `--noconftest` |
| **Z2b** | The hidden suite |

In every gate, candidate configuration has no effect. That covers `pyproject.toml` `[tool.*]`, `ruff.toml`, `setup.cfg`, `.coveragerc`, `pyrightconfig.json`, `.importlinter`, `conftest.py`, `pytest.ini`, plugin entry points, `.ignore` and `.gitignore`, and any result file the candidate writes. Candidate `conftest.py` files are not loaded. Shared fixtures live in test modules or in a policy-approved fixture module.

**When a gate is activated,** the same §8 change brings its own fixtures:
- a passing fixture;
- a fixture that fails only that gate;
- that fixture again with forged results and no-op configs (INV-01);
- an incomplete run;
- for test gates, cases showing that dropping a failing test or an uncovered module cannot improve the result.

These fixtures must pass before the first PR the gate applies to is admitted.

### 2.2 Whole-head gates (zero tolerance, clean at activation)

These are evaluated on the whole head tree, because a change can break code it does not touch:
- formatting (`ruff format --check`: no differences);
- Pyright (0 errors in the package);
- Import Linter and the architecture AST gates (0 violations, no cycles);
- security (the secret scan, Ruff `S` rules, `pip-audit`: 0 findings);
- the frozen accepted suite, the candidate's suite and the hidden suite (all pass);
- collection completeness (§2.4).

Each must be clean on the entry baseline when it is activated. There is no grandfathered debt.

### 2.3 Ratchet gates (no new findings)

**Lint.** Ruff with the policy rule set, pinned exactly in policy: `E`, `W`, `F`, `I`, `B`, `UP`, `SIM`, `C4`, `PT`, `N`, `RUF`, `ANN401`, `PLE`, `PLW0603`. Complexity uses `C901` and `PLR0911`, `PLR0912`, `PLR0913` and `PLR0915`, with limits of 10, 6, 12, 6 and 50.

**Module length.** A new module, or a module whose length increases, must have at most 400 physical lines (`wc -l`).

**Duplication.** Z1 normalises the code by stripping whitespace, comments, docstrings and blank lines. No window of **8 or more** consecutive normalised lines that touches a changed line may appear elsewhere in the head corpus.

**Finding identity.** A finding is identified by its rule, its path (after git rename detection), its enclosing qualified definition, and a hash of the normalised offending statement. Z1 computes the finding set on the merge base and on the head. **Any identity present on the head but not on the base is refused.** A flat total count is never enough: a new finding cannot hide behind a removed one.

**Boundary fixtures.** For each numeric cutoff, a fixture at the limit passes and one at limit + 1 is refused.

### 2.4 Tests and coverage

**Collection completeness.** Z1's AST scan of the policy test roots lists every test function. Pytest's collected node IDs must include all of them, and the frozen suite must be collected in full. Zero skips or xfails are allowed unless excepted (§3). A missing or partial collection is a FAIL.

**Coverage.** Coverage is measured in Z2a under policy configuration: branch on, `source` set to the package, unimported files included, and no exclusion lines. Z1 then computes the results from the raw data and its own diff:

| Measure | Definition | Threshold |
|---|---|---|
| Changed statements | Statements on lines added or modified in base to head | `100 × covered ≥ 95 × total`, if the total > 0 |
| Changed branches | Arcs whose source is a changed line with two or more possible exits | `100 × covered ≥ 90 × total`, if the total > 0 |
| Total | The package's combined statement and branch percentage, in integer basis points, rounded down | ≥ 9000 and ≥ the baseline |

- A total of 0 is recorded as **verified empty** from Z1's diff.
- Missing coverage data for any measured file is a FAIL. It is never treated as empty.

**Test form** (Z1 AST check):
- Every test calls `assert`, `pytest.raises` or a policy-listed helper (approved helpers are resolved by qualified name).
- There are no constant assertions.
- There are no new `skip`, `skipif`, `xfail` or `importorskip` markers or calls.

Presence is necessary, not sufficient. Test strength per PR is judged in Part B (§4, "Test design").

**Frozen tests.** Z1 flags any edit to, deletion of, or loosening of a frozen accepted test. It is admitted only with an explicit reviewer finding that accepts it (architecture contract §6–§7, INV-08).

**Mutation testing** runs per release, as architecture contract §6 schedules, with `mutmut` pinned in the lock:
- The population is every mutant generated for `domain` and `application` at the release revision.
- Score = killed ÷ (total − invalid), where invalid means the mutant does not import or compile, recorded separately. A timeout under the policy limit counts as killed.
- Any incomplete run is a FAIL. Zero mutants is "verified empty" only if Z1 finds no eligible functions.
- Threshold: at least 80 %, and every survivor is listed in the release review.

### 2.5 Dependencies

- Runtime dependencies are `[project].dependencies`. Development dependencies are the dependency groups.
- Z1 compares the declared runtime requirements and the lock, on base and head.
- A new runtime requirement, declared or locked, needs an approved exception. A requirement in the declared list but missing from the lock is a FAIL.

### 2.6 Suppressions

- `noqa` has no effect: Ruff runs with `--ignore-noqa`.
- Type-ignore comments have no effect: Pyright runs with `enableTypeIgnoreComments = false`.
- The coverage configuration has no exclusion lines.
- Z1 records every suppression (`noqa`, `type: ignore`, `pyright: ignore`, `pragma`, `nosec`, `skip` and `xfail` markers, and file-level disables) by finding identity (§2.3). A suppression is refused if it is new, or moved to cover a different identity, unless it matches an approved exception entry.

## 3. Protections against gaming

| Risk | Protection |
|---|---|
| Unauthorised or moved suppressions | §2.6: matched by identity, not by count |
| A new violation replacing an old one | §2.3: identity comparison against the merge base |
| Excluding code or tests from measurement | Only policy defines roots. Unimported files count. Collection completeness, and missing data, are a FAIL (§2.4) |
| Meaningless tests | The test-form check, the frozen and hidden suites, mutation testing per release, and the Part B test-design row with a cited behavioural fault |
| Reshaping code to pass a metric | The Part B review sees every changed definition and must accept new boundaries |
| Unnecessary abstractions | Signals reported to the reviewer (below) |
| Changing gates, thresholds, exceptions or baselines | All of them are policy or protected paths, under §8. A candidate PR touching them is refused |
| Drift over time | Thresholds and baselines move only under §8, and every accepted increment's record is kept (§6) |

The abstraction signals that Z1 lists for the reviewer:
- new modules;
- new classes, ABCs and Protocols;
- functions whose body only forwards their arguments;
- new runtime dependencies;
- the changed-definition list.

They never refuse a PR on their own. Each one needs a justification in the PR that the reviewer accepts. A single-use helper that clarifies a difficult operation is acceptable.

## 4. Part B: the structured review

**Who reviews.**
- The reviewer is a provider that wrote no part of the candidate, chosen by the roster (`OPERATING.md:9–13`).
- Z1 launches the reviewer, records its identity, and captures the verdict from the reviewer's own output (architecture contract §5).
- Hidden-suite quarantine is governed separately, by architecture contract §8.3.

**What the reviewer receives:** the brief, the diff, the changed-definition list, the abstraction signals, and Z1's quality report.

**The review record has one row per criterion.** Each row gives:
- a rating: **meets**, **concern** or **blocking**;
- `file:line` evidence;
- a one-sentence reason.

| Criterion | The question |
|---|---|
| Single responsibility and cohesion | Does each module, class and function have one reason to change? |
| Open/closed, Liskov, interface segregation, dependency inversion | Do the abstractions follow the ports in architecture contract §4? Are interfaces as small as their callers need? |
| Coupling | Does a change here force a change elsewhere? Are dependency directions respected in spirit, not only by Import Linter? |
| DRY | Is knowledge duplicated, even where the text differs? |
| KISS and YAGNI | Is there a simpler design that meets the brief? Is anything built for an unstated need? |
| Abstraction quality | Is each abstraction earned, by real uses or by a boundary in architecture contract §4? Is each signal from §3 justified? |
| Domain expressiveness | Do names and types say what the brief says? Are invalid states unrepresentable where that is cheap? |
| Readability | Can a new reader follow the main path unaided? Do comments explain why, not what? |
| Robustness | Are failures typed and handled at the right layer? Are external effects bounded, and partial states impossible? |
| Test design | Do the tests check behaviour, not implementation, and fail for one reason? For each new behaviour, cite a meaningful fault the tests would catch. Is every frozen-test change accepted or rejected explicitly? |

## 5. Review admission (Z1)

Z1 withholds success unless **every** one of these holds:
- Every row is present, with a rating, evidence and a reason.
- Every **concern** is either resolved by a later commit within the reviewed range or accepted with a written reason.
- Every abstraction signal and every frozen-test change has an explicit disposition.
- There is no **blocking** row, and the verdict is GO.

A GO that is inconsistent with its rows is refused. The full review record is stored, bound by the architecture contract §5 binding, and its digest goes into the quality record.

- The coder may not answer a finding by changing a threshold. That is a §8 change, made separately.
- Role rotation and the repair limit (two CHANGES rounds, then `blocked`) are unchanged.

## 6. Quality evidence

For every admitted increment, Z1 stores a **quality record** in the hash-chained evidence store. It is bound like gate receipts (architecture contract §5) and holds:
- every gate's raw output digest, value, threshold and baseline;
- the new and removed finding identities;
- the suppressions and exceptions used;
- the coverage measures, with their numerators and denominators;
- the abstraction signals and their dispositions;
- the full review record's digest.

It is kept for the life of the project and is the next baseline's input. There is no separate database or dashboard.

## 7. Phase 1 entry criteria (craftsmanship)

In addition to the Phase 0A and 0B exit tags:

1. Z0 has approved this contract, and it is a protected path (§1).
2. The quality policy has been approved under §8: the configuration, pinned rule lists, thresholds, roots, approved helpers, an empty exception set and the review template.
3. Every gate active on day one passes its activation fixtures (§2.1) and its boundary fixtures (§2.3), in the 0A.R runner, on the entry baseline.
4. The review-admission check (§5) refuses these negative fixtures and accepts a complete one:
   - a missing row;
   - a row without evidence;
   - an unresolved concern;
   - an unaddressed signal;
   - a GO with a blocking row.
5. One trial review, with the template, by a provider that did not write the fixture.

## 8. Minimum toolchain, by stage

Each tool is activated in the same §8 change as its fixtures, and before the first PR it applies to.

| Stage | Adds |
|---|---|
| 0A.R (008, unchanged) | Nothing. Ruff lint, pytest and the secret scan are already there |
| Before Phase 1 (0A.2–0A.8, with the planned gates) | Ruff format and Pyright (already in architecture contract §6); `pip-audit` (already in §6); the Z1 standard-library checks: suppressions, finding identity, test form, collection completeness, module length, duplicate windows, dependency comparison, review admission |
| When `src/theseus` exists | Import Linter (§6); the Ruff complexity rules |
| When there is product code | `coverage.py` and Z1's changed-line arithmetic (§6 "coverage floor") |
| When the domain state machine exists | Hypothesis properties (§6) |
| Per release | `mutmut` (§6 "mutation testing"); the duplicate-window comparison also runs on the whole corpus |

These are excluded unless a later reviewed need appears:
- hosted quality platforms and dashboards;
- additional databases;
- `pylint`, `radon` and other linters that overlap Ruff;
- maintainability-index and cognitive-complexity scores.

Every tool is pinned in the gate image lock and installed offline, as in 0A.R.
