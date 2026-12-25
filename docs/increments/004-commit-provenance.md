---
status: todo
coder:
reviewer:
round: 1
---
# 004 · Provenance trailers and the Theseus Bot identity

**Re-scoped after validation 0A.1** (`docs/reviews/0A1-validate-pr2-codex.md`). Enforcing provenance needs launch records, which the trusted runner provides in roadmap step 0A.4. This increment is therefore implemented inside 0A.4, not as a separate change to the bootstrap scripts.

What 0A.4 must do, for this brief:
1. **INV-20.** Resolve every commit to its launch record. Refuse a missing record, and refuse a trailer that disagrees with its record. Tests cover a false claim, a missing record and a matching control.
2. **INV-03.** Collect the launch-record providers for every commit reachable from the head and not from the base, merged side branches and earlier bundles included. Refuse a reviewer who appears in that set, and refuse an unknown author. Tests cover a merge of two providers' work, where a review by either author is refused and a review by a third provider succeeds.
3. **INV-21.** Only Z1, through its Apps, pushes feature branches, opens pull requests and posts checks. Agents return bundles only. Only Z0 merges.
4. **In benchmark workspaces,** Z1 sets the author to `Theseus Bot <theseus-bot@noreply.theseus.invalid>` and writes the Agent, Provider, Harness, Model, Run-ID, Increment and Coded-By trailers from the launch record.
5. **Refuse any commit with `Co-Authored-By`.**
