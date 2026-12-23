# Merge the two work-list line removers

## Priority
Low

## Summary
Give `tools/remove_list_lines.py` the prefix selection and archived-only guard of `tools/remove_memo_lines.py`.

## Background
The overlap group decisions of Plan wfimp013 are recorded in `tools/TOOL_DESCRIPTIONS.md` ("Overlap group decisions").

## Problem
Two tools remove list lines with two parsers.

## Reason for Change
The tool set is large and each extra member raises the cost of a format change.

## Implementation Intent
Apply the recorded decision and keep the inventory in step.

## Target Files or Areas
- `tools/remove_list_lines.py`
- `tools/remove_memo_lines.py`
- `tests/tools/test_remove_memo_lines.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Add the two options to remove_list_lines.py.
- Move the tests and remove remove_memo_lines.py.

## Constraints
- Deleting a tool needs the owner's approval before it is performed.
- Search `plans/done/` and `implementations/done/` for references first.

## Acceptance Criteria
- `uv run python tools/check_tool_descriptions_sync.py` passes.
- `uv run pytest tests/tools -n logical -q` passes.

## Testing Expectations
Run the two commands of the acceptance criteria.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows of the changed tools.

## Out of Scope
Every other tool.

## Dependencies
N/A: none

## Unresolved Questions
- Owner approval of the removal.

## AI Implementation Instruction
Ask the owner before deleting a file.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261223-194711_wfimp013_tool-cluster-consolidation.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-213948
- **Related target files**: `tools/remove_list_lines.py`, `tools/remove_memo_lines.py`, `tests/tools/test_remove_memo_lines.py`, `tools/TOOL_DESCRIPTIONS.md`
