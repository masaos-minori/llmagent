# Remove close-batch and consolidate work item status and close tools

## Priority
Medium

## Summary
Remove the `close-batch` subcommand of `manage_workitem_stage.py` (decided), then give Execution Status updates and procedure closing one engine and one command surface, so the overlapping scripts become thin wrappers or are retired.

## Background
Filed from the tool investigation requested in `memo-issue-order.md` (2026-11-30). The maintainer decided on 2026-11-30 that `close-batch` is to be removed. Step 1 (removing `close-batch`) and Step 2 (the status-update consolidation) were completed on 2026-11-30; the bullets below describe the state before them, except where noted. Verified against the master of that day:
- Confirmed (`Explicit in docs and code`): `manage_workitem_stage.py close-batch` marks every row of every procedure and of the owning Plan `Completed` and overwrites their timestamps after checking only that no row is `Pending`; `skills/code-implementation/workflow.md` and `SKILL.md` forbid using it, and `tools/close_procedures_batch.py` (verified close) states it exists because `close-batch` overwrites true statuses.
- Confirmed (`Explicit in code`): `close-batch` is still referenced by its parser entry in `tools/_workitem_stage_parser.py`, `cmd_close_batch` in `tools/manage_workitem_stage.py`, its tests in `tests/tools/test_manage_workitem_stage.py`, the `tools/TOOL_DESCRIPTIONS.md` rows, `skills/plan-to-implementation-procedure/workflow.md` (a sentence about its owning-Plan lookup), `skills/code-implementation/` (warnings against it), and a helper in `tools/_workitem_status_table.py` documented as the rows that stop `close-batch`.
- Confirmed (`Explicit in code`): row-status updates are spread over `set_execution_status.py`, `manage_workitem_stage.py set-step-status`, `set_step_status_batch.py`, `build_batch_close_records.py`, `close_procedure.sh`, and `complete_doc_procedure.py`; closing is spread over `close_procedures_batch.py`, `manage_workitem_stage.py close-*`, and `complete_doc_procedure.py`.
- Confirmed (`Explicit in code`): `dedup_workitem_notes.py` repairs a Notes cell that holds one segment written twice, which is the result of applying `set-step-status --notes` twice; the underlying non-idempotent write is not fixed. `update_execution_status()` in `tools/_workitem_status_table.py` appends the notes text, while `set_execution_status.py` overwrites it. `skills/plan-to-implementation-procedure/workflow-edge.md` documents the workaround "only while that row's Notes is empty (the call appends)".
- Confirmed (`Explicit in code`): there are two status-update engines, not one. `update_execution_status()` (append notes, lenient parsing) is used through `manage_workitem_stage.py` and `set_step_status_batch.py`; `set_execution_status.update_document()` (overwrite notes, strict parsing) is used by `close_procedures_batch.py` and by the code-implementation skill's CLI calls. `close_procedures_batch.py` imports both (`MoveResult`, `move_to_done`, `parse_execution_status_rows`, and `update_execution_status` from `manage_workitem_stage.py`, and `ExecutionStatusError` and `update_document` from `set_execution_status.py`), so those names must stay.
- Confirmed (`Explicit in code`): the code that exists only for `close-batch` in `tools/manage_workitem_stage.py` is `AlreadyClosedBatch`, `_impl_root`, `_prefix_from_plan_path`, `_batch_prefix`, `_discover_batch`, `_extract_source_issue`, `_find_owning_plan`, `_current_stamp`, and `cmd_close_batch` (about 9 KB of a 39 KB module; after the removal the module is 29916 B, still above the size limit, and its baseline entry was lowered to that size), plus `batch_blocking_rows()` in `tools/_workitem_status_table.py`. Outside `tools/`, `tests/`, `skills/`, and the tool descriptions, no repository file (CI, pre-commit, tox, `.claude`) references `close-batch`; a caller outside the repository is not checkable and is treated as absent by the removal decision.
- Confirmed (`Explicit in code`): `complete_doc_procedure.py`, `remove_memo_lines.py`, `clear_gated_markers.py`, `build_batch_close_records.py`, and `dedup_workitem_notes.py` are referenced by no skill, prompt, rule, or `docs/` file; the first three serve a memo-driven batch workflow that uses untracked `memo*.md` files.
Related archived work: `issues/done/20261023-173429_workitem001_single-command-to-close-an-executed-implementation-batch-and-its-plan-status.md` (created `close_procedures_batch.py`) and `issues/done/20261117-123331_wftool002_status-vocabulary-unify.md`.

