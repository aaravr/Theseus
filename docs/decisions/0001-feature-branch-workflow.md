# ADR 0001: increment work on feature branches, merged by PR

Date: 2026-12-26. Decided by Z0. Status: in force.

**Context.** `tools/publish.sh` pushes `develop` and can run `make check` on it. Candidate execution outside the 0A.R boundary is suspended (incident 2026-12-25).

**Decision.** Implementation commits live on a dedicated feature branch, such as `feature/008-boundary-runner`, never on `develop`. Nothing is pushed, opened as a PR or merged until Z0 authorises it. PRs #1 to #4 and 007 stay unmerged pending revalidation.

**Consequence.** The `OPERATING.md` "all work on develop" rule is narrowed for 0A.R work. Until then, publication is a Z0 action.
