# Trusted Git metadata remediation: integrity prerequisites and unresolved R-A1 findings

**Date:** 2026-12-29. **Author:** Claude (operator). **Authority:** Z0 reassessment, §3 (`docs/hygiene/z0-authority-2026-12-29-reassessment.md`).

**Status: INVENTORY ONLY.**
- R-A1 is unapplied and is not repaired here.
- No host state was read or changed for this document. It draws only on records.
- No probe of the 2026-12-25 escape mechanism was made or is proposed.

**Separation.** This track, the remediation of trusted Git metadata, is separate from the preparation for candidate execution (WP2/WP3, frozen at `48ef25b`).
- Neither track depends on the other being accepted.
- No candidate code runs on the WSL development distribution while the defect is open, whatever the outcome of either track.

**Sources:**
- R-A1 specification: `48ef25b:docs/assessments/r-a1-drvfs-permissions-spec.md`, cited below as "spec".
- Defect record: `48ef25b:docs/incidents/2026-12-29-writable-trusted-git-metadata.md`, cited below as "defect".
- Confirmation review: `48ef25b:docs/reviews/wp2-repair-confirmation-codex.md`, cited below as "conf".
- Round-1 review: `48ef25b:docs/reviews/wp2-containment-round1-codex.md`, cited below as "r1".

## 1. Integrity prerequisites that exist today

| # | Prerequisite | Where | What it establishes | Limit |
|---|---|---|---|---|
| E-1 | Observations of the defect: modes, mounts, the worktree `.git` files, the hooks directory and the config keys, read with `stat`, `findmnt` and direct file reads | defect; private evidence file, sha256 `33ba9a7c85ee53e4c9592544b9d05e26ba2cd6f377614417783cc2ac88808778` | The exposure as observed on 2026-12-29 | A sample. It is not a proof of the absence of tampering (conf SF4) |
| E-2 | A limited integrity inspection: hooks are `*.sample` only; there are no `fsmonitor`, `hooksPath`, `includeIf` or `alias` keys and no `config.worktree`; `core.sshCommand` is set by the owner | defect; spec V6 | Those named mechanisms were absent when inspected | A fixed list of keys and names. It does not cover all of Git's execution paths (conf B2) |
| E-3 | The relationship to the 2026-12-25 escape: that escape could be triggered by planting configuration in the trusted `.git`, and UID separation does not protect a `.git` that is mode 777 | defect; `docs/incidents/2026-12-25-gate-escape.md` | Why the defect is a priority security concern | That 2026-12-25 escape was found statically, and its demonstration was prevented. It is not an observed compromise (conf SF4) |
| E-4 | Execution is suspended: no candidate code on the development distribution | OPERATING.md R2; defect | No new candidate-controlled writes, from candidate code | Agents run as the owner (UID 1000). R-A1 does not change what UID 1000 can do |

## 2. Exact unresolved R-A1 findings

| Finding | Where in the spec | Unresolved defect | Requirement for any future procedure |
|---|---|---|---|
| **conf B2** (repair-induced; safety) | V4 (spec:75), before V6 (spec:77) | Verification runs an ordinary `git status` as the owner on the trusted repository and on a worktree **before** the integrity check. Pre-existing tampering would run at that moment. `git status` may write to the index, and `\| head` hides Git's exit status. V6 is a limited list | **Establish the integrity of the trusted metadata before invoking Git on the affected repository** (Z0 §3). Read the files directly, compare them with a recorded known-good baseline, and stop on any difference |
| **conf B1** (repair-induced) | V1 (spec:70); V3 and V3+ (spec:73–74) | `findmnt` is given three positional paths, which is not a valid way to verify three mounts. Exit status 1 from `sudo -u … test` cannot distinguish a denial from a `sudo` failure. The positive control runs as a different user from the denial check | **Reliable mount verification and reliable denial checks** (Z0 §3). Verify each mount separately. Before a denial is accepted, a positive control shows that the same mechanism can observe success |
| **conf B3** (repair-induced) | V5 (spec:76); §4 (spec:54–58) | Windows ACLs are listed for three objects, with no expected state, no reading of effective access and no disposition. Parent directories and the worktree metadata are omitted | **Effective Windows ACL acceptance criteria** (Z0 §3). Before G5 can close, state which principals may hold which effective rights on which paths, including inherited grants |
| **conf SF1** | §5, §7 (spec:60–64, 81–91) | Overstated claims: persistence through arbitrary WSL updates; loss of access to "all of `/mnt/*`"; interop "categorically disabled"; "no operational impact"; the effect of `wsl --shutdown` on other running distributions not considered | Claims limited to what is observed. The effect of shutdown is stated |
| **conf SF2** (repair-induced) | §1 step 1, §8 (spec:24, 93–99) | The backup path is fixed and can be overwritten on a repeat. The original's digest is not recorded. Rollback checks `/mnt/f` only | A unique backup with a recorded digest, compared before restoring. Rollback verifies every affected mount |
| **conf SF4** | defect | The incident record states more than its observations establish: universal mode 777, effective writability by every UID, absence of current tampering | Correct the wording in the record by appending; the original text stays |
| **r1 SF-01** (round 1) | spec V1–V6 | Expected modes and an effective proof. The confirmation found the arithmetic corrected but the verification **not resolved** | Covered by conf B1 and B3 |
| **WP2 G5** | `48ef25b:docs/assessments/wp2-containment-comparison-2026-12-29.md` | "R-A1 closes the environmental defect" is not established (conf B3) | G5 stays OPEN until the requirements in the rows above are met |

## 3. Constraints carried forward (from Z0; none newly proposed)

- **R-A1 stays unapplied.** WSL is not restarted, and no host configuration changes.
- **Integrity comes before Git.** The integrity of the trusted metadata is established before Git is invoked on the affected repository.
- **The checks stay mandatory:** effective Windows ACL acceptance criteria, reliable denial checks and mount verification.
- **No escape probes.** The previous escape mechanism is not probed.

## 4. Operator observation (for Z0; no proposal)

The present integrity evidence (E-1, E-2) is an inspection of named keys and files.
- A baseline comparison would turn "nothing found among the keys we looked for" into "identical to a known state". The comparison would cover every Git metadata file read directly: the configuration files, the hooks, `info/`, `worktrees/*`, alternates and `refs/replace`.
- Such a baseline exists only if one was recorded before any possible tampering. Whether the private evidence file can serve as that baseline is for Z0 to decide.
- No such procedure is drafted here. Drafting it needs separate authority.