## Problem
A tool that is documented as unsafe is still invocable and still tested, so it can overwrite true statuses (including `Blocked` rows) if a caller ignores the documentation. Independently, several scripts implement the same row-status update with different options, so behavior and documentation drift apart, and one repair tool exists only to clean up a non-idempotent write.

## Reason for Change
Removing the hazardous path is a decided maintainer action; consolidating the rest reduces the number of entry points that skills must document. No incident is recorded (the hazard is avoided by documentation), so priority is Medium rather than High.

## Implementation Intent
Do it as two reviewable steps. Step 1: remove `close-batch` completely (parser entry, command, tests, documentation rows, skill references, and the helper that exists only for it), shrinking the baseline-gated module. Step 2: choose one status-update engine and one CLI surface, built on the shared parser from issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md. Writes and the close guard refuse a table row whose cell count differs from the header (fail closed; decided 2026-11-30), while read-only checks of archived history stay lenient. Make the Notes write idempotent by not appending a text that the cell already ends with (working default), which removes the "only while Notes is empty" workaround and the need for `dedup_workitem_notes.py`. Because the two engines are both used by skills and by `close_procedures_batch.py`, update the skill references first and keep any legacy script only as a thin wrapper until the repository deprecation policy removes it. The verified close (`close_procedures_batch.py`) stays the way to close a batch. The memo-driven tools (`complete_doc_procedure.py`, `remove_memo_lines.py`, `clear_gated_markers.py`) are out of scope (decided 2026-11-30).

## Target Files or Areas
- tools/manage_workitem_stage.py, tools/_workitem_stage_parser.py, tools/_workitem_status_table.py
- tools/set_execution_status.py, tools/set_step_status_batch.py, tools/build_batch_close_records.py, tools/close_procedure.sh, tools/dedup_workitem_notes.py, tools/close_procedures_batch.py
- tests/tools/test_manage_workitem_stage.py, tests/tools/test_manage_workitem_stage_new.py, tests/tools/test_set_execution_status.py, tests/tools/test_build_batch_close_records.py, tests/tools/test_close_procedures_batch.py
- tools/TOOL_DESCRIPTIONS.md, tools/check_module_size_tools_baseline.txt
- skills/code-implementation/ (SKILL.md, workflow.md, workflow-edge.md), skills/plan-to-implementation-procedure/workflow.md

## Required Changes
- Step 1 (done 2026-11-30): delete `close-batch` and every reference to it, remove its tests, update `tools/TOOL_DESCRIPTIONS.md`, reword the skill sentences that mention it, and lower the `manage_workitem_stage.py` size baseline.
- Step 2 (done 2026-11-30): design the single status-update command surface (row selection, date, notes, batch records) and implement it on the shared parser, with fail-closed writes for a malformed table row.
- Make the Notes update idempotent (no append of a text the cell already ends with) and retire `dedup_workitem_notes.py`, or record why it must stay (done: retired).
- Update `skills/plan-to-implementation-procedure/workflow-edge.md` to drop the "only while Notes is empty" workaround. Not done and not needed: that sentence is about where the `Gated:` marker goes (it must start the Notes cell), not about duplication, so idempotence does not change it; the skill is unchanged.
- Reduce the overlapping scripts to wrappers or remove them, following the deprecation policy in `rules/coding.md`, and update every skill and tool document that names them.

## Constraints
- `close_procedures_batch.py` behavior (verify first, write only what was verified) is preserved, and the names it imports from `manage_workitem_stage.py` and `set_execution_status.py` stay available until it is migrated.
- A malformed Execution Status row blocks a write and the close guard; no currently open procedure has such a row (checked on 2026-11-30), and archived history stays readable by the lenient read mode.
- Existing callers named in skills keep working until the wrappers are retired.
- Mutating tools keep `--dry-run` and atomic writes.
- `manage_workitem_stage.py` is baseline-gated: it must shrink, not grow.
- Deprecated symbols follow the removal rule in `rules/coding.md`.

