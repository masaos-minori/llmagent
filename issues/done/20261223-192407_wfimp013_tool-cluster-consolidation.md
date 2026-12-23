# Decide the consolidation of overlapping tools and add missing tests

## Priority
Low

## Summary
Several groups of `tools/` scripts have close or overlapping roles, and about 20 scripts have no test file under `tests/tools/`. Decide per group whether to merge, keep or delete, and add tests where a tool stays.

## Background
Found while reviewing the issue -> plan -> implementation workflow for efficiency (review of 2026-12-23). Groups by docstring: Execution Status row updates (`fix_execution_status_rows`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `set_cycle_rows`, `set_step_status_batch`, `replace_procedure_batch_notes`, `apply_procedure_corrections`, `fix_procedure_decision_notes`); procedure closing (`finalize_procedures`, `finish_plan_procedures`, `close_procedures_batch`, `build_batch_close_records`, `complete_doc_procedure`, `sync_plan_workitem_status`, `append_plan_work_items`); import and consumer scans (`scan_change_consumers`, `scan_reexport_usage`, `scan_blast_radius`, `scan_import_graph`, `check_import_cycles`, `check_dependency_graph_cycles`); list trimmers (`remove_list_lines` 73 lines and `remove_memo_lines` 76 lines) (`Operationally observed`: `wc -l` and the first docstring lines, 2026-12-23). A name search over `skills`, `rules`, `prompts`, `templates`, `AGENTS.md` and `routing.md` finds 0 references for `fix_execution_status_rows`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `set_cycle_rows`, `replace_procedure_batch_notes`, `remove_list_lines`, `remove_memo_lines`, `scan_blast_radius`, `scan_reexport_usage`, `scan_import_graph`, `check_import_cycles` and `check_dependency_graph_cycles` (`Operationally observed`; `rg -lw <name> skills rules prompts templates AGENTS.md routing.md`). A filename match under `tests/tools` finds no test for about 20 scripts, among them `set_cycle_rows`, `fix_execution_status_rows`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `replace_procedure_batch_notes`, `apply_procedure_corrections`, `summarize_pytest_failures` and `sweep_history_comments` (`Operationally observed`; a differently named test file may exist, `Needs confirmation`). `issues/20261223-174407_wfeff008_unused-tool-audit.md` covers scripts with no references at all.

## Problem
Overlapping tools make `find_tool.py` results noisy and raise the cost of every change to the shared document format (several tools parse the same Execution Status table). Untested tools are changed without a safety net.

## Reason for Change
The tool set is large (169 scripts) and still growing. A consolidation decision made now is cheaper than carrying every format change through each member of a group.

## Implementation Intent
For each group, read the members, compare their behavior and callers, and record keep, merge or delete with the reason, as an addendum to the `wfeff008` audit. Merge only where one parser can serve the group. For tools that stay and lack a test, add a test or record why not.

## Target Files or Areas
- the tools named in Background
- `tests/tools/`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Produce the per-group decision table with evidence.
- File one follow-up issue per accepted merge or deletion; do not merge in this issue.
- Add tests for tools that stay, or record the exception.

## Constraints
- A tool used by archived plans or procedures is not deleted without checking `plans/done/` and `implementations/done/` references.
- No behavior change in this issue.

## Acceptance Criteria
- Every group has a recorded decision with evidence.
- Every kept script without a test has a test or a recorded reason.

## Testing Expectations
- New tests run with `uv run pytest tests/tools -n logical -q`.
- `uv run python tools/check_tool_descriptions_sync.py` after any description change.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows change only with a later merge or deletion.

## Out of Scope
- Performing the merges or deletions.
- The scripts of `wfeff008` that are plainly unreferenced and unrelated to these groups.

## Dependencies
- `issues/20261223-174407_wfeff008_unused-tool-audit.md`: do it first or together; this issue adds the overlap view to it.
- `issues/20261223-174404_wfeff005_procedure-bookkeeping-auto.md` changes the procedure tools.

## Unresolved Questions
- Whether differently named tests cover the scripts listed as untested: `Needs confirmation`.

## AI Implementation Instruction
Decide per group, with evidence. Do not delete or merge a tool in this issue.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Counts corrected: 163 scripts in `tools/`, not 169; `sweep_history_comments.py` was retired on 2026-12-23. `set_step_status_batch.py` is referenced by skills.
- Much of the triage already exists: plans toolinv001, toolretire001, wfopt007, procaid001 and wfeff008 recorded keep decisions, and `tools/TOOL_DESCRIPTIONS.md` holds the inventory record. A decision here has to start from those and may not silently reverse a recorded keep.
- No test names these group members: `fix_execution_status_rows`, `fix_procedure_status_cells`, `normalize_execution_status_sections`, `set_cycle_rows`, `replace_procedure_batch_notes`, `apply_procedure_corrections`, `fix_procedure_decision_notes`, `scan_import_graph`, `check_import_cycles`, `summarize_pytest_failures`. The other members named as untested are named by a test.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-192407
- **Related target files**: `tools/set_step_status_batch.py`, `tools/close_procedures_batch.py`, `tools/scan_change_consumers.py`, `tools/remove_list_lines.py`, `tools/remove_memo_lines.py`
