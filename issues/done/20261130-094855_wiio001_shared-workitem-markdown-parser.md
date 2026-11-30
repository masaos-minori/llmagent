# Add a shared Markdown section and table parser for work item tools

## Priority
Medium

## Summary
Introduce one shared module that finds a section, parses a table into header-keyed rows, extracts a Plan's `Implementation Target Files` rows, and re-renders a table, then migrate the work item tools that each reimplement this logic so a template format change is made in one place.

## Background
Filed from the tool investigation requested in `memo-issue-order.md` (2026-11-30). Implemented on 2026-11-30 (see the acceptance criteria for what is and is not done); the bullets below describe the state before the change. Verified against the master of that day:
- Result of the migration (probe over all 1269 Plans that have the target table and all 8069 procedures that have the status table, before and after): no real path present before is absent after (checked after normalizing strikethrough, backticks, and trailing notes). Per extractor, the plans whose result changed are: `close_procedures_batch.py` 475 (bare paths now read), `append_plan_work_items.py`/`generate_requirement_traceability.py`/`check_plan_target_rows.py` about 44 gained rows (the seven-column guard dropped) plus about 11 where a strikethrough, a trailing note such as `(if exists)`, or a header row no longer leaks into the path, and the same cleanup (about 12 plans) for `generate_workitem.py`, `check_plan_target_overlaps.py`, `generate_repeated_procedures.py`, and `fill_affected_areas.py`; `check_workitem_traceability.py` 8 gained and a few placeholder rows (`—`, a `File` header) removed. On the procedure side 14 archived procedures whose Notes cell holds an escaped pipe now parse in `set_execution_status.py` (it raised before) and in `clear_gated_markers.py` (it split the cell wrongly); the lenient parser `parse_execution_status_rows` is unchanged.
- Confirmed (`Explicit in code`): `tools/_workitem_status_table.py` is a shared parser for the `### Execution Status` table and is imported by `complete_doc_procedure.py`, `sync_plan_workitem_status.py`, `manage_workitem_stage.py`, `close_procedures_batch.py`, `check_workitem_structure.py`, `set_step_status_batch.py`, `_workitem_status_check.py`, `_workitem_stage_parser.py`, and `_detect_unexecuted_archive.py`.
- Confirmed (`Explicit in code`): `set_execution_status.py` and `clear_gated_markers.py` each define their own table locator and `parse_rows` for the same table (`find_table`, `split_row`, and the separator check are copies; only the exception class differs). They do not share the shared parser's contract: the shared parser is read-only and silently skips a row whose cell count differs from the header, `set_execution_status.py` raises on such a row, and `clear_gated_markers.py` tolerates a seventh cell as a `companion` note and raises on fewer cells.
- Confirmed (`Explicit in data`, probe run on 2026-11-30 over procedures): among the procedures that have an `### Execution Status` table, the shared parser skips at least one row in 103 and `set_execution_status.py` rejects 132 (`clear_gated_markers.py` rejects 86). Among the open procedures and the archived ones from 2026-11-01 on (3329 files), 68 have such a row, all archived; none of the 52 open procedures has one. Examples are a row with one cell too few and a non-canonical status such as `Done`.
- Confirmed (`Explicit in code`): the Plan `Implementation Target Files` table is referenced by many tools and has no shared parser. Separate extractors exist at least in `generate_workitem.py` (`extract_target_file_rows`), `check_plan_target_overlaps.py` (`extract_target_file_rows`), `check_workitem_traceability.py` (`_plan_target_rows`), `check_plan_target_rows.py` (`parse_rows`), `append_plan_work_items.py` (`parse_target_rows`), `generate_requirement_traceability.py` (`parse_target_rows`), `generate_repeated_procedures.py` (`parse_rows`), `fill_affected_areas.py` (`parse_targets`), `close_procedures_batch.py` (`parse_target_paths`), and `_workitem_citation_check.py` (`_table_rows`). They do not agree (probe run on 2026-11-30 over the Plans that have this table, comparing the extracted path sets): all nine agree for 758 of 1269 Plans (60%), and for 284 of the 381 Plans from 2026-11-01 on (75%). The differences are by design in part: `close_procedures_batch.py` accepts only backticked paths and so differs on 85 of the 381 recent Plans; `check_plan_target_rows.py`, `append_plan_work_items.py`, and `generate_requirement_traceability.py` drop a row with fewer than seven cells (12 to 13 recent Plans); only `check_workitem_traceability.py` locates the columns by header and takes the first backticked token, so a trailing annotation such as `(new)` or strikethrough markers do not leak into the path (the other extractors keep them).
- Confirmed (`Explicit in code`): section-boundary helpers are also duplicated, for example in `amend_plan.py`, `compute_plan_dependency_order.py` (named `plan_dependency_order.py` until the 2026-11-30 rename, see `issues/done/20261130-101303_toolname001_rename-four-tools.md`), `check_plan_target_overlaps.py`, `append_plan_work_items.py`, `close_procedures_batch.py`, and `generate_requirement_traceability.py`.
Related archived work: `issues/done/20261117-123331_wftool002_status-vocabulary-unify.md` (status vocabulary) and `issues/done/20261104-152906_toolwrite001_make-mutating-tools-dry-run-and-atomic.md` (dry-run and atomic writes for mutating tools).

