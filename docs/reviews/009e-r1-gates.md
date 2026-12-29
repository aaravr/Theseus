# 009e security remediation R1: operator deterministic gates

**Candidate:**
- R1 tests `84a766d`: the new `test_cycle_hardening.py`;
- R1 production change `f900338`: `cycle.py` only.

Both were written by Codex and committed verbatim. Specification: `009e-remediation-R1-security.md` (`b9c5063`).

**Codex sessions:**
- Both sessions ran read-only, and the audited commands were read-only only: `cat`, `sed`, `grep` and `git show`.
- Tests session: 45,382 tokens. Code session: 55,263 tokens.
- No code or test was executed.

**How the gates ran:**
- Static, AST only, using the same script as round 1: `gate_009e.py`, sha256 `14a38d1d62fba76698f0a8478d325951212b750d982fe12aba76d51d2c4ffbee`, unchanged.
- Interpreter: system Python 3.10 with `-I`, used as a parser only.

**Scope, relative to the first-pass acceptance record `85904b9`:**
- `drafts/` differs in exactly two paths:
  - `M application/cycle.py`: 14 inserted lines, 0 deleted;
  - `A application/tests/test_cycle_hardening.py`.
- These are byte-identical to `b90b049` and `18370d7`:
  - `ports.py`, `config.py` and `adapters/fakes.py`;
  - all four components and `test_coordinator.py`;
  - `test_cycle.py` (E1–E12).
- The code session did not change the R1 tests.
- The component sha256 prefixes match the pins:
  - `2ba80f17` (ledger)
  - `87314d0c` (policy)
  - `a022e413` (routing)
  - `a2734b09` (coordinator)

**Results: 0 findings.**
- E8 import allowlist: clean. No new import.
- Forbidden calls: none.
- A1.5 rules 1–6: clean.
- Baseline §5 maxima: no unit exceeds one.

**At or above target (not findings).** Changes since round 1:
- `_persist` now has cyclomatic complexity 7 (was 3) and 15 logical lines (was 8). Its 5 parameters are unchanged.
- `run_once` now has 26 logical lines (was 25).
- `cycle.py` is now 399 lines (was 385). That is still at or below 400, so no cohesion assessment is triggered, but it is 1 line below the threshold.

```
TARGET application/config.py:41 _numbers lines=9 cyc=5 cog=4 nest=1 params=3
TARGET application/config.py:56 _load_fields lines=12 cyc=6 cog=4 nest=1 params=1
TARGET application/config.py:101 build lines=20 cyc=8 cog=6 nest=1 params=1
TARGET application/cycle.py: module 399 lines (> 300 target, <= 400)
TARGET application/cycle.py:136 _persist lines=15 cyc=7 cog=6 nest=1 params=5
TARGET application/cycle.py:212 _start_empty lines=17 cyc=6 cog=6 nest=2 params=5
TARGET application/cycle.py:238 start lines=9 cyc=2 cog=1 nest=1 params=4
TARGET application/cycle.py:256 _recover lines=9 cyc=3 cog=2 nest=1 params=4
TARGET application/cycle.py:273 _derived lines=6 cyc=4 cog=4 nest=2 params=1
TARGET application/cycle.py:294 _history lines=13 cyc=5 cog=6 nest=2 params=2
TARGET application/cycle.py:335 run_once lines=26 cyc=7 cog=6 nest=2 params=0
TARGET application/cycle.py:364 _dispatch lines=6 cyc=2 cog=1 nest=1 params=4
TARGET application/cycle.py:379 _complete lines=9 cyc=3 cog=2 nest=1 params=5
TARGET adapters/fakes.py:63 _extends lines=3 cyc=5 cog=2 nest=0 params=2
TARGET adapters/fakes.py:74 append lines=9 cyc=5 cog=4 nest=1 params=3
GATE SUMMARY: 0 finding(s)
```

**Limits:**
- These measures are approximations, as in round 1.
- The gate does not establish the R1 classification order, the release behaviour, or A1.3 and A1.5. Independent source review must establish those.
- **Reviewer exposure:** the reviewers receive this report.
