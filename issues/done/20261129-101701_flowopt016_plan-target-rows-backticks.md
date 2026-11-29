# Strip backticks from the File Path cell in check_plan_target_rows.py

## Priority
Low

## Summary
`tools/check_plan_target_rows.py` reports 0 companion test rows for a Plan whose `File Path` cells are backticked (the form `templates/plan.md` requires), so it undercounts the documents to generate.

## Background
Evidence (`Explicit in code`, checked 2026-11-29 on `plans/20261129-092431_flowopt014_append-work-items-current-formats.md`): the tool printed `companion test rows: 0` and `documents to generate: 4` for a Plan with a `tests/` row named by exactly one other row. `parse_rows` keeps the backticks of `cells[0]`, so `row["path"].startswith("tests/")` is false (`tools/check_plan_target_rows.py`, `main`); the `Related Tests` cells are stripped of backticks, which is why only the path side fails.

## Problem
The helper that `plan-to-implementation-procedure` Step 3 uses to count companions is wrong on the required Plan format.

## Reason for Change
A wrong document count sends the executor to a manual judgment on every Plan.

## Implementation Intent
Strip backticks from the path cell in `parse_rows`, and test with a backticked and an unbackticked row.

## Target Files or Areas
- `tools/check_plan_target_rows.py`
- `tests/tools/test_check_plan_target_rows.py` (new)
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Strip backticks from `cells[0]`.
- Add a test with a backticked Plan table that has one companion test row.

## Constraints
- Output format and exit code stay.

## Acceptance Criteria
- [ ] The flowopt014 Plan reports 1 companion and 3 documents to generate.

## Testing Expectations
`uv run pytest` for the new test file (create it if absent); ruff, mypy, bandit.

## Documentation Impact
N/A: no document names the defect.

## Out of Scope
- Changing the companion eligibility rules.

## Dependencies
N/A: none

## Unresolved Questions
- Answered 2026-11-29 (issue-to-plan): no test module exists, so the Plan creates it. The verification also found three more defects in the same parsing and output: `seq` is 0-indexed (a procedure's `seq` is 1-indexed), no per-row lines are printed although the docstring and the tool row promise them, and `Related Tests` is split on `,` only (3 of 281 recent cells use `;`). Over 111 archived Plans the reported document count equals the archived procedure count for 56 Plans today and 68 after the backtick fix.

## AI Implementation Instruction
Change parsing only.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: raised while generating the flowopt014 procedures
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261129-101701
- **Related target files**: `tools/check_plan_target_rows.py`
