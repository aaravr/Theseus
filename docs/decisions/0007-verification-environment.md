# ADR 0007: where and how reviewed tests are executed for 008a–c

Date: 2026-12-26. Decided by Z0. Status: in force. Supplements ADR 0006.

1. **Repair budget.** Each component gets two CHANGES rounds. Red/green mini-cycles get no extra budget. 008 stays blocked with its budget exhausted.
2. **Environments.**
   - **Security-sensitive verification and control-removal experiments** run in a separate disposable Linux VM: Hyper-V, or an equivalent isolated hypervisor, if the workstation supports it.
   - **Ordinary reviewed unit tests** may run in a fresh WSL2 distribution. Its residual risk is recorded: every WSL2 distribution shares one utility VM and kernel.
   - **WSL production denial checks** run on the actual workstation.
   - **Deliberately weakened controls** run only in disposable replicas.
3. **Sealed golden environment.** Each environment is built once, recorded in a baseline manifest, and sealed. Every run starts from a clean restore of that seal: a Hyper-V checkpoint, or a sealed `wsl --export` tarball. There is no per-run rebuild. Dependencies, fixtures and versions are reproducible. During execution there are no production credentials, no host mounts and no external network.
4. **Red and green.**
   - A red test must fail for its intended property, never from a setup or collection error.
   - Green uses the same test definitions and the same baseline. Only the reviewed implementation correction changes.
5. **One combined acceptance gate for 0A.R.** Completing a component never establishes the boundary.
6. **Records are kept for research and experience memory:** every finding, review record, review prompt and execution outcome. None is deleted or rewritten. Corrections are made by appending.
