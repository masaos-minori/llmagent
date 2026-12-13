# Make the target-row checker follow the companion rule: a row is not its own companion

## Priority
Medium

## Summary
`tools/check_plan_target_rows.py` counts a test row whose `Related Tests` cell names its own path as a companion of itself, so it reports `documents to generate: 0` for a Plan whose target rows are all test files, which contradicts the rule it implements. The convention that avoids this (`itself`) exists only in the tool's code. Make the tool apply the rule as written, and either document the convention or warn at plan-finalization time.

## Background
- Evidence (confirmed, repository): the companion rule requires that exactly one other row names the test file in its `Related Tests` cell (`skills/plan-to-implementation-procedure/SKILL.md:53`). The tool collects every named test, skipping only the literal `itself` (`tools/check_plan_target_rows.py:44-47`), and counts a test-file row as a companion when exactly one row names its path (`tools/check_plan_target_rows.py:56-63`), without excluding the row's own reference.
- Evidence (confirmed, session record of the `shellci001` Plan, 2026-12-13): a Plan with three target rows, each a test file whose `Related Tests` cell named the row's own path, printed `companion: seq 1 ... <- row 1` for every row and `documents to generate: 0`. The expected result was three documents. It was found at the plan-to-implementation-procedure step and fixed by editing the three cells to `itself`, which changed the result to three documents.
- Evidence (confirmed, repository): the `itself` convention appears only in the tool's code (`tools/check_plan_target_rows.py:46`); `templates/plan.md` and the skills do not mention it.

## Problem
The tool's count disagrees with the skill rule for the most natural way to fill the cell (a test file row naming itself), and the way around it is undocumented. A wrong `documents to generate: 0` can lead an author to skip procedures, and the cause is found one pipeline step late.

## Reason for Change
A test-file target row that names its own file is common (a Plan that changes only tests), so the defect recurs for the same kind of Plan. The cost of fixing it now is one condition and one sentence.

## Implementation Intent
Apply the rule as the skill states it: a test row is a companion only when exactly one other row names it. A row that names its own path is treated as naming itself (the same as the literal `itself`). Decide the documentation question the least invasive way: state the `itself` convention in the `Related Tests` rule of `templates/plan.md`, or make plan finalization warn when a row names its own path; do not do both unless the owner asks.

## Target Files or Areas
- `tools/check_plan_target_rows.py`
- `tests/tools/test_check_plan_target_rows.py`
- `templates/plan.md` (the `Related Tests` rule), or `tools/finalize_plan.py` (a warning), as decided under Unresolved Questions

## Required Changes
- Exclude a row's own path from the references that make it a companion.
- Add tests for a Plan whose target rows are all test files naming themselves (expect one document per row), for a real companion (a test row named by exactly one other row, expect no document of its own), and for the literal `itself`.
- Record the `itself` convention in one place, or add the warning, as decided.

## Constraints
- The result for a Plan that already uses `itself` or a real companion relation stays the same.
- `plan-to-implementation-procedure`'s rule is unchanged; the tool is made to follow it.
- The size baseline of any changed tool file is respected.

## Acceptance Criteria
- For a Plan whose target rows are all test files naming their own path, the tool reports one document per row and no companion.
- A test row named by exactly one other row is still reported as a companion.
- The literal `itself` behaves as before.
- The `itself` convention is stated in the chosen place.

## Testing Expectations
- Unit tests in `tests/tools/test_check_plan_target_rows.py` for the three cases above.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed tool file, `uv run python tools/check_workitem_structure.py --file` if a template or Plan sample changes, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Documentation update is expected in one place: the `Related Tests` rule of `templates/plan.md`, or the description of `tools/finalize_plan.py` if the warning is chosen. State that a test file that is its own target is written as `itself` and is never its own companion.

## Out of Scope
- Changing the companion rule itself, regenerating existing procedures, and the other tools of this batch.
- Rewriting the `Related Tests` cells of archived Plans.

## Dependencies
N/A: none. The sibling check found no open issue or in-flight plan that names `tools/check_plan_target_rows.py`. The issue `reqtrace001` of this batch touches the generator that reads the same `itself` cell.

## Unresolved Questions
- 不明: whether to document the convention in `templates/plan.md` or to warn in `tools/finalize_plan.py`; the owner decides, and the Plan for this issue states the choice.
- 不明: whether any archived or in-flight Plan relies on the current counting (a test row named only by itself treated as a companion); a search of `plans/` should confirm none does before the change.

## AI Implementation Instruction
- Change the counting to follow the skill rule; do not change the rule.
- Search the open Plans for a reliance on the current counting before changing it, and report any.
- Keep the change to the tool, its tests, and one documentation place.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-170618
- **Related target files**: `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`, `templates/plan.md`, `tools/finalize_plan.py`
