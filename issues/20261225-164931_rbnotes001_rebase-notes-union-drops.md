# fix_rebase_notes_union drops the Step cell of a resolved row

## Priority
Medium

## Summary
`tools/fix_rebase_notes_union.py` writes a resolved Execution Status row without its leading Step cell, so every row it resolves has one column fewer than its table. Fix the writer and pin the corrected row shape.

## Background
The tool resolves rebase conflicts where two sessions recorded the same Execution Status row. It was found while adding its first companion test (`plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`), whose assertion deliberately starts at the description cell so that it does not freeze the defect. No gate, hook, or skill runs the tool; it is invoked by hand during a rebase.

## Problem
- `ROW` (`tools/fix_rebase_notes_union.py:36-38`) matches the Step cell `(?:[1-9]\d*|—)` without a capture group, and the writer builds `| {d} | {s} | {st} | {c} |{n} |` from `desc` onward. A resolved row therefore has five cells where the table has six.
- Measured through `tests/tools/test_fix_rebase_notes_union.py`: an input row `| 1 | step | Completed | 2026-12-24 | 2026-12-25 | note |` resolves to a row that starts `| step | Completed | 2026-12-24 | ...`.
- Whether `uv run python tools/check_workitem_structure.py --file <resolved file>` reports the missing column was not run on tool output (unknown).

A resolved plan or procedure silently loses its Step numbers, so `tools/manage_workitem_stage.py set-step-status` can no longer find a row by Step, and the table needs a manual repair after the very conflict the tool was written to remove.

## Reason for Change
The tool is the documented way to resolve Execution Status conflicts between sessions, which happens routinely; its output must be safe to commit.

## Implementation Intent
Capture the Step cell in `ROW` and write it back unchanged (both sides carry the same Step for a same-row conflict; refuse when they differ, like Status). Then change the companion assertion to include the Step cell.

## Target Files or Areas
- `tools/fix_rebase_notes_union.py` (`ROW`, the row writer)
- `tests/tools/test_fix_rebase_notes_union.py` (the union pin)
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row, only if its description changes)

## Required Changes
- Capture the Step cell and emit it in the resolved row.
- Refuse with a `refused <path>: step differs` line when the two sides name different Steps.
- Update the union pin to assert the full six-cell row.
- Add one pin for the Step-mismatch refusal.

## Constraints
- Keep the existing refusal messages and exit codes (0 resolved, 1 refused, 2 no files).
- Do not change the Started/Completed/Notes merge rules.

## Acceptance Criteria
- A resolved row keeps its Step cell and has the table's column count.
- A Step mismatch is refused with exit 1 and the file is left unchanged.
- `uv run python tools/check_workitem_structure.py --file` reports no finding on a file the tool resolved.

## Testing Expectations
`uv run pytest tests/tools/test_fix_rebase_notes_union.py`; a mutation that drops the Step cell again fails the union pin; `uv run python tools/check_tool_descriptions_sync.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` only if the tool's description changes.

## Out of Scope
- New conflict kinds (multi-line blocks, non-row conflicts).
- Any change to how rebases are run.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Fix the writer and the pins only; do not touch other tools. Run the validation gates before committing.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan; found during `plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-164931
- **Related target files**: `tools/fix_rebase_notes_union.py`, `tests/tools/test_fix_rebase_notes_union.py`, `tools/TOOL_DESCRIPTIONS.md`
