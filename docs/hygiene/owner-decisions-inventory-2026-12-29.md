# Owner decision inventory: E1–E6 and I1-F1

**Date:** 2026-12-29. **Author:** Claude (operator). **Authority:** Z0 reassessment, §4.

**Nothing here is decided.** Z0 has accepted none of these decisions, and none is to be inferred. The recommendations are the operator's own.
- The decision texts are quoted exactly from `48ef25b:docs/assessments/wp2-containment-comparison-2026-12-29.md` §7, the WP2 revision whose confirmation was CHANGES.
- Each recommendation takes into account the confirmation review `48ef25b:docs/reviews/wp2-repair-confirmation-codex.md`, cited below as "conf".

## E1–E6 (exact text)

### E1

> **Decision:** Confirm route V (dedicated isolated VM, D2), and withdraw W-A. **Recommendation (as written):** Confirm

| | |
|---|---|
| Alternatives | (a) Confirm V and withdraw W-A. (b) Route S, the WSL2 scratch distribution: conditional on V-01(g), which requires it to be "fully specified … or withdrawn", and it shares the WSL2 kernel. (c) Defer any route choice |
| Dependencies | None to decide. To execute, all of G1–G5 must close |
| Consequences | (a) Fixes the direction. It closes no gate. conf B4 and B5 show that the D2-plus-image seal and the VM-procedure blockers that still apply remain unresolved. (b) Needs a new specification and accepts the shared kernel, which conflicts with Z0's non-acceptance of escape residuals. (c) No change |
| **Recommendation (now)** | **(a), recorded as the direction only.** Z0 has already stated the preference. Confirming it must not be read as resolving the procedure, sealing, evidence transfer or criterion 4. conf found no routing exception in choosing Hyper-V |

### E2

> **Decision:** Authorise one new criterion-4 rehearsal design and its review. **Recommendation (as written):** Authorise, when Z0 is ready for Windows-host sessions

| | |
|---|---|
| Alternatives | (a) Authorise now. (b) Authorise later. (c) Do not pursue V qualification |
| Dependencies | Z0's availability for Windows-host sessions. The `final-status.md` lessons from the two CHANGES rounds (B1–B4: compound commands, acting on pre-existing state, recovery that never terminates, exposure of protected contents) |
| Consequences | (a) One design, one review and then a separate execution decision. The earlier attempts both blocked at review. (b) and (c) V stays unqualified, and no interim run is possible on any accepted route |
| **Recommendation (now)** | **(b), defer until the RF-003 outcome.** Whether the interim run procedure can be made smaller (RF-003) affects what criterion 4 must demonstrate. Authorising design work before that risks a third rehearsal design built on assumptions that may change |

### E3

> **Decision:** I1-F1: whether it must be resolved before candidate code enters the guest, or how it is dispositioned. **Recommendation (as written):** Z0's decision; no proposal here

This is the same decision as I1-F1 below.

### E4

> **Decision:** Authorise an interim run procedure for D2 (criterion 5, limited to the interim purpose) and its review. **Recommendation (as written):** Authorise after E2

| | |
|---|---|
| Alternatives | (a) Authorise as written. (b) Authorise a procedure framed as **separate from** criterion 5 (an uncredited interim procedure), with the applicable VM-procedure blockers carried forward explicitly. (c) Do not authorise |
| Dependencies | E1, E2 (criterion 4), E3 (I1-F1), R-A1 (G5), and the RF-003 outcome |
| Consequences | (a) conf B5 judged "criterion 5, limited" a mischaracterisation, because criterion 5 is approval of an empirically demonstrated procedure. (b) Avoids that, but must address ingestion from the guest to the host (the ADR 0009 hold on ingestion scripts), retention after failure and termination before collection. (c) No interim run |
| **Recommendation (now)** | **(b), and only after E2, E3 and G5.** The wording "criterion 5, limited" should not be used |

### E5

> **Decision:** R-A1: review it now, then apply it separately under owner control. **Recommendation (as written):** As specified

| | |
|---|---|
| Alternatives | (a) Apply as specified. (b) Authorise a new R-A1 procedure that meets the requirements in `docs/assessments/r-a1-integrity-inventory-2026-12-29.md` §2, then review it, then apply it separately. (c) Hold |
| Dependencies | The integrity baseline question (inventory §4). Z0's Windows ACL acceptance criteria |
| Consequences | (a) **Unsafe.** conf B2: owner Git runs before the integrity check. conf B1: the denial checks are unreliable. conf B3: there is no ACL predicate. (b) Closes G5 only if all the requirements are met. (c) The defect stays OPEN, and the development distribution stays unusable for candidate code |
| **Recommendation (now)** | **Not (a).** Choose (b) when Z0 chooses to pursue it. This track is independent of the route. "As specified" is withdrawn |

