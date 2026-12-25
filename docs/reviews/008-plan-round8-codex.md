Section 9 keeps privileged reversals off the workstation. W2–W4 and the setup rules preserve existing WSL settings, require `visudo -f` and defer lingering to 0B.

- W1: A global sudo timestamp spans terminals for one invoking user. Running sudo as `owner-sim` cannot seed `agent-sim`’s cache. Seed and probe under the same synthetic UID, as on the workstation.
- W5: The replica defines `launcher-sim`, but the success check requires `theseus-launcher` for the launcher route. Assert the environment’s target name and record unsupported tools as unverified reversals, explicitly excepted from the opening requirement.

VERDICT: CHANGES