## Problem
The same Markdown structures are parsed by independently maintained code, so a change to a template heading or table layout must be applied to every copy, and copies can silently disagree on edge cases. This raises the cost of every later tool change and is the main obstacle to the viewer and the status consolidation filed alongside this issue.

## Reason for Change
The follow-on tool issues issues/done/20261130-094856_wiio002_workitem-view-tool.md and issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md would otherwise add more copies or have to touch every duplicate. No defect is observed today, so this is a maintainability improvement; it is not time-critical but it blocks cheaper follow-on work.

## Implementation Intent
Provide a single, well-tested shared module, `tools/_workitem_markdown.py` (new module, recommended because `_workitem_status_table.py` is specific to the status table), for section bounds, table parsing and rendering, and target-row extraction, and migrate callers incrementally, one tool per reviewable change. The shared parser exposes two modes: a lenient read mode for archived history, and a strict write mode that refuses a row whose cell count differs from the header (decided 2026-11-30, see issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md). The canonical Plan target-path rule is the tolerant one (decided 2026-11-30): locate the `File Path` column by header, take the first backticked token of the cell and otherwise its first token, and apply no seven-column guard. Do not change any template or work item file format.

## Target Files or Areas
- tools/_workitem_status_table.py (existing shared parser) and a new shared module under `tools/` (name: Unknown, see Unresolved Questions)
- Migration candidates listed in Background
- tests/tools/ (the matching `test_*.py` of each migrated tool) and a new parity test module
- tools/TOOL_DESCRIPTIONS.md (document the new shared module)

## Required Changes
- Add the shared module with section-bounds, table-parse, table-render, and Plan target-row functions, plus tests.
- Add a parity test that runs the old and the new parser over the archived corpus (`plans/done/`, `implementations/done/`) and reports every difference.
- Migrate the status-table duplicates (`set_execution_status.py`, `clear_gated_markers.py`) to the shared Execution Status parser, keeping the `companion` handling of `clear_gated_markers.py`; the shared parser serves reads leniently and writes strictly.
- Migrate the target-row extractors and section helpers tool by tool to the tolerant rule. For every tool whose output changes on some archived Plan (for example `close_procedures_batch.py` now accepting a bare path, and the seven-column guard being dropped), list the changed Plans in the change and add a regression test for the new behavior.
- Update `tools/TOOL_DESCRIPTIONS.md`.

## Constraints
- Observable behavior, exit codes, and written file content of every migrated tool stay the same, except where the tolerant target-path rule or the strict write mode (both approved on 2026-11-30) changes a result; each such change is listed in the change that makes it.
- `tools/` modules are size-gated by `tools/check_module_size_tools_baseline.txt`; do not grow a baseline-gated module (for example `manage_workitem_stage.py`, `generate_workitem.py`, `check_workitem_traceability.py`), and lower the baseline when a module shrinks (see the archived plan `plans/done/20261105-110406_toolsizegate001_apply-size-gate-to-tools.md`).
- New or changed mutating behavior keeps `--dry-run` and atomic writes per the toolwrite001 contract.
- Work item file formats and templates are not changed.

