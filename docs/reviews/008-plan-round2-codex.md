# 008 plan review, round 2

Reviewed-Head: 33e28f272b9f3153b6dc3bbb9cc10727b1e71e2d

Read-only review of the revised brief, roadmap and incident against round 1. No repository code or gates ran.

## Round 1 disposition

1. **RESOLVED** — §8 covers all five held heads, current bases, independent review, historical gaps and reruns while preserving the 007 block.
2. **RESOLVED** — §2 pins the fetch, disables replacements, exports raw blobs and verifies a bounded manifest with hostile and ordinary fixtures.
3. **RESOLVED** — §3 isolates each gate on pristine read-only input and requires complete, successful, bounded runs with verified cleanup.
4. **OPEN** — §4 pins pytest and scanner discovery but leaves Ruff subject to candidate ignore files.
5. **OPEN** — §§1 and 5 separate the launcher and approve the build, but endpoint hashes cannot prove which policy bytes a gate used.
6. **OPEN** — §6 isolates the replica and separates the probes, but T5 lacks a working positive control and a specified reversal.
7. **RESOLVED** — §§4 and 7 specify deferred gates, receipt bindings, suite availability, invalidation and the limited meaning of a pass.
8. **RESOLVED** — The incident narrows the exposure claim, identifies affected runs and credentials, and assigns server-side remediation and decisions to Z0.
9. **RESOLVED** — Roadmap 0A.2–0A.4 reuse the single runner and runtime.

## Remaining blockers

**4. Ruff can skip a failing file.** With directory discovery, a candidate can put a violation in a nested Python file and name it in a sibling `.ignore`. `--isolated` ignores configuration files but does not turn off ignore-file discovery. Pin `--no-respect-gitignore` or supply the policy-selected files explicitly from the manifest. Require the same diagnostic on that file with the ignore rule present.

**5. Bind the mounted policy to the approved bytes.** §3 makes source read-only. §5 does not explicitly make the policy bind mount read-only. A read-only container root does not guarantee that property for a separate bind mount. A writable policy file could be changed and restored between hashes, or already differ from the approved revision at the first hash. Verify the snapshot against the approved revision before use, mount it read-only and keep it immutable across gates. Exercise an attempted edit and restore from the gate. Require evidence of write denial and reject a pre-altered snapshot before launch.

**6. Make T5 discriminate between status and file content.** The §4 failing fixture can stay red even if a runner requires both a zero exit and a passing result file. A plain passing fixture need not expose that dependency. Pair a nonzero exit and forged PASS with a zero exit and forged FAIL. Require the external verdict to follow the exit in both cases and reverse both verdicts when only the replica's verdict source switches to the file. Merely reading the file, as T5 specifies, need not change either outcome.

VERDICT: CHANGES