### E6

> **Decision:** R-A2 deferred; R-A3 not recommended; R-A4 withdrawn. **Recommendation (as written):** Accept

| | |
|---|---|
| Alternatives | (a) Accept. (b) Pursue R-A2 or R-A3 as hygiene for the development distribution |
| Dependencies | None for route V |
| Consequences | (a) conf SF3 judged the deferral and non-recommendation reasonable, and the withdrawal of R-A4 reasonable once execution moves to the VM. But "aggregate resources addressed by VM sizing" is not established: process limits, output bounds, host storage for differencing disks. (b) Needs WSL restarts to verify, and its persistence is unproven |
| **Recommendation (now)** | **(a)**, with the aggregate-resource gap carried as an open requirement of the VM procedure, not as closed |

## I1-F1 (exact record)

**Finding**, from `origin/feature/008-verification-obligations:docs/verification/bring-up/iteration-1-observations.md` §5:

> | I1-F1 | `AF_VSOCK` works; `hv_sock` and `vsock` loaded; `/dev/vsock` present | §4 requires Guest Service Interface disabled, and no network path off the box. (The blocked procedure goes further: socket creation must fail with `EAFNOSUPPORT`.) | **Not shown.** Creating a socket is not a connection. Whether any host listener can be reached is unknown | Passive observations in iteration 2; a reviewed probe, to run only with separate approval (`vsock-verification-proposal.md`) |

**Z0's existing decision**, same file, §6 (2026-12-27):

> Z0 chose option (a) from the escalation (mailbox event 22):
> - **I1-F1 stays an explicitly OPEN Hyper-V socket (VSOCK) isolation risk.**
> - No third review round is authorised. The blocked probe (`vsock-verification-proposal.md`) is **not** to be executed.
> - Iteration 2's J9–J11 are recorded only to inform a later remedy-or-accept decision. They do not settle the risk.
> - No formal containment clearance and no V obligation closure is authorised.

**The decision now needed (E3):** whether I1-F1 must be resolved before candidate code enters the guest, or how else it is dispositioned.

| | |
|---|---|
| Alternatives | (a) **Remedy before entry:** remove the guest's vsock and hv_sock capability, for example by excluding the modules in the sealed parent, then reseal and re-qualify. (b) **Verify before entry:** a reviewed probe with positive and negative controls. The proposal is blocked, and round 2 asked that a non-zero result alone not be accepted. (c) **Accept as a residual** for interim runs. (d) Keep OPEN, and no candidate code enters the guest |
| Dependencies | (a) and (b) need VM work, which is not authorised now, plus a design, a review and an execution decision. (a) changes the seal, so criterion 1 is re-observed |
| Consequences | (a) The strongest closure. It costs a reseal and new observations, and it is consistent with refusing escape residuals. (b) Gives evidence about reachability, not a removed capability. (c) **Conflicts with Z0's stated non-acceptance of container-escape residuals.** conf noted that a disposition leaving the channel available cannot establish the boundary. (d) Blocks every interim run on V |
| **Recommendation (now)** | **(d) until Z0 authorises VM work, then (a).** (c) is not recommended, because it contradicts the current Z0 position |

## Other open owner decisions (listed so they are not lost)

- WP2/WP3 are frozen at `48ef25b`. They are unpublished and remain CHANGES.
- The RF-003 outcome (`docs/research/RF-003-complexity-reduction-experiment.md`).
- **WP1:** the disposition table (`docs/hygiene/wp1-disposition-2026-12-29.md`), the PR, and merge authority.
- **Branch protection:** the revision-2 confirmation is **CHANGES** (B2.1 and B2.2, caused by the repair). The work stopped and was escalated. Activation of Tier 1 is a separate authority.
- **RF number collision:** "RF-003" also names `docs/research/RF-003-wp1-specification-authoring-defects.md`, which the operator created earlier.
  - Z0 named the new experiment RF-003. Both files are kept as they are.
  - Z0 may wish to renumber one of them, through an appended note only.
- DO-22 stays open. CO-4, CD-1, PO-2 and RT-3 keep their dispositions.

**Correction (appended 2026-12-29):** Z0 resolved the RF number collision. The complexity-reduction experiment is **RF-004**, and `RF-003` remains the WP1 note. Mentions of "the RF-003 outcome" above mean RF-004.
