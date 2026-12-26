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

**Scope.** This assessment covers what can be inspected now. It cannot establish everything that ran: transient files, the dependencies installed into the shared `.venv`, and any earlier hook that was later removed are all outside it.

**What ran, and as whom:**
- **Claude Code, as the owner's user:** `make check` on imported candidate heads of 001, 002, 003 (both rounds), 005 (both rounds) and 007 (both rounds).
- **Claude headless reviewers, as the owner's user, with `Bash(make:*)`:** 001 to 003, 005 and 007 round 1.
- **Codex,** inside its own sandbox (read-only `.git`, network off), but able to read the filesystem.

**Credentials accessible to those runs:**
- the `gh` OAuth token (`~/.config/gh/hosts.yml`);
- the `theseus_push` SSH key;
- the provider sessions (`~/.codex/auth.json`, Claude's sign-in, and `~/.gemini` files).

**Checked, read-only, on 2026-12-25:**
- **Trusted git metadata.** It has only expected entries. There are no hooks other than samples, and no `fsmonitor`, `hooksPath`, `includeIf`, alias or credential helper. No worktree has a `config.worktree`. There is no global or system config.
- **Committed code that ran at gate time.** One unchanged `Makefile`, `tests/*.py` and `tools/*`. There is no `conftest.py`, `sitecustomize` or `.pth`. No added line contains a network client, except a TEST-NET connection in a network-block test. None reaches for credentials or git internals outside test fixtures, and none sets up persistence.
- **Home directory.** Every sensitive file changed since 23 December matches a known action. There is no crontab and there are no systemd user units.

**Conclusion, within that scope:** no evidence of tampering or exfiltration. A credential read leaves no trace and cannot be excluded.

**Z0's actions and decisions** (no secrets are recorded here):
1. Check GitHub's security log (Settings → Security log) for unexpected activity since 23 December.
2. **`gh` token:** revoke it on the server (Settings → Applications → Authorized OAuth Apps → GitHub CLI → Revoke), then sign in again. A local logout alone does not revoke it.
3. **`theseus_push` key:** add a new key, then delete the old one in Settings → SSH keys, and confirm it is gone.
4. **Provider sessions:** decide whether to sign out and back in to Codex, Claude and Gemini.
5. Record each decision here.

**Recorded on 2026-12-26:**
1. **Security log, checked.** Entries since 23 December: `gh` and ChatGPT Codex Connector token refreshes, and the `theseus-assurance` repository being created and configured. There were also Copilot SWE Agent token grants from two unfamiliar IP addresses on 25 and 26 December, and a Devin.ai Integration token on 26 December. Z0 first treated these as a possible account takeover and acted on that. Z0 then attributed them to their own phone and Mac and to a Devin grant made the week before. Either way, all sessions were revoked, the password was changed, 2FA and recovery were checked, and app authorisations and keys were reviewed. There are no unexplained pushes: GitHub `develop` is at the merge of PR #7, and every commit in it is known.
2. **`gh` token, revoked on the server.** `gh` was signed in again on 2026-12-26.
3. **`theseus_push` key, replaced.** The old key `SHA256:bAFSv3gwTZAYd5lvxge37rgFiI7wwkNkIdwu0vnCSfk` was deleted on GitHub. The new key is `SHA256:zzZBuiTd616LscIkTwWmjSyG392Zi4y+svzOL/4Ajng`, and read access with it was verified.
4. **Provider sessions:** not yet recorded.

## Containment

- Candidate gate execution outside 0A.R's boundary is suspended. This covers the coordinator, `publish.sh`, `tools/gate.py`, and any agent or operator running `make check` on candidate code. Reviews are done by reading code until 0A.R passes.
- PRs #1 to #4 and 007 stay unmerged until they are revalidated through the boundary.
