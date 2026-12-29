# 009e brief review round 2 — Craftsmanship (Codex Goldfish)

Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the repaired brief at `bfdf73e`, the repair diff from `88ce0a0`, the round-1 findings verbatim, the 009e approval record (with items 7–8), the 009d brief, the four pinned components, the integration record, FP-001 and the baseline. Commands run (audited): read-only only. Tokens: 22,484. Run 2026-12-29T00:15:31Z�2026-12-29T00:16:39Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-brief-r2/`. Recorded verbatim; the operator did not filter it.

---

# 009e brief review — Craftsmanship

**Round 2 · Independent static review · Codex**

The repair resolves most of the original craftsmanship concerns. The increment remains appropriately scoped to Z0 item 7, and the revised architecture can be implemented without changing the accepted components. Three contract issues remain.

## Round-1 findings

| Finding | Status | Evidence and assessment |
|---|---|---|
| B1 — Import allowlist | RESOLVED | `brief.md:37–56, 236`. Per-module allowlists permit the necessary standard-library facilities and inward dependencies. E8 can enforce them. |
| B2 — Reproducible RT-3 contract | RESOLVED | `brief.md:118–148, 234`. The schema, canonical encoding, duration representation, literal vector and integrity claim are specified. The digest itself remains unverified under static review. A newly introduced conversion failure is discussed below. |
| B3 — Persistence and result branches | RESOLVED | `brief.md:150–184, 207–221`. The write procedure specifies ledger rejection, record extraction, anchor advancement and acknowledged results. Both public result unions have defined reason vocabularies. |
| B4 — Routing-history composition | RESOLVED | `brief.md:195–206, 233–235`. Both control containers are checked before writes. The stable merge specifies equal-time precedence, malformed elements and preservation of source order. Routing retains eligibility decisions. |
| S1 — Cohesive decomposition | RESOLVED | `brief.md:186–191, 193–213`. The steps explicitly describe orchestration order and identify cohesive helper responsibilities. The baseline §5 limits are achievable. |
| S2 — Unreachable ownership test | RESOLVED | `brief.md:74–85, 93–101, 237`. E9 now exercises competing acquisition, expiry, successor recovery and stale release without requiring reentrant acquisition or lease injection. |
| S3 — Runner exception handling | RESOLVED | `brief.md:65, 208, 217–221, 232`. Expected execution failures cross the port as typed results. Unexpected exceptions propagate, preserving the adapter boundary and baseline §3. |
| N1 — Port placement | RESOLVED | `brief.md:41–44, 51–54, 58–67`. The ports ring and shared transport types have an explicit module. Fakes need no use-case dependency. |
| N2 — Approval provenance | RESOLVED | `brief.md:9, 30–35` and `approval.md`. The supplied record now contains the cited verbatim items 7–8 and the December 29 refinements. |

## New findings introduced by the repair

### BLOCKING — E10 requires an impossible regression fixture for `start`

**Evidence:** `brief.md:113–116, 176–182, 238`.

E10 includes `start` in its requirement for a reading earlier than a durable instant. The prescribed `start` procedure refuses every non-empty log before reading the clock. An empty log has no durable instant against which a valid UTC reading can regress.

**Failure scenario:** A coder seeds a log with `Started(T, …)` and supplies `T - 1 second` to test regression at start. The required procedure returns `StartHalted(not_empty)` without consulting the clock. With an empty log, the same otherwise valid reading succeeds. Neither fixture produces the required regression result.

The acceptance criterion must distinguish malformed readings at start from chronological regression during an existing cycle. The former is reachable under the specified procedure.

### SHOULD-FIX — External cooldown conversion has an untyped failure path

**Evidence:** `brief.md:120–127, 234`; `components/routing.py:68–90`; craftsmanship baseline §3.

The new schema accepts an exact integer for `cooldown_seconds`. Constructing a `timedelta` from that integer can raise `OverflowError`. The specified error mapping covers only `ValueError` and `TypeError`.

**Failure scenario:** An otherwise valid configuration containing `cooldown_seconds = 10**30` passes every shape check. Duration construction raises `OverflowError` before `RoutingConfig` receives a value. A literal implementation leaks an exception instead of returning `ConfigError`.

Map duration-construction overflow to `ConfigError("cooldown_seconds")` at the configuration boundary. This requires no duplicated routing rule or new abstraction.

### SHOULD-FIX — `start` lacks an explicit unconditional lease-release guarantee

**Evidence:** `brief.md:176–184, 188–191, 217–220`.

The repair explicitly requires `try/finally` cleanup for `run_once`. The separate `start` procedure lists release as its final sequential step, following several early-return and exception paths. The explicit unconditional cleanup requirement is scoped to `run_once`.

**Failure scenario:** A coder implements `start` in the listed order and returns `StartHalted(not_empty)` immediately upon discovering an existing log. The acquired lease remains valid. Every subsequent cycle receives `BusyResult()` until expiry. An invalid configuration causing `digest` to raise creates the same problem.

Apply the existing successful-acquisition cleanup guarantee to both public operations, including exceptions and early returns.

## Scope and architecture assessment

- **Minimality:** The four ports, fake adapters, configuration boundary and application cycle fit the approved increment. No real adapter, scheduler, composition root or additional domain abstraction is warranted.
- **Hexagonal boundaries:** The revised allowlist supports inward dependencies and preserves the accepted coordinator's independent restrictions.
- **Domain ownership:** Ledger validation, budget decisions and routing eligibility remain with their accepted components. The exact clock predicate is necessary at the application boundary before persistence. It can be shared locally between clock checking and history composition without modifying routing.
- **Complexity:** The specified helpers permit a small lease-owning orchestrator. In particular, `_complete` can own final clock validation and outcome persistence, while `_recover` can own the optional recovery branch. No baseline exception is inherently required.
- **Result clarity:** The distinction between store markers, cycle results and start results is clear. The remaining gaps concern the concrete failure and acceptance paths identified above.

The unreachable E10 requirement prevents unconditional acceptance of the brief as written. Under the bounded two-round policy, this verdict escalates to Z0.

VERDICT: CHANGES
