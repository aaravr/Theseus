---
status: todo
coder:
reviewer:
round: 1
---
# 004 · Provenance trailers and the Theseus Bot identity

Implement docs/COMMITS.md in the tooling.

**Which commits are checked.** The coordinator classifies commits by the run it launched, never by the trailers being checked. Every commit in a bundle from a coder run (the range from the branch's previous tip to the bundle tip) is a coder commit, including claim and status commits. Every commit from a review run is a review commit.

1. **Coder commits.** In this framework repository the coordinator keeps the repository's identity (Raghu Ethirajan) and requires `AI-Assisted-By` and `Coded-By` on every coder commit, and no `Reviewed-By`. In benchmark-project workspaces (the project adapter) it sets the author to `Theseus Bot <theseus-bot@noreply.theseus.invalid>` and requires Agent, Provider, Harness, Model, Run-ID, Increment and Coded-By. A bundle with any coder commit missing them is refused whole.
2. **Review commits** may touch only `docs/reviews/**` and the brief's front matter, carry no `Coded-By`, and carry `Reviewed-By` only when the review file ends `VERDICT: GO`. Otherwise the bundle is refused.
3. **Publish and merge** keep their checks on `Coded-By` and `Reviewed-By`, and refuse a merge where any branch commit has `Co-Authored-By`, or where a commit with neither `Coded-By` nor `AI-Assisted-By` lacks a GO review from a provider that did not write it.
4. **No direct pushes.** `publish.sh` stops pushing `develop` directly: `develop` and `main` change only by merging pull requests, so GitHub branch protection can then be switched on.
5. **Tests**, using temporary repositories, for each refusal, including a mixed bundle (one coder commit missing `Coded-By`), a review bundle that touches code, a CHANGES review carrying `Reviewed-By`, and a `Co-Authored-By` commit.
