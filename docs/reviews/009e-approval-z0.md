# 009e approval record

## Z0, 2026-12-28, items 7 and 8, verbatim

> 7. Prepare the smallest possible runtime increment: explicit ports, fake adapters, durable assignment and outcome handling, and the application-level execution cycle.
> 8. Do not add live provider execution, unattended dispatch or publication until the appropriate execution boundary and controls are approved. Keep resolving 0A.R as the critical path to executable verification.

(Added in brief round 2. Round 1 cited these items, but the supplied record did not contain them: security N1, craftsmanship N2.)

## Z0, 2026-12-29

Z0's decision, item 4, verbatim:

> **4. 009e runtime-cycle brief**
>
> All four proposed decisions are approved, subject to the following refinements:
>
> - Roles: Codex implements; Claude independently reviews correctness, craftsmanship and security.
> - Real store adapter: defer to a later increment. Define the required persistence contract without prematurely implementing the adapter.
> - Recovery: an abandoned open assignment receives a recorded crash. Recovery must be idempotent, and the brief must explicitly establish the conditions under which an assignment is considered abandoned rather than actively owned.
> - Clock: regression results in `Halted(clock_regression)`. Never clamp or silently normalise time.
>
> Incorporate `b992627` and any subsequent accepted prerequisite changes before implementation. Update the brief and submit it for independent static review.

And from item 6: "009e implementation is not yet authorised."

## Brief review

- **Author:** Claude, the operator.
- **Reviewer:** Codex, in fresh read-only Goldfish sessions, for correctness, security and craftsmanship. This keeps author and reviewer separated by provider.
- **Implementation roles:** Codex codes, Claude reviews, as Z0 fixed. They apply once implementation is authorised.
- **Bounded policy:** at most two rounds with one repair. A second CHANGES escalates to Z0.

## Brief review outcome: ESCALATED to Z0 (bounded policy exhausted)

- **Round 1** (`88ce0a0`): CHANGES on all three dimensions, recorded verbatim (`009e-brief-round1-codex-*.md`).
- **The single repair:** `bfdf73e`.
- **Round 2:** CHANGES on all three dimensions, recorded verbatim (`009e-brief-round2-codex-*.md`). Under the bounded policy this escalates to Z0. **No further repair has been made. The brief is not accepted.**

Most round-1 findings were RESOLVED in round 2. The blocking findings in round 2 are:

- **Correctness B2 and security N2: the ownership inference.**
  - Reads are not fenced, so a lease that expires before its first read can observe a successor's actively owned assignment, and would classify it as abandoned.
  - The commit fence still rejects that recovery write, so there is no durable harm. The brief's argument, however, overclaims.
  - A fix could check lease validity at the observation, or treat abandonment as conditional on a successful fenced write.
- **Correctness B6, security N3 and craftsmanship S: `start` can strand its lease.** `start` lacks the unconditional `try/finally` release that `run_once` has.
- **Correctness B8, security N4 and craftsmanship S: `timedelta` overflow.** `timedelta(seconds=n)` overflow raises `OverflowError`, which the boundary doesn't map to `ConfigError`.
- **Craftsmanship B and correctness S5: E10's `start` regression case is unreachable.**
- **Security B2: constructor provenance.**
  - An exact `CoordinatorConfig` whose nested `RoutingConfig` was mutated after construction, for example a list roster with the same strings, passes the digest.
  - The claim that constructor-only provenance follows from exact types is false. Security asks for an owned, constructor-validated snapshot, rebuilt at the application boundary.

The SHOULD-FIX findings are:
- Correctness S2: a stale-lease append with a matching anchor needs its own test.
- Security B3: an FP-001 denial matrix is needed for store reads and for the `load_config` mapping.