## Acceptance Criteria
- [x] `close-batch` no longer exists in the parser, the command code, the tests, the tool descriptions, or the skills, and `rg 'close-batch|cmd_close_batch'` finds nothing outside archived history (Step 1; verified 2026-11-30, the subcommand is now rejected as an invalid choice).
- [x] One documented command surface updates Execution Status rows, covering the selections the current scripts provide: `manage_workitem_stage.py set-step-status` (a step list such as `1,4` or `2a`, or a description) and `set-status` (every row), with `--notes`, `--note STEP:TEXT`, `--started`, `--completed`, `--date`, and `--dry-run`, all through the one writer `update_status_table` in `tools/_workitem_status_table.py`; `set_step_status_batch.py` applies records through the same writer.
- [x] Applying the same Notes update twice leaves the Notes cell unchanged (`--notes` appends only when the cell does not already end with the text; `--note STEP:TEXT` and a batch record's `notes` replace the cell; tests apply each twice and compare file hashes).
- [x] Each remaining legacy script is a thin wrapper or is removed, and no skill references a removed script: `set_execution_status.py`, `close_procedure.sh`, and `dedup_workitem_notes.py` were removed (no caller was left after the skills, `close_procedures_batch.py`, and the tool descriptions were updated); `set_step_status_batch.py` and `build_batch_close_records.py` stay and use the shared writer.
- [x] `uv run python tools/check_tool_descriptions_sync.py` and the module-size gate pass (the `manage_workitem_stage.py` baseline was lowered again, to 29888 B).

## Testing Expectations
- Keep the tests of the verified close and the status tests passing; add tests for the consolidated command and for the idempotent Notes update.
- Run `uv run python tools/check_tool_descriptions_sync.py`, the tools module-size gate, mypy, ruff, and `uv run python tools/check_skill_size.py` after skill edits; run the tool-gate runner `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` and the code-implementation and plan-to-implementation-procedure skill documents change. Remove statements that exist only to warn against `close-batch`.

## Out of Scope
- Changing the Execution Status vocabulary or template.
- Changing `close_procedures_batch.py` verification rules.
- The memo-driven tools `complete_doc_procedure.py`, `remove_memo_lines.py`, and `clear_gated_markers.py` (decided 2026-11-30: not part of this consolidation).
- The shared parser itself (issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md) and the viewer (issues/done/20261130-094856_wiio002_workitem-view-tool.md).

## Dependencies
- Step 1 (removing `close-batch`) has no dependency and is done (2026-11-30).
- Step 2 should follow issues/done/20261130-094855_wiio001_shared-workitem-markdown-parser.md so it builds on the shared parser.
- No open issue or in-flight plan targets these tools (checked on 2026-11-30).

## Unresolved Questions
- Resolved 2026-11-30: the single engine is a new `update_status_table` in `_workitem_status_table.py`, built on the shared Markdown parser; the old `update_execution_status` and `update_document` are gone. Both Notes semantics are kept and are each idempotent: `--notes` appends once, `--note STEP:TEXT` replaces. Rows are selected by step labels (strings, so `1.1` and `2a` work), by description, or all.
- Resolved 2026-11-30: a batch record's `notes` now replaces the row's Notes (the builder already writes the final text, which is why appending duplicated it), and a procedure superseded with `--superseded` now also marks rows whose step label is not a number (they were left `Pending` before).
- Resolved by an existing rule: legacy script retention follows the deprecation policy in `rules/coding.md` (removed the next time a Plan touches the file, once a zero-caller `rg` re-check holds), so no separate period is set.
- Not checkable and not blocking: whether any process outside this repository calls `close-batch`; the removal was decided regardless, and nothing inside the repository (CI, hooks, tox, settings, skills, tools, tests) calls it.

## AI Implementation Instruction
Do Step 1 and Step 2 as separate commits. Before removing a script, search for every caller in `skills/`, `tools/`, `tests/`, and hooks. Do not change the verified close behavior. Stop and report if a caller of a removed command is found outside the planned updates. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-094857
- **Related target files**: `tools/manage_workitem_stage.py`, `tools/_workitem_stage_parser.py`, `tools/_workitem_status_table.py`, `tools/set_step_status_batch.py`, `tools/build_batch_close_records.py`, `tools/close_procedures_batch.py`
