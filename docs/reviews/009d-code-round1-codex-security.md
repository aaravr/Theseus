# 009d code review — Security, round 1 (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: brief, approval record, baseline (d13eabe), FP-001, candidate diff 6de3c05..391f8ad, commit-order log, candidate files in full and the three accepted component modules as read-only contracts. Commands run (audited): four read-only `ls`/`cat`/`grep`/`sed`/`wc` calls. Tokens: 19,487. Three dimensions in parallel, 2026-12-28T23:22:30Z–23:23:11Z. Evidence: `~/theseus-evidence/codex-logs/codex-009d-code-r1/`. Recorded verbatim; the operator did not filter it.

---

## Security review — 009d, round 1

### BLOCKING

**B1 — Unstable `controls` can bypass an operator pause (FP-001).**

**Evidence:** `files/coordinator.py:90–94`, `files/components/policy.py:168–183,244–247,313–316`.

`next_step` passes `controls` directly to `policy.decide`. The policy enumerates it without enforcing an exact tuple. Neither layer rejects generators, iterators, mutable lists or hostile tuple subclasses.

**Failure scenario:** Supply a started log and a generator containing `PauseRequested()`. The first call returns `Hold(policy.Wait(z0_pause))`. Repeating the call with the same generator sees an exhausted collection and proposes a coder assignment. A hostile tuple subclass can likewise conceal a pause and execute caller-controlled code during enumeration.

This fails open at the governance boundary and violates determinism.

**Required repair:** Enforce `type(controls) is tuple` before policy evaluation, raising `TypeError` without inspecting elements. Add FP-001 regression cases for a generator, iterator, list and hostile tuple subclass, asserting that rejected inputs are never read. Keep the accepted policy unchanged.

### SHOULD-FIX

None.

### NIT

None.

### Other security checks

- **Reviewer independence:** The coordinator preserves the policy role and passes the ledger’s complete coder tuple directly to routing (`files/coordinator.py:107–113`). No independent exclusion bypass found.
- **Log integrity:** Ledger failures propagate unchanged (`files/coordinator.py:92`). No corrupt-log fallback found.
- **Routing history:** The router enforces exact tuples before enumeration (`files/components/routing.py:265–268`).
- **Configuration:** Exact-type checks match the approved RT-3 boundary (`files/coordinator.py:33–45,90–91`). Post-construction mutation remains the documented residual.
- **Side effects:** No infrastructure coupling, provider invocation, environmental access or ledger append found in production code.

Static review only. No code or tests executed. CO-3 and RT-1 through RT-3 remain open.

VERDICT: CHANGES
