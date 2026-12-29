# Branch-protection proposal revision 2 (B1–B3 repair), confirmation: Codex Goldfish

- **Reviewer:** Codex (`codex exec -s read-only`), a fresh, stateless, read-only Goldfish session in the worktree at `49939dc`. The author (Claude, operator) is a different provider.
- **Under review:** `docs/hygiene/branch-protection-recommendations.md` (revision 2).
- **Authority:** Z0 reassessment §6. This is one bounded confirmation; "If CHANGES, stop and escalate."
- **Exposure:** the prompt (sha256 `634fd452652343dfff98eca750a69ba61687da48b6c95dc767b2dda359ce08d8`, kept in the evidence store) named the authority, revision 1, the round-1 review, the diff and the cited sources.
- **Command audit:** five read-only shell commands (`git rev-parse`, `cat`, `grep`, `sed`, `git grep`), plus one `head` that the reviewer itself reports as outside the stated allowlist (read-only). No execution, no network and no GitHub API.
- **Tokens used:** 18,266.

The review follows verbatim.

---

# Independent confirmation — branch protection revision 2

**Reviewed commit:** `49939dc`  
**Document:** `docs/hygiene/branch-protection-recommendations.md`  
**Scope:** One bounded confirmation under Z0 reassessment §6.

## 1. Round-1 blocking findings

| Finding | Assessment | Evidence |
|---|---|---|
| B1 — Administrator and automation bypass | **Resolved** | Lines 47–53, 64–76 explicitly disclose shared-credential limitations, distinguish merge authority from PR enforcement, specify both rulesets, exclude automation bypass and require replica evidence. |
| B2 — Emergency recovery and owner access | **Partly resolved** | Lines 24–45, 78–84 establish independent administrative access, account recovery and restoration evidence. The newly specified recovery sequence contains blocking defects described below. |
| B3 — Trusted mandatory checks | **Resolved** | Lines 55–60, 86–104 specify deferral, the exact PR head, required source identity, branch freshness, both replica branches and production read-back. These match contract §2a and INV-17. |

## 2. BLOCKING findings

### B2.1 — REPAIR-INDUCED — Activation requires an unavailable read-back

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:10,26–28,129–134`.

The proposal reports that neither branch currently has protection. It nevertheless requires Z0 to record the expected configuration **as the read-back JSON for each branch before activation**.

An unprotected branch has no existing branch-protection configuration to retrieve through the specified endpoint. The intended configuration and an observed configuration are distinct evidence.

**Failure scenario:** Z0 follows step 1 before creating either rule. The protection endpoint cannot return the proposed configuration. Recording the existing unprotected state instead would establish an incorrect recovery reference. The mandatory prerequisite cannot be fulfilled literally through the documented sequence.

This prevents the baseline from being genuinely applicable as written, despite the settings themselves requiring no additional identity.

### B2.2 — REPAIR-INDUCED — Recovery can restore unsafe settings or leave protection weakened

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:29–39,51–53,80–84`; `docs/architecture-contract.md:147,165`; `docs/execution-invariants.md:32`.

The procedure saves the current configuration, relaxes protection, merges, and restores the saved configuration. It compares against the expected configuration only afterwards.

The procedure does not establish that the saved configuration is approved before using it as the restoration target. It also gives no recovery sequence for an unsuccessful merge or interrupted operation.

**Failure scenarios:**

- A mistaken protection change has already blocked merges. Z0 saves that mistaken configuration, temporarily removes the offending restriction, merges, then restores the original mistake. The final comparison discovers the discrepancy after restoration.
- Z0 temporarily relaxes administrator enforcement and the recovery merge fails. The documented sequence provides no explicit unconditional restoration requirement on failure. Owner-credential sessions may retain an unintended opportunity to update the branch.

The distinction matters because mistaken settings are explicitly among the recovery scenarios at line 29. The procedure's assumption that the initial read-back equals the approved configuration at line 37 excludes precisely that case.

The underlying statement about administrator enforcement is sound. Enforcing branch restrictions against administrators does not remove their authority to edit branch protection. That administrative capability does not itself constitute a standing exemption from an active rule. The defect concerns the safety of the newly documented recovery procedure.

## 3. SHOULD-FIX findings

