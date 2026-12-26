# 008 decomposition review, round 2

## Summary

Static review of `b75df92..9376c25`. No code, builds, probes or network access. Keep all three briefs proposed for Z0 disposition. The blocked parent, order, roles, repair limits and single combined acceptance gate are preserved. The fault catalogue and assertion helpers fit the scope as test infrastructure only (D:41,121). I found no new runner architecture. Every source finding has a nominal destination. Several still lack a way to earn valid evidence, and the closure rule permits partial evidence.

D and P denote `docs/increments/008-decomposition.md` and `docs/increments/008-isolation-boundary.md`. R1 and R2 denote `docs/reviews/008-round1-codex.md` and `008-round2-codex.md`. ADR6 and ADR7 denote `docs/decisions/0006-008-decomposition.md` and `0007-verification-environment.md`. IDs in the table are from `docs/reviews/008-decomposition-round1-codex.md`.

## Round-1 status

| ID | Status | Evidence |
|---|---|---|
| B1 | PARTLY RESOLVED | D:58–107,113 adds offline inputs, independent checks and review before red. Seal order, restore and WSL checks remain inconsistent. |
| B2 | PARTLY RESOLVED | D:47–52,209–225 separates production, history and replicas. C-15 verifies only the rehearsal. The actual privileged copy lacks a required WS record. |
| B3 | PARTLY RESOLVED | D:33–41,112–117,136 separates subject and outer check. DF still requires a defective baseline for resolved tests and conflicts with the comparison rules. |
| B4 | PARTLY RESOLVED | D:17–25,121–143 adds tags, controls, inventories and hashes. Equal incomplete collections and unchanged errors can still qualify. |
| B5 | PARTLY RESOLVED | D:153–172,201,212,225 separates pipes, Git, disposal, build and receipt cases. Confirmed-absence failures and actual image binding lack decisive assertions. |
| B6 | PARTLY RESOLVED | D:183–201 restores most individual observations. Distinct T6 cases share credit and DF does not specify how to prove several repairs. |
| B7 | PARTLY RESOLVED | D:209–226 supplies synthetic pairs and real steps. Closure can omit either half and W5 replica evidence remains underspecified. |
| SF1 | PARTLY RESOLVED | D:111,119,203,232–239 and all three briefs:13–19 align the cap, assign discovery and separate component GO. The event list and closure predicate disagree. |
| SF2 | RESOLVED | D:173–175 specifies early limits, bounded descriptors, no following links, partial cleanup, typed refusal, failed records and receipt regressions. Method feasibility remains a general issue below. |
| N1 | RESOLVED | D:176,216–217 separates the inspected bootstrap from W3. `docs/progress.md:9–11` distinguishes scope approval from brief review for all three. |

## BLOCKING

1. **The seal cannot be reproduced as written.** D:66–91 hashes links and routes before removing the adapters, then requires the disconnected state to reproduce that hash. D:85,100–106 requires an attached input disk before attaching it. Matching an arbitrary sealed mount list also preserves any share already present. D:92–98 gives no sealed export identity or clean import check. An empty route table inside a namespace says nothing about inherited sockets or host mounts. The WSL alternative also loses ADR7:8's shared-kernel warning. Finalise isolation first, exclude host shares and forwarded access explicitly, then record the stable manifest and restore identity. Attach fresh transfer media once before checking them. Require independent, recorded passes for the actual users and backend before any reviewed code, including privileged rehearsals (D:48 versus 105). Require equivalent checks for other hypervisors. Either specify a verified clean WSL import, credential-free environment and isolated transfer with the residual risk, or use only the VM. Never let the runner attest these conditions (ADR6:14–15, ADR7:7–11).

2. **The reviewed tree can differ from the executed tree.** D:103–105,126–136 checks a commit and then uses `git archive`. An attribute outside `tests/` can omit or substitute bytes while the recorded test tree stays identical (P:23, R2:36). An archive also lacks the Git objects needed by the real build checks at D:162–166. C-15 (D:223) is SN only. C-17's real comparison of base and path cannot verify the actual privileged inputs. Require Z0 to compare exact paths, modes and raw bytes independently against the reviewed commit before execution, imports or privileged use, including on the workstation. Keep the verified repository available for Git-dependent cases. Freeze external configuration, fixtures, environment and collection inputs too, with an explicit allowed correction diff. Record the actual input comparison for each run.

3. **Several cycles have no truthful baseline.** D:34,37,112–117,139,184–185 requires the old T1 and T5 tests to miss a fault or error despite R2:16–17 crediting both. RC for a test inherits the same requirement. A DF subject passing on a fault or failing during setup cannot satisfy the universal tagged-failure transition. B-16 and B-18 (D:198,200, R2:46) need an outer observation of the missing label check or wrong message. A generic old error could be an unrelated setup failure (ADR7:13). D:112 even permits committing the changed subject before the baseline. Freeze the original subject until the fix. Define a separate DF comparison with a healthy outer check, exact old symptom, verified fault application and results per clean and faulted copy. Require the corrected subject to reject each fault for the intended reason. For already sound cases use confirmation with sensitivity checks and no historical failure requirement. Apply that distinction also to RG rows such as A-13, A-14 and A-25 where R2:13–14,65 reports existing protections or unverified compatibility. Allow reviewed new confirmation tests where none exists. Keep all weakened copies in disposable replicas.

