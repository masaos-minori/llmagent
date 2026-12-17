# Reduce the default output size of the validation gate runner and the plan-rows tool

## Priority
Low

## Summary
Two tools print more than a reader needs by default, and one prints a broken cell. Shorten the default output and investigate the broken cell.

## Background
Observed while generating 102 implementation procedure documents for 20 plans (the flowrev batch, 2026-12-17) with the plan-to-implementation-procedure workflow and its tools. `tools/run_validation_gates.py` prints every changed file on one line; for a 122-path commit that single line was about 13 KB and was repeated for each run. `tools/check_plan_target_rows.py` prints each row's full Related Tests cell; for one row of the flowrev018 plan it printed a fragment of prose (a quoted search expression and the words following it) as if it were a test list, which suggests a cell parsing quirk with backticks.

## Problem
Output that the reader skips still costs tokens, and a wrong cell can mislead.

## Reason for Change
Both tools run at every cycle.

## Implementation Intent
Print the count and the first few paths by default with an option for the full list, and truncate long cells in the rows tool; find the cause of the fragment and fix the parse or report it.

## Target Files or Areas
- `tools/run_validation_gates.py`
- `tools/check_plan_target_rows.py`
- `tests/tools/test_run_validation_gates.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Add a compact default and a verbose option for the file list.
- Truncate cells in the rows tool and keep the full text on request.
- Reproduce and explain the fragment on the flowrev018 plan (archived under `plans/done/`).

## Constraints
Exit codes and what is checked must not change.

## Acceptance Criteria
- Default output is at most a few lines for the file list.
- The verbose option prints the previous output.
- The fragment case is either fixed or explained.

## Testing Expectations
Unit tests for the compact and verbose outputs.

## Documentation Impact
The tool rows.

## Out of Scope
Changing which gates run.

## Dependencies
- None.

## Unresolved Questions
- Whether other tools print long file lists: unknown.

## AI Implementation Instruction
Keep the change minimal and limited to the listed targets. Do not change what any checker detects unless a Required Change says so. Do not implement out-of-scope items. Stop and report if a question under Unresolved Questions blocks the work.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261217-195123
- **Related target files**: `tools/run_validation_gates.py`, `tools/check_plan_target_rows.py`, `tests/tools/test_run_validation_gates.py`, `tools/TOOL_DESCRIPTIONS.md`
