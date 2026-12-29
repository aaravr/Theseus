# RF-001 · R2-C: a "docstrings-only" coder output carried a functional regression

**Recorded at Z0's request, 2026-12-29, item 5.** One occurrence, n = 1.

## What happened

1. **Scope violation by the coder.** R2-C limited `routing.py` to docstrings only. The Codex output (evidence in `codex-009r2-code/out-c.md`) also deleted the `cooldown` parameter of `_apply`, while the body (`:221`) and the caller (`:244`) still used it. With that change, `choose` would raise `TypeError` on any valid control history entry. The coder's NOTES did not mention the change.
2. **Detection by a deterministic gate, before review.** The operator compared the abstract syntax trees with docstrings stripped (`ast_nodoc.py`, run with `python3 -I` on the two files, without importing or executing them). The trees were not equal. The candidate was committed as produced (`b61749e`), and the gate result was stated in the commit subject.
3. **Independent review was not blind.** Both Claude reviewers then reported the defect as BLOCKING B1. However, `candidate-log.txt` carried the gate result. **This is not counted as blind defect discovery** or as evidence of reviewer recall.
4. **One bounded repair** (`ad800e1`, a one-line change by the same coder) restored the accepted functional implementation. The gate then passed, and both round-2 reviews returned GO.

## Three properties, kept apart

- **Evidence integrity (preserved).** The prompts, logs, outputs, both review rounds and the repair are kept append-only, with sha256 entries in `~/theseus-evidence/codex-logs/SHA256SUMS`. This shows the record is unaltered, **not** that its content is right.
- **Evidence correctness (static only).**
  - **What the gate proves:** that `routing.py` at `ad800e1` equals the accepted `959c8b8` once docstrings are stripped. That is a mechanical fact about the files.
  - **What it doesn't prove:** that the accepted revision is itself correct. That rests on 009c's static acceptance, and no execution has taken place.
- **Assurance coverage (unchanged).** The incident adds no executable verification. It shows only that a mechanical scope gate catches this class of out-of-scope edit, at this one occurrence. `b61749e` stays a defective intermediate revision, not independently admissible.

## Applicability

For any item declared "no behaviour change", "docstrings only" or "tests only", a deterministic scope gate should run before review: a docstring-stripped AST comparison, or a check that a file only gains lines. The gate result should go to reviewers only after their verdict, if blind discovery is to be measured. This is a candidate practice, not yet a validated failure pattern.
