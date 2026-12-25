# 004 documentation review, round 1

Reviewed origin/develop..f310fd5. The framework identity and benchmark-only bot identity agree across the guide and brief. The tooling changes are still queued.

## Findings

1. Separate coding from approval. The first example in docs/COMMITS.md (lines 23–31) puts Reviewed-By on a feature commit and omits Coded-By. The framework agent row requires Coded-By, and OPERATING.md assigns approval to the independent reviewer on GO. The review row also appears to require Reviewed-By for CHANGES. Show separate coder and GO review commits and explicitly omit approval on CHANGES. Otherwise a script relying on the trailers could count a request for changes as approval.

2. Define which commits the coordinator validates. Brief 004 item 1 switches from “the coder's commits” to rejecting a bundle “whose commits lack them”. OPERATING.md requires a separate coding-status commit, and docs/COMMITS.md gives reviews a different trailer set. A blanket check could reject a valid review or require a reviewer to claim authorship. Specify the commit range and how the coordinator identifies coder commits independently of the trailers being checked. State how agent-authored docs and status commits are treated. Add test cases for a mixed bundle and a coder commit missing Coded-By.

## Verification

I ran make check with the shared checkout's virtual environment. All 23 tests passed, Ruff passed, and the secret scan passed. These results cover the current tree. Brief 004 calls for future refusal tests.

VERDICT: CHANGES
