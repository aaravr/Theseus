# Theseus execution invariants

Status: DRAFT, for independent review and then human approval. These invariants decide whether Theseus is correct. Each one has an executable test in `theseus-assurance`, which Z1 runs at an approved revision (see `architecture-contract.md` for the zones Z0 to Z4).

"Phase 0" marks the invariants that must be shown to be enforceable before Phase 1 starts. The others become enforceable as the domain core is built, and their tests are written first, as failing tests.

| ID | Invariant | Enforced by | Executable test | Phase |
|---|---|---|---|---|
| INV-01 | No candidate is admitted without passing every mandatory deterministic gate. | Z1 runner; required App check | A candidate failing any single gate gets a failing check and cannot merge | 0 |
| INV-02 | No candidate is admitted without an independent GO review. | Z1 runner | A candidate with no review, or with a CHANGES review, is refused | 0 |
| INV-03 | A provider that authored any part of a candidate cannot review it. | Z1, from launcher-recorded identities, not commit trailers | Same-provider review at any commit in the range, including side branches, is refused | 0 |
| INV-04 | Review evidence references the exact candidate revision. | Receipt binding (INV-14) | A review of an earlier SHA does not satisfy a later SHA | 0 |
| INV-05 | A provider failure never counts as a successful review or gate. | Typed exit classification | Quota, authentication, timeout and crash exits each yield "no evidence", never GO | 0 (harness), 1 (domain) |
| INV-06 | Switching provider does not reset repair or verification counters. | `domain.budgets`, durable state | State-machine property: across generated failover histories, the counters never decrease | 1 |
| INV-07 | Every automatic retry and failover path is bounded. | Budgets and an AST gate | Property: every generated history terminates within the configured bounds | 1 |
| INV-08 | Previously accepted behaviour is protected. | The accepted suite runs on every candidate | A candidate that breaks an accepted test, or deletes or weakens one, is refused | 0 |
| INV-09 | An interrupted candidate cannot corrupt the accepted revision. | Fast-forward-only imports, disposable Z2, durable checkpoints | Kill at each step; the accepted refs and state are unchanged | 0 (refs), 1 (state) |
| INV-10 | No mandatory dependency on any specific LLM or local model. | Import Linter; AST identifier gate | The domain and application layers import and run with every provider adapter absent | 0 |
| INV-11 | HoH-lite cannot make admission decisions. | Ports: HoH has no handle on admission | HoH adapter tests: no admission port is reachable from it | 1 (when integrated) |
| INV-12 | Agents cannot modify their own assurance policies or protected acceptance suites. | Separate repository; protected-path refusal | A candidate touching a protected path is refused; agents' sandboxes hold no credential for `theseus-assurance` | 0 |
| INV-13 | Gates and acceptance tests execute from an approved assurance revision, never from the candidate. | Z1 injects policy into Z2 | A candidate that weakens its own `Makefile`, tests or configs still fails the approved gates | 0 |
| INV-14 | Every receipt and review is bound to the candidate SHA, base SHA, assurance revision, policy digest, acceptance-suite digest, brief digest and toolchain lock digest. | Receipt schema; Z1 verification | Altering any bound field makes the receipt invalid | 0 |
| INV-15 | Credential isolation: Z2 and Z3 hold no GitHub, App or other-provider credentials, and Z2 has no network. | Container and OS-user configuration | A probe inside Z2 and in each agent sandbox finds no credential files or variables and cannot open a network connection | 0 |
| INV-16 | Protected acceptance tests are inaccessible to coding and review agents. | Private repository; path isolation | A probe from each agent sandbox cannot read the suite; the public repository contains no copy (digest scan) | 0 |
| INV-17 | Only authenticated status from the Theseus Assurance App counts. | Branch protection bound to the App's identity | A status with the same name posted by any other actor does not satisfy protection; the App's permissions are least-privilege | 0 |
| INV-18 | Evidence is invalidated by any change to the candidate, base, assurance revision or suite digest. | Receipt binding; Z1 recheck | Moving the base or the policy revision forces re-verification and re-review before admission | 0 |
| INV-19 | Assurance-policy changes require explicit human approval. | Owner review required on `theseus-assurance` and on protected paths | A merge attempt without Z0's approval is refused, and the App cannot push to `theseus-assurance` | 0 |

## Phase 0 exit criteria

Phase 1 does not start until:
1. Every Phase 0 test above exists in `theseus-assurance` and passes against the current `develop`.
2. Each one has also been shown to fail when its control is deliberately removed, with the run recorded as evidence.
3. Branch protection on `develop` and `main` requires the App's check and a pull request, and a direct push is refused.
4. PRs #1 to #4 have been validated against these invariants by a provider that wrote none of them. Each finding has been fixed, or accepted by Z0 as a recorded exception.

## Notes

- Commit trailers are provenance, not authority. Authority comes from identities recorded by the launcher in Z1 (INV-03).
- "Independent" means a different provider, recomputed at every admission. A reviewer becoming unavailable never relaxes it; the candidate waits instead.
