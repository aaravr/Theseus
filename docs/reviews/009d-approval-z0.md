# 009d approval record

**Z0's decision, 2026-12-28, quoted verbatim:**

> D1: integrate the statically accepted remediated ledger revision into the 009d feature branch. Record the exact component revisions. No merge into develop or main.
>
> Claude authors the 009d implementation and Codex independently reviews it using fresh Goldfish contexts covering correctness, craftsmanship and security.
>
> Authorise two review rounds with one permitted repair. A second CHANGES escalates to me.
>
> Approve a cohesive, immutable CoordinatorConfig containing the execution and routing configurations, provided it represents a meaningful domain concept rather than an artificial parameter-count workaround.
>
> Keep 009d minimal. It must compose the existing components without duplicating domain policy, provider eligibility rules or ledger validation. No infrastructure coupling, provider invocation or environmental side effects.
>
> Preserve CO-3 and RT-1 to RT-3 as explicit obligations. Establish and document the routing configuration validation boundary. Do not silently waive strict typing or missing regression verification.
>
> Record that 009d belongs to the deterministic governance kernel, which will eventually serve the persistent Supervisor Agent and the specialised multi-agent architecture. Do not expand this increment to implement those agents.
>
> All existing containment restrictions remain in force. Static acceptance is not executable verification or formal admission.

**Approved brief:** `docs/increments/009d-application-coordinator.md` at the commit that records this approval. It was drafted at `7ac0435` and updated for the decisions above. No separate brief review cycle was authorised, so none was run.

**D1:** integration commit `7009d77`. The component revisions are listed in the brief.

**Candidate interval for code review:** from the commit recording this approval (exclusive) to the last implementation commit.

## Code review GOs

Candidate: `0345af3` (tests `41febe7`, code `391f8ad`, the single repair `0345af3`). Round 1: correctness GO, security CHANGES (B1: unstable `controls` could hide a Z0 pause, FP-001), craftsmanship GO. Round 2, three fresh Codex Goldfish, quoted verbatim:

1. Correctness (`docs/reviews/009d-code-round2-codex-correctness.md`): "The repair resolves both round-one correctness findings and addresses the controls bypass without introducing a correctness regression." … "VERDICT: GO"
2. Security (`docs/reviews/009d-code-round2-codex-security.md`): "B1 — Unstable controls bypass Z0 pause | **Resolved**" … "VERDICT: GO"
3. Craftsmanship (`docs/reviews/009d-code-round2-codex-craftsmanship.md`): "Both round-1 craftsmanship findings are resolved. The repair is cohesive, proportionate and within the approved scope." … "VERDICT: GO"

**009d is statically accepted** in all three required dimensions. The review budget is used up: two rounds, one repair.

**Shared round-2 nit, applied as bookkeeping and not as a code repair:** FP-001 had overstated the evidence. The plain-list case is shown rejected, not shown unread, and the hostile subclass instruments iteration and length but not indexing. The FP-001 wording was corrected in the acceptance commit. The test is unchanged.

**Open obligations, preserved:** CO-3 (ledger strict typing), RT-1 to RT-3 (routing) and PO-1 (the policy's `controls` container check, guarded at 009d's boundary).

## Status

- **Executable verification:** pending.
- **Assurance admission:** pending.