## Acceptance Criteria
- [x] One shared module, `tools/_workitem_markdown.py`, owns section bounds, table parsing, row rendering (`render_row`), and Plan target-row extraction (done 2026-11-30).
- [x] No migrated tool keeps its own copy of the logic the shared module provides. The target-row extractors, the section helpers, the table locator and row splitting (`set_execution_status.py` and `clear_gated_markers.py`; the former was later removed), row rendering, the offset-aware cell splitter (`split_cells_with_offsets` in the shared module, used by `_workitem_citation_check.py`), the prefix-matching section lookup of `append_plan_work_items.py` (now `find_heading`, which also reads the older `## Implementation Steps` spelling that 1117 Plans use and the old code could not find), and the lenient Execution Status readers `parse_execution_status_rows` and `parse_execution_status_table` (rebuilt on `parse_table`) are all on the shared module. Parity of the readers over all 9380 plans and procedures with the table heading: only 14 archived procedures differ, all because a Notes cell with an escaped pipe is now one cell instead of a skipped row.
- [x] The before/after probe over the archived corpus shows no difference other than those caused by the approved tolerant rule, each category listed in Background; two corpus invariant tests (`repo_scan`) in `tests/tools/test_workitem_markdown.py` keep the new extraction clean. A permanent old-versus-new test is not possible because the old extractors were removed.
- [x] Every migrated tool's existing tests pass; one expectation changed where the approved rule changes the result: `tests/tools/test_backtick_plan_related_tests.py` (`parse_target_paths` now reads the plain paths of a Plan; step citations are still mapped only when backticked).
- [x] `tools/TOOL_DESCRIPTIONS.md` and `uv run python tools/check_tool_descriptions_sync.py` are consistent.

## Testing Expectations
- Unit tests for the shared module (headings with and without trailing text, empty tables, escaped pipes, missing sections).
- Parity test over the archived corpus before each tool is migrated.
- Run the tool's own tests, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, ruff, `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`, and `uv run python tools/check_tool_descriptions_sync.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` must describe the new shared module. No `docs/` change is expected.

## Out of Scope
- Changing templates, work item formats, or status vocabulary.
- The viewer (issues/done/20261130-094856_wiio002_workitem-view-tool.md), the status and close consolidation (issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md), and the gate coverage (issues/done/20261130-094858_wiio004_workitem-gate-coverage.md).
- ADR, docs, and test-taxonomy checkers that parse tables for other purposes.

## Dependencies
- Blocks, or should land before, issues/done/20261130-094856_wiio002_workitem-view-tool.md and issues/done/20261130-094857_wiio003_workitem-status-close-consolidation.md (Step 2), which build on the shared parser; issues/done/20261130-094858_wiio004_workitem-gate-coverage.md should follow it.
- No open issue under `issues/` and no in-flight plan under `plans/` targets these tools (checked on 2026-11-30); the open Plans `adrr008` to `adrr011` mention them only as verification gates.

## Unresolved Questions
- Resolved 2026-11-30: no live reliance on the old behavior. The Plans whose result changed are all archived; none of the 5 open Plans changes in any extractor. Only closing a batch whose Plan is already archived (`close_procedures_batch.py`) can meet a changed result, and it now maps bare-path targets that it used to ignore, while still marking a Plan step only on archived evidence for every cited target.
- Resolved 2026-11-30: the write mode does not police existing status values. The off-vocabulary values (`Done`, `Complete`, `Skipped`) occur only in archived records (102 files since 2026-11-01); the open procedures and Plans have none, and the vocabulary is enforced at commit time by the structure checker's status-value rule. The writer only writes values of the vocabulary into the rows it selects.

## AI Implementation Instruction
Migrate one tool per change and run the parity test first. Do not change behavior; if the old and new parsers differ, stop and report the difference instead of choosing one. Keep baseline-gated modules from growing, and report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-094855
- **Related target files**: `tools/_workitem_status_table.py`, `tools/set_execution_status.py`, `tools/clear_gated_markers.py`, `tools/generate_workitem.py`, `tools/check_plan_target_overlaps.py`, `tools/check_workitem_traceability.py`, `tools/check_plan_target_rows.py`, `tools/append_plan_work_items.py`, `tools/generate_requirement_traceability.py`, `tools/generate_repeated_procedures.py`, `tools/fill_affected_areas.py`, `tools/close_procedures_batch.py`, `tools/_workitem_citation_check.py`
