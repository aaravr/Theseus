# Theseus architecture contract

Status: DRAFT, round 2, for independent review and then human approval. Once approved, changing it follows the assurance-policy change process (section 8).

This contract binds every contributor, human or agent. The assurance harness enforces it; prompting does not. Where a rule cannot be fully machine-checked, the contract says so and names the review that covers it.

## 1. Scope

Theseus is a provider-neutral, long-horizon coding framework. It decides who codes, who reviews and what is admitted. No large language model, local model or orchestration library is a mandatory dependency. No project-specific code, data or credentials enter this repository.

## 2. Threat model

Phase 0 defends against the failures seen in practice, and their plausible escalations:
- An agent, through error or reward-seeking, weakens a gate, skips or fakes a review, misstates its provenance, edits protected files, or self-certifies.
- Candidate code that behaves differently under test, if a cheap signal of being tested is available to it.
- A crash, quota exhaustion, a hang or a restart at any point.
- Races between policy activation, publication and merge.

It does not defend against a compromised workstation, a compromised GitHub account, or malicious provider software escaping its operating-system user. These are recorded residual risks. A control proposed beyond this model needs Z0's agreement.

## 2b. Trust zones

| Zone | Role | Holds | Never holds |
|---|---|---|---|
| Z0 Human researcher | Approves requirements, this contract, the invariants, exceptions, assurance-policy revisions and the Phase 0 exit | The GitHub owner account. An SSH signing key protected by a passphrase, used only for approvals and never loaded where an agent runs | — |
| Z1 Launcher and assurance controller | The standalone deterministic launcher (Phase 0B). Owns task state, provider selection, launch records, checkpoints, repair and failover counters, review dispatch, verification, admission and publication. No LLM is needed to run it | Its own OS user. A read-only deploy key for `theseus-assurance`. The Theseus Assurance App key (checks only). The Theseus Publisher App key (feature branches and pull requests only). The evidence store and the task state | Any execution of candidate code in its own process or user |
| Z2a Candidate runtime | One candidate revision, inside a disposable container started by Z1 | A read-only candidate checkout. A read-only, non-secret policy configuration for the public gates | Network access. Credentials of any kind. The hidden acceptance suite. Write access to anything Z1 later trusts |
| Z2b Trusted acceptance driver | Runs the hidden acceptance suite in its own container, outside the candidate. Drives the candidate only through a restricted black-box interface: the candidate's CLI, over a pipe that Z1 provides | The hidden suite, its private assertions and fixtures | Network access. Credentials. Imports of candidate code. Any channel to the candidate other than that pipe |
| Z3 Coding and review agents | Claude, Codex, Gemini and optionally local Qwen. These are interchangeable workers, never supervisors. Each provider runs under its own OS user (`theseus-codex`, `theseus-claude`, `theseus-gemini`, `theseus-qwen`), never Z1's, in its own worktree | That provider's session only. Egress rules per OS user allow only that provider's endpoints (local Qwen: only the LM Studio address) | GitHub credentials or credential helpers, the App key, the deploy key, other providers' credentials, the Z0 signing key, access to `theseus-assurance` |
| Z4 GitHub | Branch protection on `develop` and `main` | A required check whose source is the Theseus Assurance App. A required, up-to-date pull request. No direct pushes, no force pushes. No bypass on the binding ruleset; only Z0's admin bypass on the update restriction (section 2a) | — |

