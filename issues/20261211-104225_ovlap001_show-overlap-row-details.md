# Show the overlapping rows of each Plan in the overlap report

## Priority
Low

## Summary
`check_plan_target_overlaps.py` and `finalize_plan.py --stage post-freeze` list the Plans that target a file but not what each Plan changes in it, so judging compatible, sequencing, or conflicting needed a manual grep of every other Plan. Print each overlapping Plan's row for the shared file.

## Background
- The audout001 post-freeze report named three Plans for `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; the judgment required reading the `Change Responsibility` cell of the gitreview003 and gitreview005 rows with `grep` (Operationally observed).
- The tool's output ends with `verify their designs do not contradict each other before/while implementing` (`tools/check_plan_target_overlaps.py`) and `skills/issue-to-plan/workflow-edge.md` Step 8b requires reading the other Plan's design (Explicit in code and docs).

## Problem
The report gives the candidates but not the evidence, so each judgment repeats the same lookup.

## Reason for Change
It is a small readability change that shortens a step required for every Plan with an overlap.

## Implementation Intent
Add `--show-rows` (default off) that prints, per overlapping file and Plan, the row's `Change Responsibility` and `Reason for Modification` cells.

## Target Files or Areas
- `tools/check_plan_target_overlaps.py`
- `tests/tools/test_check_plan_target_overlaps.py`

## Required Changes
- Add the option and a test with two Plans sharing a file.
- Let `finalize_plan.py --stage post-freeze` pass it through.

## Constraints
- Default output and exit code (report-only, 0) stay unchanged.
- `tools/check_plan_target_overlaps.py` is 7758 bytes.

## Acceptance Criteria
- With `--show-rows` each finding lists the two rows' cells.
- Without it the output is byte-identical to today's.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
N/A: `tools/TOOL_DESCRIPTIONS.md` row only if it names the options.

## Out of Scope
- Judging the overlap automatically.

## Dependencies
- N/A: none.

## Unresolved Questions
- N/A: none.

## AI Implementation Instruction
Keep the default output unchanged. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104225
- **Related target files**: `tools/check_plan_target_overlaps.py`, `tests/tools/test_check_plan_target_overlaps.py`
