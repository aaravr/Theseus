# Theseus execution invariants

Status: DRAFT, round 2, for independent review and then human approval. These invariants decide whether Theseus is correct. Zones Z0 to Z4 are defined in `architecture-contract.md`.

Every test below has three parts:
- a **denial**: the control refuses the bad case;
- a **positive control**: the same setup with the condition met succeeds, which shows the probe isn't simply broken;
- a **removal run**: in an isolated replica, with only that control disabled, the denial no longer occurs.

Each test is marked **simulated** (fake provider adapters, deterministic and repeatable: the invariant tests) or **live** (real Claude, Codex or Gemini workers: the operational demonstrations). A simulated run never counts toward a live exit criterion. The invariant tests in sections 1 and 1b are simulated, except these, which are live: INV-15b (the real provider users), and the GitHub sequences of INV-04/14/18, INV-17, INV-19 and INV-21 (the replica repository and the replica Apps). Within a live test, the parts that need no external system may still use fake adapters. The Phase 0B exit criteria are live.

A test is "proposed" until Z1 has recorded all three. Only then is it "verified". A test whose denial cannot be told apart from a broken probe, or which still passes with its control removed, is vacuous. It does not count.

## 1. Phase 0A invariants: protected assurance foundation

| ID | Invariant | Test (denial / positive control) |
|---|---|---|
| INV-01 | No candidate is admitted unless every mandatory gate passed, as launched and observed by Z1. | For each gate, a fixture that fails only that gate is refused with that gate's failure. A fully passing fixture succeeds. Then the failing fixture also replaces the `Makefile` and configs with no-ops, and supplies a valid-looking result file; it is refused with the same gate failure. A missing or incomplete gate run is refused. |
| INV-02 | No candidate is admitted without a GO review captured by Z1 for its exact head. | No review, a CHANGES review, and a reviewer process that crashed or ran out of quota after printing "GO" are each refused. An independent captured GO succeeds. |
| INV-03 | A provider that authored any commit in the candidate range cannot review it. | The range is every commit reachable from the head and not from the base, side branches included. Same-provider review anywhere in the range is refused, a commit with no launch record is refused, and mixed authors on a merged side branch are handled correctly. A review by a different provider succeeds. |
| INV-04, 14, 18 | A receipt or review counts only if its binding (candidate, base, assurance revision, policy digest, suite digest, brief digest, toolchain digest) equals what Z1 recomputes now. | For each of the seven fields, on both receipts and reviews, change it alone and the record is refused. Replay an authentic old record and it is refused. Live sequence: get a real green check, then advance the base, or activate a new policy, while holding the head fixed. A merge attempt is blocked until gates and review are re-run. Races, each run with every other condition met: close a green pull request, activate a policy, reopen it while Z1 is down; let an old in-flight check finish after activation under a new revision, and under the same revision with a changed exception set. Each stays blocked. A candidate depending on a time-limited exception never receives success. Fresh evidence then allows the merge. |
| INV-05 | A provider failure never counts as a gate result or a review. | Quota, authentication, timeout and crash exits each produce "no evidence". A normal exit produces evidence. |
| INV-08 | Accepted behaviour is protected. | A candidate that breaks mandatory behaviour, and adds a collection hook to suppress the frozen test for it, is still refused, because Z2b detects the break. A candidate that breaks the frozen accepted suite is refused. A candidate that deletes or loosens a frozen test is refused unless the review explicitly accepts it. Editing an advisory, non-frozen test alone triggers neither refusal. |
| INV-09 (refs) | An interrupted run cannot change accepted refs. | Kill the import and publish steps at each point: `develop` and `main` are unchanged. A completed run publishes its branch and check, and `develop` and `main` are still unchanged. They advance only after the corresponding Z0 merge. |
| INV-12 | A candidate cannot change assurance policy or protected paths. | Z1's tree comparison refuses a candidate that edits, deletes or renames a protected path, without running any candidate code. The same change succeeds through section 8 of the contract. |
| INV-13 | Gates and verifiers run from the approved assurance revision. | As in INV-01: a candidate's local gate changes have no effect on the outcome. An approved policy change does take effect. |
| INV-15a | The verification environment (Z2a and Z2b) has no external network access and no credentials. | Probes from candidate code in Z2a, and from Z2b, find no synthetic canary credential: none in files, environment, inherited file handles, credential helpers or mounted sockets. They cannot reach a controlled endpoint that Z1 can reach (the positive control). |
| INV-15b | Each coding or review environment (Z3) reaches only its own provider's endpoints, and holds no GitHub or assurance credentials. | Under each provider's OS user, run concurrently with the others: the agent's own provider call succeeds (the positive control). Connections to GitHub, to every peer provider and to an unrelated reachable host all fail. Peer users' session files are unreadable. Probes find no GitHub token, credential helper, App or deploy key, Z0 signing key, or another provider's canary. |
| INV-16b | The named cheap test cues are removed. This does not claim to eliminate test-aware behaviour. | For each named cue (pipe or terminal, request order, timing, environment marker), a fixture that changes behaviour on that cue must produce the expected CLI result both under Z2b and under ordinary launcher use. Z1 compares the launch conditions, request order and timing of the two runs. A deliberately introduced acceptance-only cue causes the run to be rejected. The claim is limited to the tested cues; adaptation to input content remains a recorded residual risk. |
| INV-16 | The hidden suite is unreadable from Z2a and from every Z3, except the quarantined spec-only session that Z1 launches to write or review a specific suite change (contract section 8). That session's provider is then ineligible for the increment (INV-19). | A canary file planted in the suite cannot be read from candidate code during acceptance, or from any agent sandbox other than that quarantined session. The quarantined session sees only the change it writes or reviews. A deliberately exposed copy of it is detected, which proves the probe works. No copy, including edited copies matched by canary string, exists in `Theseus`. |
| INV-17 | Only the Theseus Assurance App's check satisfies protection. | On the replica, for each of `develop` and `main`: a pull request with every other condition met stays blocked when a `theseus-assurance` check comes from another identity, and becomes mergeable when Replica Assurance posts it on the exact head. A direct push and a force push are refused for the owner and for both Replica Apps. Replica Publisher's attempt to merge a fully green pull request is refused, and Z0's merge succeeds. Replica Publisher cannot push outside `feature/*`, and neither App can do the other's action. In production, Z1 reads back all four identities' grants and installations, and the protection settings, and checks them against the table in contract §2a. |
| INV-19 | Assurance-policy changes need independent review and Z0's signed approval of the exact revision, verified against the previously active `allowed_signers`. | Positive controls: a correctly reviewed and signed policy change, and a correctly reviewed and signed protection-settings change, are each activated. Denials: a missing approval, a wrong key, an approval for an earlier revision, an unsigned human commit, a carried-over draft reviewed by its own provider, a Z0-authored hidden-suite change with no quarantined or second-human review, and a quarantined provider then dispatched to code or review that increment, are each refused. An agent's write to `theseus-assurance` and an App's write to it are refused. |

