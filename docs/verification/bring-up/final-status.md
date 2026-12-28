# Bring-up: final status (2026-12-28)

Authority: ADR 0009, and Z0's decision of 2026-12-28 (verbatim below). This is the closing record of the bounded, uncredited bring-up. **It earns no 0A.R acceptance credit, no formal clearance and no V closure.**

## Z0's decision (verbatim)

```text
Choose option (b). Criterion 4 remains unresolved; do not authorise a repair round and do not execute the minimal rehearsal. Record Codex’s CHANGES findings as the final bring-up status. Push bc556e7 and ba335e1 to the existing feature branch, without merging. Preserve criteria 1–3 as met, keep I1-F1/VSOCK open, and do not claim formal clearance or V-closure.
```

## Exit criteria (`iteration-1.md`)

| Criterion | Final state | Record |
|---|---|---|
| 1. An isolated minimal VM whose sealed parent hash is unchanged across restores | **Met** for D2 (`4414748EFA49E0B2464FBCB8848B1AB1E9A4FEC7E09B00F4B24D26A058E05E63`). D1 (`7C1B17D891AA02804FBE396AF854DC27FD3E8E8D02AF855F058365D970B39083`) is also unchanged | `iteration-3-observations.md` §6–§9 |
| 2. Two fresh restores giving the same observations | **Met**, for the reduced check set | §7, §8 |
| 3. Every unexpected value resolved or accepted by Z0 | **Met.** I3-F1, I3-F2 and I3-F3 are accepted as disclosed limitations. I1-F1 is explicitly open | §12 |
| 4. A bounded rehearsal with a reviewed probe | **UNRESOLVED. Not executed.** | below |
| 5. Independent approval before any credited run | Not reached | — |

## Criterion 4: final status

Both attempts are kept unchanged as the record. Neither was executed.

| Attempt | Reviews | Outcome |
|---|---|---|
| `criterion-4-brief.md` (typed Python probe) | `docs/reviews/criterion-4-brief-round1-codex.md` and `-round2-codex.md`, both CHANGES | Blocked at the review limit. There was no round 3 |
| `rehearsal-min-proposal.md` (one command at a time, no deletion) | `docs/reviews/rehearsal-min-round1-codex.md`, CHANGES; the single review, with no repair round | Closed unexecuted (Z0, option b) |

**The final findings** are Codex's, from `rehearsal-min-round1-codex.md`, and they stand **as the final bring-up status**:
- **MET:** S-d (the parents are never written) and A-b (the root runs are a valid negative control).
- **NOT MET:** S-a, S-b, S-c, S-e, S-f, A-a and A-c.
- **BLOCKING:**
  - B1: compound host commands, and no read-only check after H11 and H12;
  - B2: FC could change a VM or an attachment that existed before the rehearsal;
  - B3: FC is not a terminating, no-retry procedure;
  - B4: unexpected guest success would expose protected contents.
- **SHOULD-FIX:** S1–S5. **NIT:** N1.

**Lesson across both attempts** (Claude's inference): the guest-side checks were judged sound in both reviews, the probe's counts and the negative control included. Every blocking finding was about operating the Windows host by hand: execution boundaries, ownership, termination and safe stopping. A future rehearsal design should start from that.

## Open and unchanged

- **I1-F1 (VSOCK): OPEN.** No VSOCK probe has run.
- No formal clearance and no V closure. Every V-01..V-07 obligation stays open.
- 008a–c stay blocked. PRs #8, #9 and #10 stay unmerged drafts.
- `evidence.py` and `make_input.py` are still not executed.
- Bring-up budget: 3 of 5 iterations used. The bring-up is closed by this decision, not by its bound.
- Evidence store: 38 files, all hashes OK (`~/theseus-evidence/codex-logs/SHA256SUMS`).
