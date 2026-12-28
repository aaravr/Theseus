# 009-R2 integration into the 009d integration branch

**Authority:** Z0, item 5, 2026-12-28: "Integrate the remediated revisions into the feature integration branch and identify affected downstream acceptance evidence requiring confirmation."

**Merge:** `b992627`. This is a whole, non-fast-forward merge of `feature/009-r2-remediation` (through `3b27c32`) into `feature/009d-application-coordinator` (from `cb28225`). Nothing goes into `develop` or `main`. The intermediate commit `b61749e` is broken and must never be cherry-picked or bisected onto alone.

## Component revisions at the merge

| Component | Last change | sha256 | Static acceptance |
|---|---|---|---|
| `ledger/ledger.py` | `959c8b8` (R2-B) | `2ba80f17813e69a51ef22786a7ec3cb08b5b89fbd71addb54286d5e7d907497a` | 009a-R plus R2-B (CO-3 closed) |
| `policy/policy.py` | `6f4668e` (R2-A) | `87314d0cfee3d0218e1033d3d799b3ae68b9d408ec125ed49b17d35cce1d0c17` | 009b plus R2-A (PO-1 closed) |
| `routing/routing.py` | `ad800e1` (R2-C) | `a022e413ee29864b7c265e260183b09c26a17387f58dd03b7225d0d71601197c` | 009c plus R2-C (RT-1 and RT-2 closed) |
| `application/coordinator.py` | `0345af3` (009d) | `a2734b099cb0f46293bb3dbf1a22f045ef5fcafc1596ac19d89554362afb6db6` | 009d (unchanged by 009-R2) |

## Downstream acceptance evidence requiring confirmation

| Evidence | Affected by | Status |
|---|---|---|
| 009b P1–P12 and 009a-R X1–X11 | R2-A, R2-B | Covered by each item's own reviews. Contract preservation was shown against the accepted revisions. No further action. |
| 009c R1–R12 | R2-C | Covered by R2-C's reviews. No further action. |
| **009d C1–C8 and the 009d contract** (`f34b64f`) | R2-A, R2-B | **Confirmation required.** 009d composes the changed policy and ledger. Its `controls` guard is now redundant with the policy's own check. One bounded static confirmation is proposed. Removing the guard needs separate approval. **Not authorised yet; decision for Z0.** |
| 009e runtime-cycle brief (`c54e13e`, branched at `cb28225`) | all | The brief predates the merge. Before 009e is coded, its branch must take `b992627`, and its pinned revisions must refer to the table above. This is bookkeeping, not a review. |

## Obligations after integration

- **Closed at the component (static):** PO-1, CO-3, RT-1, RT-2.
- **Open:**
  - RT-3 goes to the 009e configuration boundary.
  - **CO-4** is new, from R2-B craftsmanship S1: construct events by keyword in `_wire_event`.
  - **PO-2** is a candidate from the FP-001 applicability check: the policy reads `Facts` collections repeatedly.
  - CO-4 and PO-2 need Z0's disposition.

Executable verification and admission are pending for every component. All acceptance is static.
