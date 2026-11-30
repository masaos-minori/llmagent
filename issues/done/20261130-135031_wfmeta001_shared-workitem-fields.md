# Share the readers and writers of Plan and procedure metadata fields

## Priority
Medium

## Summary
Move the reading and writing of `Freeze status`, the Traceability `Source issue` and `Source plan` fields, and `Release unit` into one shared module, and replace the independent regular expressions that each work item tool carries for them.

## Background
Filed from the tool re-investigation requested in `memo-issue-order.md` (2026-11-30), after the shared Markdown parser (`issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md`) and the viewer landed. Verified against current master:
- Confirmed (`Explicit in code`): `Freeze status` is matched by four separate patterns: `_FREEZE_RE` in `tools/amend_plan.py` (which also rewrites the line), `_FREEZE_STATUS_PATTERN` in `tools/manage_workitem_stage.py` (the `close-issue` guard), `_FREEZE_RE` in `tools/view_workitem.py`, and `_FREEZE_STATUS_RE` with `extract_freeze_status` in `tools/check_plan_target_overlaps.py`.
- Confirmed (`Explicit in code`): the Traceability `Source issue` and `Source plan` fields are read by `_extract_traceability_field` in `manage_workitem_stage.py`, `_traceability_value` and `_TRACE_LINE` in `close_procedures_batch.py`, `_SOURCE_ISSUE_RE` in `view_workitem.py` and `generate_repeated_procedures.py`, `_SOURCE_PLAN_RE` in `detect_stale_references.py` and `check_evidence_freshness.py`, and `extract_traceability_fields` in `check_workitem_traceability.py`.
- Confirmed (`Explicit in code`): the `Release unit` line is read by `_release_unit_name` in `manage_workitem_stage.py`, `parse_release_units` in `append_plan_work_items.py`, and the `### Release units` validation in `check_workitem_structure.py`.
- Confirmed (`Explicit in code`): the patterns differ. For example `detect_stale_references.py` accepts an indent and an optional bullet before `**Source plan**`, `close_procedures_batch.py` requires a `-` bullet, and `view_workitem.py` requires `- ` followed directly by the label. Whether the differences matter on real files is `Needs confirmation`.
- Confirmed (`Explicit in code`): `manage_workitem_stage.py`, `detect_stale_references.py`, and `check_workitem_traceability.py` are baseline-gated for module size, so a migration must shrink them, not grow them.
Related archived work: `issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md` (the approach, including the before/after probe over the archived corpus).

## Problem
The same field is parsed by several tools with slightly different rules, so a template or format change must be applied to each copy, and two tools can read the same file differently.

## Reason for Change
The shared Markdown parser removed the table and section duplicates, and these field readers are the remaining large group. No defect is observed, so this is a maintainability improvement; it is not time-critical.

## Implementation Intent
Add one leaf module for these fields: readers for the freeze status, a Traceability field (raw value, and a value that is `None` for `N/A` or absent), and the release unit, and a writer for the freeze status line that `amend_plan.py` needs. Define one accepted form of a field line (optional indent, optional bullet, a bold label, a colon, a trimmed value) and migrate the tools one at a time, comparing each tool's results over every Plan and procedure before and after the change. Keep each tool's observable behavior except where a recorded difference is approved. Do not change any template.

## Target Files or Areas
- tools/_workitem_fields.py (new) and tests/tools/test_workitem_fields.py (new)
- tools/amend_plan.py, tools/manage_workitem_stage.py, tools/view_workitem.py, tools/check_plan_target_overlaps.py
- tools/close_procedures_batch.py, tools/generate_repeated_procedures.py, tools/detect_stale_references.py, tools/check_evidence_freshness.py, tools/check_workitem_traceability.py
- tools/append_plan_work_items.py, tools/check_workitem_structure.py (release unit)
- tools/check_module_size_tools_baseline.txt, tools/TOOL_DESCRIPTIONS.md

## Required Changes
- Add the shared module and tests, with one documented accepted form per field.
- Record, before each migration, the result of the old reader on every Plan and procedure, and list every difference after it.
- Migrate the tools above one at a time; lower the size baseline of each baseline-gated module that shrinks.
- Update `tools/TOOL_DESCRIPTIONS.md`.

