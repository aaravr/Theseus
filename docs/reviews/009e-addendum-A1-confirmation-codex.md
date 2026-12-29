# 009e Addendum A1 — bounded static confirmation (Codex Goldfish)

Authority: Z0, 2026-12-29. This is one bounded confirmation, and no repair is authorised. Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed), covering correctness, security and craftsmanship in one pass, over a scratch input folder: Z0's addendum mandate verbatim, the addendum at `18dcc23`, the accepted brief at `df40fd1`, the round-3 reviews, the approval record, the four components, FP-001 and the baseline. **Exposure:** the reviewer was deliberately given the round-3 reviews whose BN findings the addendum addresses. Commands run (audited): read-only only. Tokens: 22,859. Run 2026-12-29T00:45:02Z�2026-12-29T00:45:44Z. Evidence: `~/theseus-evidence/codex-logs/codex-009e-a1-confirm/`. Recorded verbatim; the operator did not filter it.

---

# 009e Addendum A1 — Independent static confirmation

**CHANGES.** The cooldown arithmetic is sound, but the mandatory FP-001 coverage remains incomplete and the release-failure wording overstates the guarantee.

Read-only review covering correctness, security and craftsmanship. Prior round-3 findings were deliberately supplied. No code or tests were executed. No repairs were made.

## BLOCKING

### B1 — E12 does not establish rejection before traversal for the configuration mapping

**Evidence:** `addendum.md:29–36`, `brief-accepted.md:182–187`, FP-001 Remedy 1–3.

E12(a) instruments a `dict` subclass, but E12(b) requires only rejection of a non-dict `Mapping`. Neither requires generator, iterator or list inputs at the outer `raw` boundary. E12(c) exercises those unstable inputs at the separate roster boundary.

**Failure scenario:** An implementation calls `dict(raw)` on non-dict inputs before rejecting them. It consumes an iterator of key-value pairs or invokes an arbitrary mapping's iteration and lookup methods. It subsequently returns `ConfigError` and can satisfy every specified E12 assertion.

The accepted production rule requires rejection before traversal. The mandatory matrix does not establish that property across the applicable outer-boundary inputs. All these fixtures are reachable through `load_config(raw: object)`.

### B2 — Release failure still asserts an unsupported lease state

**Evidence:** `addendum.md:19–25,44–45`, `brief-accepted.md:84–99,155–159`.

Line 45 states that the lease “has ended” through invalidation or production expiry. Neither conclusion necessarily holds when the exception propagates.

**Failure scenario:** A fake raises before invalidating the current lease. The caller catches the exception and immediately attempts another acquisition. It receives `Busy` indefinitely unless the expiry hook is invoked. A production adapter can likewise leave the lease valid until its future deadline.

A1.1 correctly describes these limitations. A1.3 contradicts them. Consequently BN-3's release-failure correction does not meet the owner's mandate.

## SHOULD-FIX

### S1 — Idempotency conflates submission with successful commitment

**Evidence:** `addendum.md:40–43`, `brief-accepted.md:235–241,285,324` E9(c).

**Failure scenario:** A reads candidate X and loses its lease. B commits X's crash. A resumes and submits its independently constructed crash against its earlier log and anchor. Local ledger validation can succeed against that stale log, while the store rejects the append.

The durable guarantee is exactly one committed closure and charge for X. Submission itself is not excluded. The distinction matters because the accepted brief deliberately exercises this interleaving.

### S2 — E8's syntactic gate provides incomplete evidence for the arithmetic prohibition

**Evidence:** `addendum.md:73`.

**Failure scenario:** `duration = config.routing.cooldown` followed by `deadline = now + duration` passes the specified name-based probe. At the maximum valid instant, even a one-second cooldown overflows.

The explicit prohibition is sound. The proposed probe detects only a subset of violations and cannot independently establish compliance.

## NIT

### N1 — File inventory contradicts the revised numeric domain

**Evidence:** `addendum.md:48,55–58`.

**Failure scenario:** A coder follows the corrected inventory and declares `COOLDOWN_SECONDS_MIN`, despite the later explicit instruction removing it.

### N2 — JSON precision claim is insufficiently qualified

**Evidence:** `addendum.md:71`.

**Failure scenario:** A downstream consumer parses the JSON number through binary64 and reserializes it before hashing. The signed-int64 range alone does not establish general JSON interoperability or identical canonical bytes.

The specified Python integer encoding and signed-int64 representation are safe. The broader interoperability claim needs separate justification.

## Confirmation of remaining items

| Item | Assessment |
|---|---|
| BN-1 | Correctly distinguishes automatic production expiry from manual fake expiry. |
| BN-2 E11 | Required container cases are reachable through both operations. The differing `Record` subclass outcomes agree with startup ordering and `ledger.py:545–572`. |
| BN-2 E12 roster | Generator, iterator, wrong concrete container, hostile subclass, element subclass and mutation cases are covered. |
| BN-3 inventory and step 6 | Previously omitted declarations and grammatical remnant are addressed, subject to N1. |
| Cooldown derivation | Correct. The 8,000-year interval contains 2,921,940 days. Its largest valid elapsed duration is one microsecond short of 252,455,616,000 seconds. |
| Conversion and digest | The maximum converts safely to `timedelta`. Its microsecond encoding, 252,455,616,000,000,000, fits signed int64. |
| Routing arithmetic | `components/routing.py:155–160,206–208,215–252` validates instants and uses elapsed-time subtraction. The maximum-duration comparison is safe. |
| Scope | No unrelated architectural reopening, new port, component modification or substantive increment expansion identified. |

**Disposition:** Stop and escalate to Z0 under the supplied authority. This static confirmation grants no implementation or verification authority.

VERDICT: CHANGES
