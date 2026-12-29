# 009e implementation: assignment record

**Authority:**
- Z0, 2026-12-29: the conditional implementation authority, made effective by the owner acceptance of A1 (`009e-approval-z0.md`, § A1 editorial correction and owner disposition, item 3).
- Codex implements. Claude independently reviews correctness, craftsmanship and security, in fresh Goldfish sessions.

**Exact inputs, confirmed before assignment:**

| Item | Revision |
|---|---|
| Accepted brief | `docs/increments/009e-runtime-cycle.md` at `df40fd1c3823ccaa9149c02f655c77fe4a9dbb5b` (acceptance `7b7d63f`) |
| Accepted addendum | `docs/increments/009e-addendum-A1.md` at `7c55c8a9c0f9c14a29c6bc28019e02ed9437896d` (owner disposition `6dcde58`). It wins where it differs from the brief. |
| `ledger/ledger.py` | `959c8b8`, sha256 `2ba80f17813e69a51ef22786a7ec3cb08b5b89fbd71addb54286d5e7d907497a` |
| `policy/policy.py` | `6f4668e`, sha256 `87314d0cfee3d0218e1033d3d799b3ae68b9d408ec125ed49b17d35cce1d0c17` |
| `routing/routing.py` | `ad800e1`, sha256 `a022e413ee29864b7c265e260183b09c26a17387f58dd03b7225d0d71601197c` |
| `application/coordinator.py` | `0345af3`, sha256 `a2734b099cb0f46293bb3dbf1a22f045ef5fcafc1596ac19d89554362afb6db6` |

`drafts/` is unchanged since `df40fd1`. There are no later accepted prerequisite changes, and PO-2 is not approved.

**Procedure:**
1. **Session 1:** Codex writes the tests only, in `drafts/assurance/application/tests/test_cycle.py` (E1–E12). They are committed verbatim before any production code.
2. **Session 2:** Codex writes production code only: `application/ports.py`, `application/config.py`, `application/cycle.py`, `adapters/fakes.py`.
3. **Operator deterministic gates,** static and AST-only, run before review:
   - scope (the allowlisted paths only, and components unchanged);
   - the E8 import allowlist and forbidden calls;
   - A1.5 gate rules 1–6;
   - the baseline §5 metrics.

   A gate finding is recorded and goes to the reviewers.
4. **Three fresh Claude Goldfish reviews:** correctness, security and craftsmanship.
5. **At most one implementation repair round.** A second CHANGES stops the work.

**Restrictions:**
- No agent executes the candidate or the tests.
- No implementation publication without separate authority.
- No merge.
- CO-4, CD-1, PO-2 and RT-3 are unchanged.
