## Round 1 craftsmanship findings

| Finding | Status | Evidence |
|---|---|---|
| B1 — Decision complexity | **Resolved** | The table now specifies behaviour. Cohesive helpers handle holds, terminal conditions and launch selection, with precedence remaining explicit in `decide` (`brief.md:106–122,140–144`). |
| B2 — Typed rejection contract | **Resolved** | One frozen `Rejected` record, a `RejectReason` enum, zero-based indexing and unchanged propagation through `decide` are specified (`brief.md:69–78,106,136`). |
| S1 — Control input annotation | **Resolved** | The validating boundary accepts `tuple[object, ...]`, accommodating unknown controls without weakening the valid control records (`brief.md:55–60,161`). |
| S2 — Fragmented counting | **Resolved** | Shared classification and assignment association are permitted. Ledger string comparisons are local, with one role conversion point (`brief.md:54,80–100,145`). |
| N1 — Repeated process and sizing guidance | **Partly resolved** | The redundant metric table and production-line estimate are gone. Some execution and publication constraints remain repeated (`brief.md:19–22,138–148,187–192`). |

## BLOCKING

None.

## SHOULD-FIX

**S1 — Make configuration immutability explicit.**

`brief.md:61` specifies typed constructor arguments and validation through `__post_init__`, but does not explicitly require `PolicyConfig` to be frozen. A mutable implementation could invalidate its bounds after construction. The baseline requires configuration to be a typed, frozen value object validated once (`craftsmanship-baseline.md:34,38–44`).

**Change:** Describe `PolicyConfig` explicitly as a frozen dataclass. Retain construction-time `ValueError` for invalid configuration.

**S2 — Avoid concentrating all eight non-launch guards in one helper.**

The revised decomposition is feasible, but `brief.md:140–142` could be interpreted as assigning rows 1–8 to one helper. Eight independent guards already yield cyclomatic complexity 9, before compound conditions (`brief.md:110–117`; `craftsmanship-baseline.md:62,71–77`).

**Change:** Clarify that `decide` may retain leading precedence guards, such as pause and not-started, while delegating the remaining hold and terminal conditions. Allow cohesive decomposition without prescribing an exact helper count. No additional abstraction is needed.

## NIT

**N1 — Consolidate the remaining repeated process constraints.**

The standing rules and completion criteria repeat the publication prohibition and deferred verification requirements (`brief.md:19–22,187–192`).

**Change:** Keep the standing rules and reference them from the completion criteria. Preserve the explicit record of pending executable verification and assurance admission.

## Overall assessment

The domain boundary is clean. The production allowlist, read-only ledger dependency, routing independence and exclusion of time and I/O satisfy the approved architecture. No port is warranted (`brief.md:36–42,146,169–174`; `craftsmanship-baseline.md:22,51,138–143`).

The public API is small and comprehensible. Expected control failures have typed results, and invalid configuration remains a construction error. The policy consumes projected ledger completion and assignment membership without duplicating ledger validation (`brief.md:46–54,80,119–129`; `ledger.py:57–78,241–250`). The named capacity constant is a justified restatement of an unexported contract bound (`brief.md:65`; `ledger-brief.md:65`).

Standard risk and the two review perspectives remain appropriate. The remaining recommendations do not prevent implementation within the approved baseline.

Static review only. No code, tests or builds were executed, and no files were changed.

VERDICT: GO