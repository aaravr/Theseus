## Blocking findings

1. **§5 drops mandatory increment review.** `increment_review.py:1–12` explicitly makes a passing code increment provisional. Only an independent review closing every finding admits it. The proposed loop admits after the gate and reviews only at group end. That weakens an existing user-mandated safeguard. Restore increment review, amendment, re-gating and verification. Preserve the verification-only exception. Also repeat the full group gate after every fix, as `review_group()` requires.

2. **§§1–3 do not enforce independence end to end.** The provider-set rule is sound, including discarded attempts and fixes, but enforcement at selection alone is insufficient. Bind actual provider, model and adapter identity to trusted launch and review evidence. Derive `coders(scope)` from durable records across restarts, repair lists and group boundaries. Apply exclusion to verification and end review too. Revalidate independence when reusing cached reviews or closures. Today `reusable_review()` and `review_group()` have no such check. The roster refusal rule also contradicts the proposed dual-role roster. Reject conflicting assignments, not dual-role capability.

3. **§4 conflicts with the existing admission protocol.** `launch_coder_holding()` exports and records a hand-back even on nonzero exit. `record_coder_attempt()` requires a complete transcript, and another launch is forbidden while a hand-back remains ungated. A quota exit can therefore wedge the dispatch or consume a repair. Define a durable, non-gateable interrupted-attempt outcome before export, retaining provenance and usage. Preserve pending legitimate hand-backs and terminal stops across crashes. Codex also needs explicit transcript validation compatible with admission.

4. **Failover can loop indefinitely.** Infrastructure failures trigger substitution but no cooldown. The same highest-priority provider can win repeatedly. Timeout and ordinary failure semantics are unspecified. Define bounded retries, exclusion, deterministic tie-breaking, persisted cooldowns and missing-usage handling. Distinguish provider outages from containment failures and candidate refusals. Never let model-authored quota text excuse a failed candidate.

5. **Repair accounting is underspecified.** Existing review findings have their own counter (`increment_review.py:199`), separate from gate outcomes. Specify whether the proposed two repairs are shared across both, and exactly which transitions consume them. Test mixed gate failure, review finding, provider switch and restart. Neither substitution nor a fresh fix list should silently renew an exhausted allowance.

6. **The initial roster cannot execute §5–6.** Nobody is assigned planner or verifier. Only OpenAI can test or write acceptance material. Define executable assignments and explicit safe stops for unavailable mandatory roles, including finalisation. The stated goal permits notified pauses, but the plan cannot promise uninterrupted progress through every single-provider outage.

## Non-blocking findings

- **§7–8:** Add adversarial tests for stale review reuse after coder changes, provider aliases sharing a backend, reviewer failure with stale output, crash between export and ledger append, and attempted closure after a fix without a fresh group gate. Exercise reviewer failover and restart in the pilot. Scripted command seams alone cannot prove real adapter isolation or transcript compatibility.
- **§9:** Conditional approval is reasonable, but the bootstrap is circular. Codex coding and isolated Claude review are themselves deliverables. Build and prove those paths under today's approved arrangement first, then switch with user approval. Claude review still consumes Claude quota, so this arrangement alone does not remove that dependency.

The architecture is viable. The current plan weakens admission and leaves unattended recovery insufficiently specified.

NO-GO