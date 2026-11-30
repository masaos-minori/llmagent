# Write the Plan Work Items Created table through one engine

## Priority
Medium

## Summary
Replace the four tools' separate handling of a Plan's `### Work Items Created` table with one fail-closed, in-place, idempotent writer, the way `update_status_table` now serves the Execution Status table.

## Background
Filed from the tool re-investigation requested in `memo-issue-order.md` (2026-11-30). Verified against current master:
- Confirmed (`Explicit in code`): four tools read or write the table, each with its own heading lookup and cell handling: `_edit_work_items` in `tools/amend_plan.py` (replaces the placeholder row or appends a row), `append_plan_work_items.py` (writes one row per generated procedure in place of the placeholder), `update_work_items` in `tools/close_procedures_batch.py` (sets the Status of the rows whose Item ID is an archived procedure's path), and `tools/sync_plan_workitem_status.py` (sets `Completed` or `Superseded` from the archived procedure's own status).
- Confirmed (`Explicit in code`): the handling differs, for example `close_procedures_batch.py` skips a row whose cell count differs from the header, while the Execution Status writer refuses such a row.
- Confirmed (`Explicit in docs`): `skills/plan-to-implementation-procedure/workflow.md` tells the operator to edit the rows directly when `append_plan_work_items.py` refuses.
Related archived work: `issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md` (the Execution Status writer this issue follows) and `issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md`.

## Problem
A change to the table, or a malformed row, is handled differently by each tool, some skip a bad row silently, and an interrupted multi-tool sequence cannot be repeated safely because the writers are not idempotent in the same way.

## Reason for Change
The Execution Status table already moved to one fail-closed writer; this table is the other status-bearing table that several tools write. No defect is observed, so this is a consistency and safety improvement, not time-critical.

## Implementation Intent
Add one writer module for the table with two operations: add the rows of generated procedures (replacing the placeholder row, skipping an Item ID that is already present) and set the Status of named Item IDs. Both rewrite only the affected lines in place, refuse a malformed row or a missing table before writing, accept a repeat without change, and support a dry run. Build it on the shared Markdown parser and move the four tools to it one at a time, keeping their command-line behavior.

## Target Files or Areas
- A new writer module under `tools/` (name: Unknown, see Unresolved Questions) and its tests
- tools/amend_plan.py, tools/append_plan_work_items.py, tools/close_procedures_batch.py, tools/sync_plan_workitem_status.py
- tests/tools/test_amend_plan.py, test_append_plan_work_items.py, test_close_procedures_batch.py, test_sync_plan_workitem_status.py
- tools/TOOL_DESCRIPTIONS.md, tools/check_module_size_tools_baseline.txt
- skills/plan-to-implementation-procedure/workflow.md (the "edit directly" fallback sentence)

## Required Changes
- Add the writer with add-rows and set-status operations, fail-closed and idempotent, and its tests.
- Migrate the four tools; keep each tool's messages and exit codes.
- Record, per tool, the table results over every Plan before and after the migration.
- Update the tool descriptions, and the skill sentence if the fallback is no longer needed.

## Constraints
- Do not change the table's columns or the Item ID convention.
- Mutating tools keep `--dry-run` and atomic writes.
- A baseline-gated module (none of these four is baselined today) must not grow.
- Skill files stay within their size limits.

## Acceptance Criteria
- [x] One module writes the table for all four tools.
- [x] A malformed row or a missing table refuses the write before any change, and a repeated call changes nothing.
- [x] Each tool's existing tests pass; a changed expectation is recorded.
- [x] The before and after table results over every Plan differ only where recorded.
- [x] `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Unit tests for placeholder replacement, appending, skipping a present Item ID, setting a status by Item ID, a malformed row, and a repeat.
- Before and after comparison of the parsed table over `plans/` and `plans/done/`.
- Run each tool's tests, mypy over `tools`, ruff, and the gate runner.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` and one sentence of `skills/plan-to-implementation-procedure/workflow.md`.

## Out of Scope
- The Execution Status table (already on `update_status_table`).
- issues/done/20261130-135031_wfmeta001_shared-workitem-fields.md (metadata fields).
- Changing the Work Items Created status vocabulary.

## Dependencies
- Independent of the other tool issues; `tools/amend_plan.py` is also edited by issues/done/20261130-135031_wfmeta001_shared-workitem-fields.md, and `tools/TOOL_DESCRIPTIONS.md` by every tool issue and by three open Plans (`adrr009`, `adrr011`, `adrr012`), so serialize those edits.
- No open issue or Plan targets these four tools (checked on 2026-11-30).

## Unresolved Questions
- Resolved: a new module, `tools/_workitem_items_table.py` (`_workitem_status_table.py` is for the Execution Status table).
- Resolved: no test or tool depended on the silent skip of a malformed row; `close_procedures_batch.py` now reports it and counts it as failed (exit 1), while a missing table or row stays "not failed".

## Result (2026-11-30)
- `add_rows`, `set_status`, `status_map` serve `amend_plan.py`, `append_plan_work_items.py`, `close_procedures_batch.py`, `sync_plan_workitem_status.py`; only the Status cell of a changed row is rewritten.
- Recorded behavior changes: a repeated `append_plan_work_items.py` pass now writes 0 rows and exits 0 (it stopped with `SystemExit` before); a Plan whose table has rows but no placeholder gets the rows appended (it stopped before); a malformed table row stops `append_plan_work_items.py` and `amend_plan.py` with a message, and `sync_plan_workitem_status.py` exits 2 (it crashed or skipped before); `sync_plan_workitem_status.py` keeps a changed row's other cells as written.
- Table probe over 3210 Plans: 1287 read, 1911 have no table, 12 are malformed, all archived (a 7-cell row or a table without `Item ID`/`Status`); no open Plan is affected.
- The skill sentence "on a refusal or absence, edit directly" stays: coverage findings still refuse the write and need a hand edit.
- `tests/tools` 2855 passed; ruff, mypy, bandit, the size gate, description sync, and the gate runner pass.

## AI Implementation Instruction
Migrate one tool per change and compare the table results before and after. Do not change messages or exit codes without recording it. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-135032
- **Related target files**: `tools/amend_plan.py`, `tools/append_plan_work_items.py`, `tools/close_procedures_batch.py`, `tools/sync_plan_workitem_status.py`, `tools/TOOL_DESCRIPTIONS.md`
