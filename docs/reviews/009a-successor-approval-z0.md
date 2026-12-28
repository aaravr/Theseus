# 009a-successor · Z0 approval record (2026-12-28)

## Z0's decision, verbatim

> Approved:
>
> Assign Codex as implementation coder and Claude as the independent code reviewer in a fresh read-only session.
>
> Move 009a-successor to todo. This authorises the bounded implementation only, not automatic coordinator dispatch.
>
> Include S1 in the implementation: positive coverage for valid non-ASCII UTF-8 and rejection of the noncanonical escaped JSON representation. Accept N1.
>
> Push be99680 and 3621aa6 to feature/009a-successor-ledger after a clean secret scan. Do not merge.
>
> Authorise a maximum of two implementation review rounds, with one repair between them. Escalate if the second review returns CHANGES.
>
> Keep the implementation strictly within the approved ledger brief. Do not expand into retries, provider routing or orchestration.
>
> No repository-code execution, agent-run tests, provider execution through the prototype, GitHub publishing, PR creation, containment clearance or V-obligation closure is authorised.
>
> Record static review acceptance separately from executable verification. Preserve the disclosed limitations of the brief review.
>
> Do not wait for Gemini. We will investigate Antigravity CLI and subscription-backed Google access separately without blocking this increment.

## What this changes

- **The brief** (`docs/increments/009a-successor-ledger.md`): only the front matter changes, to `status: todo` and `coder: codex`. The rest of the brief is unchanged. This commit is the brief's **approved commit**, the starting point of the candidate diff ("Done when" item 2).
- **Roles:**
  - Codex codes the implementation.
  - Claude reviews the code, in a fresh read-only session, as the independent reviewer.
- **Review limit:** at most two implementation review rounds, with one repair between them. If the second review returns CHANGES, the increment is escalated to Z0.
- **S1** (the brief review's should-fix) is required in the implementation:
  - a positive test for valid non-ASCII UTF-8, for example `"é"` written as raw bytes `\xc3\xa9`;
  - a test that rejects the non-canonical escaped JSON form, for example `"\u00e9"`.
- **N1** is accepted: "Done when" items 4 and 5 are tightened to bundle-only handoff and to "no execution authority".

## Acceptance recorded separately from verification

| Kind | State |
|---|---|
| Brief review | GO, from a static, read-only review by Claude (`009a-successor-brief-round1-claude.md`). That review discloses that Claude wrote the 009a rules it carries forward, so the review is independent only for Codex's restatement and its three corrections. This limitation stands. |
| Code review acceptance | Pending. A static review of the candidate diff. It can establish only that the code and tests match the brief **on reading**. |
| Executable verification | **None.** No agent runs the code or the tests, and none of this is authorised. A GO in code review is not evidence that the tests pass. Executable verification happens only when Z0 runs the tests personally, or when 0A.R permits agent execution under separate authority. |
| Assurance credit | None. The increment is uncredited. |

## What stays unauthorised

- Running any repository code, or any test run by an agent.
- Running any provider through the prototype.
- Automatic dispatch by the coordinator.
- Publishing to GitHub, or opening a PR.
- Containment clearance, or closing a V obligation.
- Expanding into retries, pause handling, provider routing or orchestration.