## 1b. Phase 0B invariants: operational independence

The launcher is Z1. Each invariant is shown by a test run from a plain shell or a timer, with no Claude Code session involved.

| ID | Invariant | Test (denial / positive control) |
|---|---|---|
| INV-20 | Provider identity is the launch record, not a claim. | A commit whose trailer names a different provider from its launch record is refused. A commit with no launch record is refused. A matching record is accepted. |
| INV-21 | Only Z1 publishes branches, pull requests and checks. | A push, a pull-request creation and a check posted from an agent sandbox are each refused. The same actions by Z1's Apps succeed. |
| INV-22 | Runtime bounds are enforced. | A worker, a gate and a verifier that each hang are killed at the deadline, with the whole sandbox (cgroup or container), including a descendant that left the process group. No process survives. A worker that keeps failing is retried exactly up to the bound, then the task is blocked. A worker that finishes in time is unaffected. |
| INV-23 | A quota or authentication failure moves the task to the next eligible provider without consuming a repair round, but charges the failover bound. | Starting with a spent repair budget, repeated quota exhaustion moves the task across providers. The repair allowance is unchanged, and the failover count rises until its bound, then the task pauses. A semantic CHANGES verdict does consume a round. |
| INV-24 | Launcher state is transactional, recovery is idempotent, and runs never overlap. | Simulated: kill the launcher mid-transaction; the state is either before or after the transition, never between. A second launcher started during a run exits without acting. Kill the launcher around dispatch, around remote publication, and between a remote effect and its local acknowledgement. On restart, Z1 reconciles the external effect (branch, pull request, check) before any retry. Counters are unchanged and no completed step runs twice. Publication never changes `develop` or `main`. |
| INV-25 | When no eligible provider remains, the launcher pauses safely. | With every provider out, or the only independent reviewer out: nothing is launched or admitted, the task is marked waiting, and Z0 is alerted. When a provider returns, the task resumes. |
| INV-27 | Acceptance runs and experiments are reproducible. | Replaying a recorded run, using its protected seed, input digests and versions, gives the same inputs and the same outcome. A changed seed or version is detected as a different run. Neither Z2a nor any Z3 can read the seed. |
| INV-26 | No LLM is needed to run the launcher. | A full cycle runs against fake provider adapters from a clean install with no model. A deliberately introduced model dependency is detected by the same probe. |

