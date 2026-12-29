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
