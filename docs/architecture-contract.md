# Theseus architecture contract

Status: DRAFT, for independent review and then human approval. Once approved, changing this file follows the assurance-policy change process (section 7).

This contract is binding on every contributor, human or agent, and is enforced by the assurance harness, not by prompting. Where a rule cannot be fully machine-checked, it says so and names the semantic review that covers it.

## 1. Scope

Theseus is a provider-neutral, long-horizon coding framework. It decides who codes, who reviews and what is admitted. No large language model, local model or orchestration library is a mandatory dependency (INV-10). Project-specific code, data or credentials never enter this repository.

## 2. Trust zones

| Zone | What runs there | Holds | Must never hold |
|---|---|---|---|
| Z0 Human researcher | Approval of requirements, this contract, the invariants, exceptions and every assurance-policy change | GitHub owner account | — |
| Z1 Assurance controller | The runner from the private `theseus-assurance` repository, at an approved revision, under its own operating-system user | The GitHub App private key; read access to policies and the hidden acceptance suite | Candidate code execution of any kind |
| Z2 Candidate verification environment | One candidate revision, built and tested in a disposable container | A read-only copy of the candidate and of the approved policy configuration, injected by Z1 | Network access, GitHub or provider credentials, the App key, write access to anything Z1 reads afterwards except a size-capped, schema-validated result file |
| Z3 Coding and review agents | Claude, Codex, Gemini, local models, each in its own sandbox | Their own provider session, a worktree of the public repository | GitHub credentials, the App key, access to `theseus-assurance`, push rights |
| Z4 GitHub | Branch protection on `develop` and `main` | Required check from the Theseus Assurance App only; required pull request | — |

Rules:
- Z1 never imports, sources or executes anything from the candidate. It reads only Z2's result file, and treats it as untrusted data.
- Z2 is created fresh for each verification and destroyed afterwards. Nothing from one run reaches the next.
- Hidden acceptance tests run inside Z2 only, mounted at a per-run random path, after the public gates have passed. Residual risk: candidate code executing in Z2 could read them at run time. It cannot exfiltrate them (no network, disposable environment, capped result), and an AST gate (section 5) forbids framework code from reading paths outside its own package and its declared inputs.
- Agents hand work over only as git bundles or pull requests. They never publish statuses, merge or push protected branches.

## 3. Repositories

| Repository | Visibility | Contents | Who can change it |
|---|---|---|---|
| `Theseus` | Public | Framework source, ordinary tests, briefs, reviews, this contract, the invariants | Pull requests, independently reviewed, admitted by Z1, merged by Z0 |
| `theseus-assurance` | Private | Runner, policy configuration (Import Linter contracts, ruff, pyright, coverage floor, gate list), hidden acceptance suite, per-invariant tests | Z0 only. Agents may draft changes, which Z0 applies after review |

The `Makefile` and tests in `Theseus` are for contributors' convenience. They are advisory. Admission uses only the policies in `theseus-assurance` at the approved revision named in the receipt (INV-13).

## 4. Source layout and dependency direction

```
src/theseus/
├── domain/          execution, policy, provenance, budgets
├── application/     ports, orchestration, routing, recovery, admission
├── adapters/        providers, hoh, git, persistence, verification
└── composition/     configuration, wiring (the only place concrete adapters are chosen)
```

Permitted source dependencies, enforced by Import Linter contracts held in `theseus-assurance`:

| From | May import | May not import |
|---|---|---|
| `domain` | the Python standard library (allowlist), other `domain` modules | `application`, `adapters`, `composition`, any third-party package |
| `application` | `domain`, `application.ports` | `adapters`, `composition`, provider or HoH packages |
| `adapters` | `domain`, `application.ports`, their own third-party dependencies | `application` other than `ports`, `composition`, other adapter families |
| `composition` | everything | — |

Further rules:
- No import cycles at module or package level.
- The domain knows no provider, model or HoH by name. An AST gate rejects provider or harness identifiers (`claude`, `codex`, `gemini`, `qwen`, `hoh`, `anthropic`, `openai`, `google`) in `domain` and `application` outside configuration data.
- Provider-specific exceptions are caught in adapters and translated into domain failure classes. Boundary tests check that only domain exceptions cross a port.
- Only `application.admission` can produce an admitted decision. The admitted state is constructible only through it; integration tests check that no other path reaches it.
- Every retry, repair and failover loop draws from a counter in `domain.budgets`. An unbounded loop construct (`while True` without a budget check) is rejected by an AST gate.
- Orchestration contains no provider-specific branching. This is checked by the AST identifier gate and by semantic review.

## 5. Deterministic gates

Phase 0, at every candidate:
1. Import Linter: layering, independence of adapter families, no cycles.
2. Ruff, with `E, F, W, I, B, UP, SIM, C90, S, PL` rules and a format check.
3. Pyright, strict, for `src/`.
4. Pytest with Coverage.py, and a line and branch floor held in policy.
5. Hypothesis property and state-machine tests, at the seeds and example counts set in policy.
6. Bandit, and Ruff's `S` rules.
7. pip-audit against the lock file.
8. Shellcheck for every shell script.
9. AST gates: provider identifiers, unbounded loops, out-of-package file access, and admission-only construction.
10. The secret scan.
11. The hidden acceptance suite and the per-invariant tests.

Per release: mutation testing (mutmut) with a surviving-mutant ceiling, and duplicate-code detection. Later, once the admission state machine is stable: a TLA+ model of admission, recovery and failover.

## 6. What remains semantic

SOLID, KISS, YAGNI, sound abstractions, naming and the fitness of tests are judged by independent review from a provider that wrote no part of the candidate (INV-03). Static heuristics such as complexity limits inform that review but do not replace it.

## 7. Change control

- Changes to `theseus-assurance`, this contract or `execution-invariants.md` are assurance-policy changes. They need a pull request, independent review and Z0's explicit approval. Agents cannot merge them (INV-19).
- A candidate that changes any file listed as protected in policy is refused admission until that change is approved separately as an assurance-policy change.
- Exceptions to this contract are recorded in `docs/exceptions/`, approved by Z0, scoped to named files and given an expiry date.