## Constraints
- Do not grow a baseline-gated module; lower the baseline when one shrinks.
- Templates, field names, and file formats do not change.
- Each tool's exit codes and written file content stay the same, except for differences recorded and approved.
- A new module stays under the tools size limit.

## Acceptance Criteria
- [x] One module owns the freeze status, the Traceability `Source issue` and `Source plan`, and the release unit readers, and the freeze status writer.
- [x] No tool keeps its own pattern for those fields.
- [x] The before and after results over every Plan and procedure differ only where a difference is recorded in the change.
- [x] Existing tests pass; an expectation changes only where a recorded difference requires it.
- [x] The size gate, `uv run python tools/check_tool_descriptions_sync.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
- Unit tests for each accepted form (indent, bullet, backticks, `N/A`, a missing field).
- A before and after comparison over `plans/`, `plans/done/`, `implementations/`, and `implementations/done/` per migrated tool.
- Run the tool's own tests, mypy over `tools`, ruff, the module-size gate, and the gate runner.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` must describe the new shared module and the tools that use it. No `docs/` change is expected.

## Out of Scope
- issues/done/20261130-135032_wftable001_work-items-table-engine.md (the Work Items Created table).
- The semantics of `Evidence revision` in `check_evidence_freshness.py` (only its `Source plan` read moves).
- Template or format changes.

## Dependencies
- Independent of the other tool issues filed with it; `tools/amend_plan.py` is also edited by issues/done/20261130-135032_wftable001_work-items-table-engine.md and `tools/TOOL_DESCRIPTIONS.md` by every tool issue, so serialize those edits.
- `tools/TOOL_DESCRIPTIONS.md` is also named by the open Plans `plans/20261128-220018_adrr009_db-separation-mdq.md`, `plans/20261128-230626_adrr011_adr-stable-decision-ids.md`, and `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`; no other open issue or Plan targets these tools (checked on 2026-11-30).

## Unresolved Questions
- Resolved: the tolerant line form (optional indent and bullet) is adopted for path fields; `Freeze status` keeps the exact line-start form so an indented quoted example is not read as the field.
- Resolved: no tool was found to depend on a stricter pattern to reject a malformed line; the strict `### Release units` grammar stays in `check_workitem_structure.py` (a checker), and `release_units` in the shared module is only the reader.

## Result (2026-11-30)
- `tools/_workitem_fields.py` owns the readers (`source_plan`, `source_issue`, `related_target_files`, `release_unit`, `release_units`, `freeze_status`) and the writer `replace_freeze_status`; ten tools were migrated.
- Before/after probe over 14298 Plans and procedures (open and archived): Freeze status identical everywhere; Source plan identical in 14208 files, the rest differ only in archived records; no difference in open Plans or procedures for these ten tools.
- Four more readers of `Source plan` were found while working on `wfinproc001` and migrated too: `finalize_procedures.py`, `append_plan_work_items.py` (`DOC_SOURCE_PLAN_RE`), `compute_plan_dependency_order.py`, `fix_citation_drift.py`. Recorded differences over the 14298 files: for 52 open procedures (every procedure whose `Source plan` is backticked) `finalize_procedures.py` and `append_plan_work_items.py` now match the Plan (the old `\S+` kept the closing backtick, so `finalize_procedures.py` reported "no procedures found" for them: a defect fixed); archived records only for the rest (trailing prose, template placeholders, `N/A`).
- `tests/tools` 2843 passed; ruff, mypy, bandit, the size gate, the description sync, the drift check, and the gate runner pass.

## AI Implementation Instruction
Migrate one tool per change, record the before and after results first, and do not change behavior without recording it. Keep baseline-gated modules from growing. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-135031
- **Related target files**: `tools/amend_plan.py`, `tools/manage_workitem_stage.py`, `tools/view_workitem.py`, `tools/check_plan_target_overlaps.py`, `tools/close_procedures_batch.py`, `tools/generate_repeated_procedures.py`, `tools/detect_stale_references.py`, `tools/check_evidence_freshness.py`, `tools/check_workitem_traceability.py`, `tools/append_plan_work_items.py`, `tools/check_workitem_structure.py`
