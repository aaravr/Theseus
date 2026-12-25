# Phase 0A.1 validation of PR #2

Reviewed head `7bf710a6548d85c9327aad4b65bb8ce6c9576caf` against the approved draft, with base `e75de8d566000b47413a878f4d9b09a61ca4e2ac`. Fix these rules before implementing brief 004.

1. **INV-20 — Verify provider identity.** Brief 004 lines 11–15 correctly classify runs by launch role, but require trailer presence without checking who actually ran. COMMITS.md lines 15 and 20 mention the ledger yet make publication depend on trailers. Require Z1 to resolve each commit to its launch record and reject missing records and conflicting provider claims, including coder and reviewer claims. Git authors, trailers and a GO file cannot establish identity. Test a false claim, a missing record and a matching control.
2. **INV-03 — Check every candidate author.** COMMITS.md line 22 requires independence, but brief 004 lines 11 and 15 specify a per-bundle range and a special GO check for commits lacking two trailers. Neither guarantees independence across the entire PR. At admission, collect launch-record providers for every commit reachable from head but unreachable from base, including merged side branches and earlier bundles. Reject any unknown author or reviewer who appears in that set, regardless of trailers. Test a two-provider merge where either author is refused and a third provider succeeds.
3. **INV-21 — Restrict publication to Z1.** The new OPERATING.md pointer leaves its Branches and Hard rules directing cron to push develop and promote main. That conflicts with COMMITS.md line 22 and brief 004 item 4. PR-only integration still leaves feature pushes, PR creation and check posting unspecified. Reserve all three to Z1 through its designated Apps. Agents return local bundles only. Keep protected-branch merges with Z0. On the live replica, verify each action fails from an agent sandbox and succeeds through the appropriate Z1 App.

**Historical evidence.** No per-commit launch records were supplied for the reviewed range. Provider identity and review independence are **not provable for history**. The earlier GO does not waive these checks.

**Verification.** Using the shared virtual environment, `make check` passed all 23 tests, Ruff and the secret scan. These checks do not establish the proposed controls.

VERDICT: CHANGES
