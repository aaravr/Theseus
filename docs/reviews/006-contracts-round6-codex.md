# 006 contracts · Round 6 · Codex

At `4d99ff0`, Ruleset B lists an admin bypass despite §2b’s Z4 “no bypass list”. Ruleset A remains binding, but the approval fallback alone cannot satisfy INV-17. Once Z0 approves a green PR, it no longer blocks Publisher from merging.
INV-19 covers subsequent dispatch, but §8 also lets a quarantined agent read Z0-authored tests. INV-16 still treats an exposed suite copy in any agent sandbox as a failure, even for that reviewer.

VERDICT: CHANGES
