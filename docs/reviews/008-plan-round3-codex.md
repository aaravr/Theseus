# 008 plan review, round 3

Reviewed-Head: a9c92db2d230251df26c0882c16095ab20a9d24b

4. §4 gives Ruff explicit manifest paths, disables ignore rules and requires the same nested-file diagnostic.
5. §5 verifies the approved snapshot before launch, mounts it read-only across gates and tests both tampering cases.
6. §6 pairs opposite exits and forged files. Only the replica switches to file verdicts, reversing both outcomes.

Static review found no new contradiction. No repository code ran.

VERDICT: GO