4. **Matching reports can still hide failed verification.** D:121–141 compares two observed lists without an independently reviewed expected inventory. The same omitted module or non-target collection error can survive both runs. A tagged failure can interrupt the test before its control or teardown assertion. No outer exit or completed control record is required in the run schema. Require expected IDs and cases before execution, normal collection and process completion with the expected status, positive controls and independent teardown even on failure, and actual operation, status and cause per target. Reject setup, collection and teardown errors globally. Distinguish any explicitly tracked existing non-target assertion failures from errors. Require clean final outcomes across the entire combined suite (D:19–22), with protected Z0 capture independent of the subject.

5. **An obligation can close with half its evidence.** D:29,35–39,209–226,232–237 allows green *or* WS for SN-then-WS, lacks WS and ST events, and gives static edits no normal closure. SN fixes have no defined before/after rule, and the log cannot distinguish a rejected attempt from a credited one. Require all listed stages in order, including paired SN results before WS, a frozen failing case before correcting defective evidence logic, explicit ST review and RC confirmation, and both applicable cycle decisions before component GO. Record each attempt, invalid run, correction, component CHANGES and combined outcome with immutable references and retain prompts (ADR7:5,12–16). Keep DZ explicit and reasoned, distinct from execution. Preserve D:25 and P:99's narrowly labelled unsupported reversal exception. No disposition supplies missing combined evidence.

6. **A still permits the original false success.** D:158–161 requires failed removal with confirmed absence to be recorded separately but only demands FAIL on uncertainty. A successful absence query after failed removal could still yield PASS (R1:15, R2:32). Require a failed verdict and record for each operational fault even with confirmed absence, bounded independent attempts through interruption, and separately test freezing and stopping on uncertainty. D:162–168,225 checks staged inputs, labels and installation paths without requiring an independent comparison of the running container's full image ID with the protected build mapping (R1:17,74, R2:13,87). Require that comparison, a mismatched-ID case with plausible labels, and an extra image variable with exact startup keys and values (R1:19). Exercise actual changed brief selection and genuine absence through both public paths (D:169–172, R2:38).

7. **Some B and C observations can still disappear.** D:188 combines capability and device checks under one tag. D:191–197 does not require the policy edit's specific permission error, actual successful writable reversal, both sleepers observed alive then absent, or the exact sole failing diagnostic before the approved rule change. Require separate results for these and the late writer's full operation set (R1:29–36, R2:44–46). D:218–222 must require route-specific W4 errors and a successful launcher rootless control, and exact separate status, stdout, stderr and requested identity for both targets through each supported W5 replica tool. A retained identity alone loses R2:56's evidence. Require explicit verified absence and reject extra output, failed discovery and incomplete positives (R1:46–48, P:98–99). Bind expected source and UID independently of the producer and test wrong source and run as well as UID and revision (D:209–211, R2:48).

## SHOULD-FIX

1. **Make split cases traceable.** D:147,156–177,183–203,209–228 calls every row one case. Give multi-fault rows stable subcase identifiers and require every subcase in the record. Specify the fault and expected observation at test review for each DF case, including observer defects where removing a runner control alone cannot demonstrate the defect. Keep the three-obligation cap. Use static review for the one-helper structure (B-20) and check both the discovery setting and preserved default exclusions (B-21).

Coverage cross-check below lists destinations, subject to the findings above. R2's carry-forward tables at R2:11–26,64–68,76–77 follow the corresponding R1 rows.

| Source in order | Obligations in the same order |
|---|---|
| R1 B1–5 | A-01–04 / A-06–09 B-19 C-04 / A-10–13 B-15–16 C-15 C-17 / A-14–16 / A-17–20 |
| R1 B6–10 | B-02 / B-03 / B-01 B-04–09 / B-10–12 / B-13–14 B-17 |
| R1 B11–16 | C-01–03 / C-05–06 / C-07 / A-24 C-08–09 / C-10–12 / C-13–14 |
| R2 B1–5 | A-05 / A-04 A-06–09 B-19 C-04 / A-10–12 C-17 / C-15 / A-17–20 |
| R2 B6–9 | B-04–05 / B-07–08 / B-09–11 / B-13–16 B-18 |
| R2 B10–15 | C-01–03 / C-05–07 / C-08–09 / C-10–12 / C-13–14 / C-16 |
| R1 and R2 SF1–5, R2 SF6 | A-22 / A-15–16 A-25 C-11 / C-16 C-18 / A-23 / C-19 / A-21 |
| R1 and R2 N1–2, R2 N3 | B-20 / B-21 / C-20 |

## NIT

1. D:18 points to §6 for closure. Point to §7, as the briefs do.

VERDICT: CHANGES