Rules:
- **Authority comes only from Z1's own observations.** Z1 starts each gate as a separate process, from a toolchain image pinned by digest, with commands and configuration from the approved revision. It records each exit status and an output digest itself. Nothing a candidate writes, such as a result file, a log or a commit trailer, is evidence.
- **Candidate output is untrusted data.** The authoritative receipt is written by Z1 from what Z1 itself observed: exit statuses, timings, output digests, and Z2b's assertion results. Schema validation of anything a candidate produced is a parsing safeguard, not evidence.
- **The hidden suite never enters Z2a.** The candidate is always invoked the same way: through the same CLI entry point, over a pipe, in the same container image and mounts. This holds for public gates, for acceptance, and for the launcher's own ordinary use of Theseus. Z2b generates its inputs per run, in a varied order. This protects the hidden suite and removes the cheap signals of being tested. It does not eliminate test-aware behaviour: a candidate could still adapt to the content of the inputs. That residual risk is recorded. INV-16b tests only the named cues.
- **Runtime bounds are enforced by Z1, not by code inspection.** Every worker, gate and verifier runs with a wall-clock deadline and a limit on attempts. When the deadline passes, Z1 terminates the whole sandbox (its cgroup or container), so no descendant survives. Repair, recheck and failover counters live in Z1's durable state. AST checks on Theseus source are supplementary quality controls, not security boundaries.
- **Policy is not secret, but its integrity is protected.** Z2a may read the public gate configuration and cannot change what Z1 runs. The hidden suite is secret, so it lives only in Z2b. Z2a sees only the inputs Z2b sends it, never the test code or the assertions.
- **In-process tests are signals, not proof.** Tests that run inside Z2a (the candidate's own tests and the frozen accepted suite) can be subverted by candidate code, for example through `conftest.py` or `sitecustomize`. They run with plugin autoload disabled and the conftest search confined, to catch accidents. Trustworthy acceptance comes only from Z2b, which runs out of process.
- **Every Z2 container is created fresh and destroyed afterwards.** Nothing carries from one run to the next.
- **Agents hand work over only as git bundles.** They never push, open pull requests, publish a status or merge.

## 2a. Provenance and publication authority

- **Provider identity is what Z1 launched,** never what an agent or a commit trailer claims. Z1 records the adapter, the binary path and digest, the model setting, and a digest of the account identity for each run. It binds that record to every commit the run produced. Trailers are written by Z1 as a readable copy.
- **Only Z1 publishes, and only Z0 merges.** Four App identities, each with one expected grant set. Z1 reads them back and fails closed on any difference, or on an installation anywhere else:

| Identity | Grants | Installed on |
|---|---|---|
| Theseus Assurance | Checks write, Metadata read | `Theseus` only |
| Theseus Publisher | Contents write (rules limit it to `feature/*`), Pull requests write, Metadata read | `Theseus` only |
| Replica Assurance | as Theseus Assurance | the replica only |
| Replica Publisher | as Theseus Publisher | the replica only |

  The required check on `develop` and `main` is `theseus-assurance`, with Theseus Assurance as its required source.

  **Merging restricted to Z0, on a personal-account repository.** Two rulesets cover `develop` and `main`:
  - **Ruleset A** has no bypass for anyone, Z0 included. It requires a pull request, the `theseus-assurance` check from Theseus Assurance, and branches up to date, and it blocks force pushes and deletion.
  - **Ruleset B** restricts updates. Its only bypass is the repository-admin role, which is Z0. The Apps hold write access, not admin, so they cannot merge.

  INV-17 proves this on the replica before production relies on it. If GitHub does not support it for personal accounts, the fallback removes the Publisher App's ability to merge at all. Z1 pushes `feature/*` branches with a write deploy key, which can push but cannot call the merge API, and Ruleset A still blocks direct pushes to `develop` and `main`. The Publisher App keeps only Pull requests write and Metadata read. Merging a pull request needs Contents write, which no App then holds. The grants table and INV-17 are updated to match, and INV-17 is re-run. Z1 reads protection settings with a separate read-only token that Z0 issues (Administration read, Metadata read). No App is installed on `theseus-assurance`.
- **Z0 merges.** Admission means Z1 posts a passing check. The merge into `develop`, and the promotion to `main`, stay Z0's actions until policy approved under section 8 says otherwise.

## 3. Repositories

| Repository | Visibility | Contents | Who changes it |
|---|---|---|---|
| `Theseus` | Public | Framework source, ordinary tests, briefs, reviews, this contract, the invariants, exception records | Candidates, admitted by Z1 and merged by Z0. Protected paths change only through section 8 |
| `theseus-assurance` | Private | Z1's runner (extracted from the current `publish.sh` and coordinator), gate definitions, policy configuration, the hidden suite, invariant tests, expected protection settings, Z0's `allowed_signers` | Only revisions approved by section 8. Agents never have access. The App is not installed on it |

The `Makefile`, tests and scripts in `Theseus` keep working for contributors, but they have no authority. Once the extraction is done, `tools/publish.sh` and the coordinator in `Theseus` are advisory, and they are marked as such.

**Protected paths in `Theseus`:** `docs/architecture-contract.md`, `docs/execution-invariants.md`, `docs/craftsmanship-contract.md`, `docs/exceptions/**`, and any path the approved policy lists. An ordinary candidate that touches one is refused. The same change is admissible only as an assurance-policy change (section 8).

## 4. Source layout and dependency direction

```
src/theseus/
├── domain/          execution, policy, provenance, budgets
├── application/     ports, orchestration, routing, recovery, admission
├── adapters/        providers, hoh, git, persistence, verification
└── composition/     configuration and wiring: the only place concrete adapters are chosen
```

| From | May import | May not import |
|---|---|---|
| `domain` | the standard library (from an allowlist), and `domain` | `application`, `adapters`, `composition`, any third-party package |
| `application` | `domain`, `application.ports` | `adapters`, `composition`, any provider or HoH package |
| `adapters` | `domain`, `application.ports`, their own third-party packages | the rest of `application`, `composition`, other adapter families |
| `composition` | everything | — |

Rules, each enforced from the point its target exists (section 6):
- No import cycles.
- `domain` and `application` contain no provider or harness identifiers (AST gate).
- Provider exceptions are translated in adapters. Boundary tests check that only domain failure types cross a port.
- Only `application.admission` can produce an admitted decision. Integration tests check that no other path reaches it.
- Every retry, repair and failover loop draws on a counter in `domain.budgets`. This is checked by tests at runtime; the AST gate is a supplementary aid.

## 5. Evidence

- Z1 keeps an append-only evidence store under its own OS user. No other user can write to it. Each record is hash-chained to the record before it.
- **Gate receipts and review records share one binding:** candidate SHA, base SHA, assurance revision, policy digest, hidden-suite digest, brief digest and toolchain-lock digest. Z1 computes each field from its own sources at the time it verifies. It never copies a field from the record being checked.
- Z1 launches every reviewer, records the provider's identity at launch, and captures the verdict from the reviewer's own output. The review file in the repository is a copy of that output, not the authority.
- A record whose binding does not match what Z1 recomputes is void. An authentic old record is void for a newer head, base or policy.

## 5b. Reproducibility

Every acceptance run and research experiment records, in its receipt:
- the protected random seed, which Z1 holds and never exposes to Z2a or Z3;
- the digest of every generated input;
- the versions of the assurance policy, the hidden suite, the toolchain image and the launcher.

Given the same record, Z1 can replay the run exactly.

## 5c. Launcher state

- Task state lives in SQLite, owned by Z1. Every state transition is one transaction: either it is fully applied or not at all.
- An external effect (launch, push, pull request, check) is recorded as intended before it is performed, and as done after it is confirmed. Recovery reconciles every intended-but-unconfirmed effect against its external system before retrying, so recovery is idempotent.
- An exclusive lock, held for the whole run, prevents a second launcher from executing at the same time. A second launcher that starts exits without doing anything.

## 6. Gates

**Phase 0, on every candidate.** Each gate runs in Z2a, launched and observed by Z1.
1. The secret scan.
2. Ruff lint and format check, with the rule set in policy.
3. Pyright on Python sources.
4. Pytest on the candidate's tests and on the frozen accepted suite.
5. Shellcheck on every shell script.


**Phase 0, decided by Z1 itself, outside any candidate execution:**
- **Protected paths and frozen tests.** Z1 compares the trusted base tree with the head tree, including deletions and renames. A change to a protected path, or a deletion or loosening of a frozen test, is refused (or flagged for review, as section 7 describes). The frozen baseline is the accepted suite at the last admitted `develop` revision. A replacement takes effect only when it is admitted.
- **Dependency audit.** pip-audit runs against the candidate's lock file treated as inert data, with a pinned advisory snapshot. No candidate build, install or setup hook ever runs under Z1.
- **The hidden suite,** run in Z2b. Mandatory behaviour is checked there, out of process, so a candidate collection hook that suppresses an in-process test cannot hide a regression.

**Activated when their targets exist:** Import Linter contracts once `src/theseus` exists; the AST gates once `domain` and `application` exist; a coverage floor once there is product code; Hypothesis state-machine properties once the domain state machine exists.

**Per release:** mutation testing and duplicate-code detection. **Later:** a TLA+ model of admission and failover.

Control-removal tests, which deliberately disable a control, are never part of a candidate's gates. They run in an isolated replica (section 3 of `execution-invariants.md`).

## 7. What remains semantic

SOLID, KISS, YAGNI, the soundness of abstractions, naming, and whether a test change weakens behaviour are all judged by independent review from a provider that wrote no part of the candidate. A diff that deletes or loosens a frozen accepted test is flagged automatically, and needs an explicit reviewer finding that accepts it. From Phase 1, `docs/craftsmanship-contract.md` defines the deterministic quality gates and the structured, evidence-based craftsmanship review.

## 8. Change control for assurance policy

An assurance-policy change is any change to `theseus-assurance`, to a protected path in `Theseus`, to the expected protection settings, or to an exception. It is admitted only when all of the following hold:
1. It is a pull request to the relevant repository.
2. **Provenance of human work.** A commit with no launch record counts as human only if it is SSH-signed by a key in `allowed_signers`. Z1 records it as `human:<key fingerprint>`. When Z0 carries an agent's draft across from `drafts/assurance/`, the change names the draft's commit SHA, and Z1 keeps that draft's launch record as an author. That provider therefore cannot review it.
3. **Independent review of the exact final SHA.**
   - Runner, gate and policy changes are not secret. A provider that wrote no part of them reviews the diff through Z1, which captures the verdict.
   - The hidden suite is secret from every agent that codes or reviews a candidate it judges. In a solo setting, its independent review works by quarantine:
     - **Agent-authored tests, the default.** Z1 launches a spec-only session. It receives only the increment's brief and the public contract, never the candidate or the repository, and writes the tests. Z0 reviews them; that review is independent, because Z0 did not write them. From the launch record, Z1 makes that author's provider ineligible to code or review any candidate for that increment. Z1 also shows the coder and the candidate reviewer only pass or fail per requirement, never the test content.
     - **Z0-authored tests.** A quarantined spec-only agent session reviews them. Z1 then makes that reviewer's provider ineligible for that increment, in the same way.
     - **A second human,** when one is available, may replace either review. That person's key is in `allowed_signers` with the reviewer role, separate from Z0's key, and Z1 verifies their signed review tag separately from Z0's approval tag.
     - **The cost is one provider per increment.** With Claude, Codex and Gemini live, one writes or reviews the hidden tests, one codes and one reviews the candidate. With fewer eligible providers, the increment pauses (INV-25) rather than relax quarantine. Provider-side memory across sessions is outside the threat model and recorded as a residual risk.
   - Z0 opens pull requests in `theseus-assurance`. Agents may draft runner or policy changes only in `Theseus`, under `drafts/assurance/`, and Z0 carries them across.
4. Z0 has signed an approval tag `approved/<revision>` for that exact revision, with the signing key named in `allowed_signers` at the **currently active** assurance revision. Each approved revision therefore authorises its successor.
5. For a `Theseus` protected path, the approval tag lives in `theseus-assurance` and names the `Theseus` commit SHA.

Z1 activates a new assurance revision only after checking rules 1 to 4 at that moment. **The initial trust anchor** is the first revision, approved with a signed tag by Z0 using the key fingerprint recorded in this contract when it is approved.

**Freshness.** One Z1 process holds a lock around activation, publication and every expiry sweep, so they never interleave. Each check run records the policy revision and exception set it was computed under. On activation, or when an exception expires, Z1 first marks pending every green `theseus-assurance` check its App posted under an older revision, on open and closed pull requests alike. Only then does it activate. Z1 rejects its own in-flight results whose policy revision or exception set differs from the current one at the moment of publication, under the same lock. **A candidate that depends on a time-limited exception never receives a success check:** expiry cannot be enforced at merge time while Z1 is offline, so such a candidate waits until Z0 approves the exception without an expiry, or the dependency is removed. GitHub's "require branches to be up to date" setting covers base movement. If Z1 is offline, no revision changes and no new check succeeds.

Z1 compares GitHub's live protection settings with the expected settings in policy. On any drift it fails every check, until Z0 restores the settings or approves new ones.

Exceptions are recorded in `docs/exceptions/`. Each one names its files and has an expiry date. Z1 refuses a candidate that depends on an expired exception.