### Phase 0B exit criteria

All of the following, recorded by Z1 and independently verified:
1. A complete development cycle (brief, code, independent review, verification, admission and pull request), with real workers, initiated by a timer or a plain shell command, not from Claude Code.
2. A complete cycle, with real workers, with the Claude adapter disabled. This needs a second non-Claude provider (Gemini or Qwen).
3. Provider substitution after a real or simulated quota exhaustion (INV-23).
4. Durable restart and recovery (INV-24).
5. Independent review across candidate authors, including a candidate with commits from two providers, reviewed by a third (INV-03).
6. Protected deterministic verification and admission (Phase 0A controls, in force).
7. A safe pause when no eligible provider remains (INV-25).

After Phase 0B passes, the launcher drives Phase 1 and all later development of Theseus.

## 2. Later invariants

Their tests are written first, as failing tests, when the target code starts.

| ID | Invariant | Test |
|---|---|---|
| INV-06 | Switching provider does not reset repair or verification counters. | Start with budget already consumed. Across generated switch sequences, the remaining allowance is exactly the configured allowance minus what was consumed. |
| INV-07 | Every retry and failover path is bounded. | Drive failures beyond the limit under a watchdog. The number of attempts equals the bound, then the run stops with a typed "exhausted" result. |
| INV-09 (state) | An interruption cannot corrupt durable state. | Interrupt before and after each durable write. Before the commit point, state is unchanged. After it, the transition is complete. |
| INV-10 | No mandatory dependency on any LLM or local model. | A clean install with no provider adapter present runs a provider-free operation, such as a dry-run admission against fake providers, to completion. |
| INV-11 | HoH-lite cannot make admission decisions. | The HoH adapter is handed no admission port, which Import Linter enforces. An integration test in which the adapter tries to admit through the interface it actually holds is refused at runtime. |

## 3. Phase 0 exit procedure (0A and 0B)

1. For every Phase 0 invariant, Z1 records: the approved assurance revision, the target SHA, the fixture, the expected and the actual denial, the positive control and the removal-run result. Every applicable test must be verified; none may be skipped. Removal runs use a private replica repository and replica containers, never production settings.
2. Z1 reads back the live protection and App settings for `Theseus` and checks them against policy, read-only.
3. Z1 writes an exit report for Phase 0A, and later one for Phase 0B. Z0 approves each with a signed tag. Z1 checks the signature and the report's binding before it lifts the hold. Until both tags exist, Z1 refuses any candidate that adds code under `src/theseus/domain` or `src/theseus/application`. This is what keeps Phase 1 from starting early.
4. **Validation of PRs #1 to #4.** Each PR is re-reviewed against these invariants by a provider that wrote none of it: Claude or Gemini for #1, #3 and #4, and Codex or Gemini for #2. The inputs are the PR's head SHA and this document. Missing launch evidence is reported as "not provable for history". It is not waived. Retrospective findings are fixed before the code becomes part of Z1. A historical exception never excuses a Phase 0 control that fails today.
