# Incident and case study: a gate escape that cross-model review missed

Date: 2026-12-25. Status: open until 0A.R passes, and PRs #1 to #4 and 007 are revalidated through it.

## What happened

Increment 007 hardened the bootstrap gate after the 0A.1 validation found defect D4: candidate tests ran with the owner's credentials within reach. Codex coded it. Claude Sonnet reviewed round 1 and accepted D4 as FIXED. The gate scrubbed environment variables, set an empty `HOME` and used `unshare -rn`.

Claude Opus, reviewing round 2, found that the gate still ran the candidate inside a worktree linked to the trusted repository's `.git`. A candidate `Makefile` could set `core.fsmonitor` or install a hook. The next ordinary `git status`, `fetch` or `push` by the coordinator or `publish.sh` would then run candidate code outside the gate, with network access and the owner's GitHub credentials. The real `~/.config/gh/hosts.yml` was also still readable by absolute path. The tests checked only the substituted `HOME`, so they passed. 007 reached its repair limit and is **blocked**. Both review rounds stand as recorded.

## Why this matters for Theseus

- **Cross-model review missed it.** Two different models reviewed the same boundary. One accepted it, and the other found the escape by reading code. Its own sandbox stopped it from demonstrating the attack. Review quality varied with the model, and nothing deterministic decided the outcome.
- **The tests were vacuous for the property that mattered.** They proved the environment was scrubbed, not that the boundary held. No positive control and no removal run existed to show they could fail.
- **The coder defined its own boundary.** The isolation lived in the code under review, so the candidate's author also wrote the control that judged candidates.

This is the motivating case for INV-13, INV-15a and the non-vacuous test rule: admission controls must be deterministic, external to the candidate and proven by adversarial tests. Model review alone is not enough.

## Exposure assessment (2026-12-25)

Candidate code was executed outside any boundary several times. The operator (Claude Code, as the owner's user) ran `make check` on imported candidate commits for increments 001 to 007. Claude reviewers had `Bash(make:*)`. Codex ran checks inside its own sandbox, where `.git` is read-only and the network is off. Disabling unattended runs did not make exposure nil.

Checked, read-only:
- **Trusted git metadata.** `theseus/.git/config` has only expected entries: the remote, branches, the user identity and the owner-set `sshCommand`. There are no hooks other than samples, and no `fsmonitor`, `hooksPath`, `includeIf`, alias or credential helper. No worktree has a `config.worktree`. There is no `~/.gitconfig` and no system config.
- **Executed code.** Everything executed at gate time is in git history: one `Makefile` (5 lines, unchanged since 001), `tests/*.py` and `tools/*`, with no `conftest.py`, `sitecustomize` or `.pth`. A search of every added line on every branch found no network client except a connection to TEST-NET `192.0.2.1` in a network-block test. It found no access to `.ssh`, `~/.config/gh` or git internals outside test fixtures, and no persistence (`crontab`, shell profiles, systemd).
- **Home directory.** Every sensitive file changed since 23 December is explained by known actions: generating the `theseus_push` key, `gh auth login`, Codex and Gemini sign-ins, and SSH `known_hosts`. There is no crontab and there are no systemd user units.

Conclusion: no evidence of tampering or exfiltration. A read of credentials leaves no trace, so it cannot be excluded. Recommended precaution, Z0's decision: rotate the `gh` OAuth token (`gh auth logout` then `gh auth login`) and the `theseus_push` SSH key.

## Containment

- Candidate gate execution outside 0A.R's boundary is suspended. This covers the coordinator, `publish.sh`, `tools/gate.py`, and any agent or operator running `make check` on candidate code. Reviews are done by reading code until 0A.R passes.
- PRs #1 to #4 and 007 stay unmerged until they are revalidated through the boundary.