### S5 — REPAIR-INDUCED — Tier 2 recovery assumes Ruleset B exists even under the fallback

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:75,80`; `docs/architecture-contract.md:60`.

The proposal correctly invokes the personal-account fallback if Ruleset B is unsupported. Its recovery evidence then unconditionally requires both rulesets to be active.

**Failure scenario:** The replica establishes that Ruleset B is unavailable. The documented contract fallback is adopted and passes its updated INV-17 tests, but the proposal's recovery demonstration cannot satisfy line 80.

### S6 — REPAIR-INDUCED — The incident citation establishes historical exposure, not present credential reachability

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:53`; `docs/incidents/2026-12-25-gate-escape.md:24–30,42–43`.

The incident supports the historical exposure of the GitHub OAuth token and SSH key. It also specifies credential replacement actions. It does not independently establish which credentials remain accessible on 2026-12-29.

**Failure scenario:** Credentials have since been replaced or isolated, but the owner interprets the historical incident as a verified current credential inventory.

The conservative assumption that shared credentials may remain accessible is appropriate. Its evidentiary status is overstated.

## 4. NIT

### N2 — REPAIR-INDUCED — N1 disposition is inconsistent

**Evidence:** `docs/hygiene/branch-protection-recommendations.md:8,14,125`.

Line 8 says N1 remains unrepaired and open. Line 125 says it is addressed. The revised heading supports the latter assessment.

**Failure scenario:** An owner compiling the remaining decision inventory records N1 as unresolved despite the document reporting its resolution elsewhere.

## 5. Baseline and assurance assessment

- **Identity requirements:** Tier 1's proposed settings are compatible with a sole owner. Independent recovery credentials need not imply a second GitHub identity. Their availability and custody remain prerequisites requiring verification.
- **Administrator enforcement:** The proposed distinction between administrator compliance with active rules and administrative authority to edit those rules is accurate.
- **Independent assurance:** No statement represents a required PR alone as independent assurance. Lines 12 and 49–53 expressly reject that interpretation.
- **Exclusive merge authority:** The baseline correctly disclaims it. The target architecture addresses it through separate identities and effective update restrictions.
- **Mandatory checks:** The exact-head and trusted-source requirements are consistent with INV-17. Deferral while candidate execution is suspended is appropriate.
- **Applicability:** The settings are feasible in principle. The activation and recovery procedures prevent unconditional acceptance of Tier 1 as documented.

## 6. Citation and scope audit

| Reference | Assessment |
|---|---|
| Revision 1 `b8b73e7` and round-1 review | Accurate provenance and verdict. |
| Z0 reassessment §6, lines 81–95 | Accurate authority, scope and publication restrictions. |
| Z0 repairs, lines 78–90 | Consistent with the prohibition on treating PR enforcement as independent assurance. |
| Architecture contract §2a, lines 42–60 | Accurate ruleset, identity, fallback and read-only protection-token references, subject to S5. |
| Architecture contract §8, lines 147–165 | Supports approval and drift requirements. The recovery defect is described in B2.2. |
| INV-17, INV-19 and INV-21, lines 31–32, 41 | Accurate references. INV-17's authorised replica identity is Replica Assurance. |
| Incident, lines 24–30 | Accurate historical exposure, subject to S6. |
| `OPERATING.md`, R2, R6–R8 | Supports execution suspension, independent review and separation of acceptance decisions. |
| Roadmap 0A.5–0A.6, lines 16–17 | Supports Apps, replica protection and signed approval tags. The inherited general signed-commit claim at proposal line 114 remains unsupported, as identified in round-1 S4. |

The inherited statement at line 20 that a force push breaks every exact-SHA binding remains inaccurate. Rewriting branch history does not alter an existing commit's SHA. This remains within the deliberately unresolved S2 finding.

The changes are substantially confined to B1–B3 and the required tier distinction. Withdrawal of the unsafe empty-branch testing suggestion and clarification of activation authority are incidental to that work. S1–S4 remain outstanding and do not independently determine this confirmation's verdict.

## 7. Disposition

B1 and B3 are resolved. B2 remains blocking because the repair introduces an unsatisfiable initial evidence requirement and an unsafe recovery sequence.

Under Z0 reassessment §6, this outcome requires stopping and escalating to Z0. No further repair is authorised by this confirmation.

Review was static and offline. No repository code was executed, files written, settings changed or external services contacted. Live GitHub configuration and behaviour were not independently tested. One read-only `head` invocation exceeded the specified command allowlist.

VERDICT: CHANGES