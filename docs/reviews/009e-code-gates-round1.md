# 009e implementation: operator deterministic gates, round 1

**Candidate:**
- tests `18370d7`;
- production code `b90b049` (both Codex, verbatim).

**How the gates ran:** static, AST only. The script parses source text with `ast`; it never imports or executes candidate code. Interpreter: system Python 3.10 with `-I`, used as a parser only. Python 3.9 lacks `ast.Match`.

**Gate script:** `gate_009e.py`, sha256 `14a38d1d62fba76698f0a8478d325951212b750d982fe12aba76d51d2c4ffbee`. Evidence is in `~/theseus-evidence/codex-logs/gate-009e-code-r1/`, including a self-test on synthetic violations. In the self-test every rule fired, and the brief's legitimate digest formula was not flagged.

**Scope:**
- `a1c6864..b90b049` adds exactly the five allowlisted files.
- The ledger, policy, routing and coordinator components, and their tests, are unchanged since `df40fd1`.
- The code session left `test_cycle.py` unchanged.

**Results: 0 findings.**
- **E8 import allowlist:** clean.
- **Forbidden calls:** none of `open`, `getattr`, `setattr`, `vars`, `eval`, `exec`, `compile`, `__import__`, or `__dict__` access.
- **`json`:** `dumps` only.
- **A1.5 rules 1–6:** clean. `SteppingClock` does no arithmetic.
- **Baseline §5 maxima:** no unit exceeds one.

**At or above target (not findings):**

```
TARGET application/config.py:41 _numbers lines=9 cyc=5 cog=4 nest=1 params=3
TARGET application/config.py:56 _load_fields lines=12 cyc=6 cog=4 nest=1 params=1
TARGET application/config.py:101 build lines=20 cyc=8 cog=6 nest=1 params=1
TARGET application/cycle.py: module 385 lines (> 300 target, <= 400)
TARGET application/cycle.py:131 _persist lines=8 cyc=3 cog=2 nest=1 params=5
TARGET application/cycle.py:200 _start_empty lines=17 cyc=6 cog=6 nest=2 params=5
TARGET application/cycle.py:226 start lines=8 cyc=2 cog=1 nest=1 params=4
TARGET application/cycle.py:243 _recover lines=9 cyc=3 cog=2 nest=1 params=4
TARGET application/cycle.py:260 _derived lines=6 cyc=4 cog=4 nest=2 params=1
TARGET application/cycle.py:281 _history lines=13 cyc=5 cog=6 nest=2 params=2
TARGET application/cycle.py:322 run_once lines=25 cyc=7 cog=6 nest=2 params=0
TARGET application/cycle.py:350 _dispatch lines=6 cyc=2 cog=1 nest=1 params=4
TARGET application/cycle.py:365 _complete lines=9 cyc=3 cog=2 nest=1 params=5
TARGET adapters/fakes.py:63 _extends lines=3 cyc=5 cog=2 nest=0 params=2
TARGET adapters/fakes.py:74 append lines=9 cyc=5 cog=4 nest=1 params=3
GATE SUMMARY: 0 finding(s)
```

**Limits:**
- Cognitive complexity and logical lines are the operator's AST approximations of the baseline definitions. The reviewers measure by reading (baseline §5).
- The gate does not establish the A1.3 structural requirement or the absence of prohibited timestamp arithmetic. Both need the independent source review that A1.3 and A1.5 require.
- **Reviewer exposure:** the reviewers receive this report.
