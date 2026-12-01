## Goal
- Make `tools/view_workitem.py` the single read-only entry point for work items by removing the `list` and `show` subcommands of `tools/manage_workitem_stage.py` and moving every caller to the viewer, so that the stage tool is the transition tool only (close, set-status, set-step-status, detect-stale, detect-unexecuted-archive).

## Priority
Medium

## Scope
- **In-Scope**: replace the validation gate and the `rules/tool-gates.md` row that run the stage tool's `list`; replace the pre-flight instruction in `skills/code-implementation/workflow.md`; delete the `list` and `show` subcommands (parser, command functions, dispatch, usage text) with the helpers only they use; remove or redirect the stage tool's tests of them; drop the module-size baseline entry that becomes stale; update `tools/TOOL_DESCRIPTIONS.md` and the docstring of the plan-order helper module.
- **Out-of-Scope**: any change to `close-issue`, `close-plan`, `close-implementation`, `set-status`, `set-step-status`, `detect-stale`, or `detect-unexecuted-archive`; extending the viewer or adding the index cache (the sibling issue "workitem-index-cache", id wkitem001); keeping a wrapper or alias for the removed commands; rewriting any archived work item under a `done/` directory.
- **Dependencies**: The viewer features this change relies on (status filter, Plan-order listing, release-unit output, multi-section `show`) landed with the issue "workitem-viewer-filters" (wkitem002), which is closed, so nothing blocks this Plan. It is related to, but does not block, the issue "workitem-index-cache" (wkitem001).

## Background
`tools/view_workitem.py` lists, traces, and shows issues, plans, and procedures; `tools/manage_workitem_stage.py` also had `list` and `show`, limited to plans and procedures. Since the wkitem002 change the viewer covers every behavior of those two commands: `list --status` and `--priority`, `list --by-unit`, `order PLAN`, and `show PATH --section NAME` with the `Release unit:` line. The stage tool's read commands are referenced by (Explicit in code, checked in Step 3):
- the fast-mode gate `manage_workitem_stage_list` in `tools/_validation_gate_defs.py`, which `rules/tool-gates.md` "When to run which tool" mirrors; a drift check fails when the two differ;
- the `rules/tool-gates.md` row for in-flight work item status;
- the pre-flight bullet of the Question policy in `skills/code-implementation/workflow.md`;
- the `list` and `show` bullets of the `manage_workitem_stage.py` subcommand reference and the usage text in the module docstring;
- the stage tool's own tests (twelve test functions in `tests/tools/test_manage_workitem_stage.py`, two test classes in `tests/tools/test_manage_workitem_stage_new.py`).

Corrected understanding from Step 2: the Issue says other `skills/*/workflow*.md` files might name the removed commands (Needs confirmation). A search of `tools/`, `tests/`, `rules/`, `skills/`, `prompts/`, `docs/`, `templates/`, `.pre-commit-config.yaml`, and `.github/` (excluding `done/` directories) found exactly the references listed above and no others; the other workflow files name only `close-*` and `set-step-status`. After the removal `tools/manage_workitem_stage.py` falls below the 24576 B module size gate (26018 B now, about 22174 B without the three command functions), so its entry in `tools/check_module_size_tools_baseline.txt` becomes a stale baseline entry, which `tools/check_module_size.py` reports as a failure; the Issue lists that file only as "may shrink".

## Problem
Two read entry points with different path handling and output shape make the reader choose, and the stage tool carries read logic (status grouping, release-unit grouping, the Execution Status table printer) that belongs with the viewer. Leaving both in place keeps the duplication and leaves the documentation ambiguous about which tool is canonical.

## Reason for Change
The viewer now covers the stage tool's read behavior, so keeping both only adds maintenance cost and documentation drift. Removing the commands in the same change as the caller updates avoids a period with dangling references.

## Implementation Intent
- Switch the callers first (gate, rule row, skill bullet), while both tools still work, so no reference dangles at any point.
- Then delete the read commands from the stage tool and its parser, keeping every name another module imports, and delete the stage tests of the removed commands in the same release unit, because those tests fail until they are removed. No wrapper and no alias: a removed subcommand fails with the standard argparse usage error.
- Finally update the tool documentation and the stale module-size baseline.
- Rename the gate to match the tool it runs (`view_workitem_list`); keep its path patterns and mode.

## Requirements
- `REQ-001`: The fast-mode gate that inspects in-flight work item status MUST run `tools/view_workitem.py list --kind <kind> --status <status>` instead of the stage tool's `list`, under the name `view_workitem_list` with unchanged path patterns and mode, and the `rules/tool-gates.md` row MUST change in the same phase so `uv run python tools/run_validation_gates.py drift` reports no drift.
- `REQ-002`: Every instruction to run `manage_workitem_stage.py list` or `show` in `rules/tool-gates.md` and `skills/code-implementation/workflow.md` MUST name the viewer equivalent (`list`, `order`, or `show PATH --section "Execution Status"`); after the change a search of `tools/`, `tests/`, `rules/`, `skills/`, `prompts/`, `docs/`, `templates/`, `.pre-commit-config.yaml`, and `.github/` finds no instruction to run the removed commands (matches in `done/` history are acceptable).
- `REQ-003`: `tools/manage_workitem_stage.py` and `tools/_workitem_stage_parser.py` MUST no longer define the `list` and `show` subcommands, their command functions, their dispatch branches, or their usage text, nor imports left unused by the removal; every name imported by another module (`MoveResult`, `move_to_done`, `parse_execution_status_rows`, `EXECUTION_STATUS_HEADING`, `build_parser`, the remaining `cmd_*`) MUST stay; `manage_workitem_stage.py list` and `show` MUST exit with the argparse usage error (exit 2) and `--help` MUST no longer list them.
- `REQ-004`: The stage tool's tests of the removed commands MUST be removed (their behavior is covered by the viewer tests added with wkitem002), tests that import the Execution Status table parser through the stage tool MUST import it from `tools/_workitem_status_table.py`, and the tests of the remaining subcommands MUST pass unchanged.
- `REQ-005`: `tools/TOOL_DESCRIPTIONS.md` MUST drop the `list` and `show` entries of the stage tool, `tools/_workitem_plan_order.py` MUST state that it is used by the viewer, and the stale `manage_workitem_stage.py` entry MUST be removed from `tools/check_module_size_tools_baseline.txt`, so `tools/check_tool_descriptions_sync.py` and `tools/check_module_size.py` pass.
- `REQ-006`: The behavior and exit codes of `close-issue`, `close-plan`, `close-implementation`, `set-status`, `set-step-status`, `detect-stale`, and `detect-unexecuted-archive` MUST NOT change.
- `REQ-007`: The replaced commands MUST be run on the live tree (the viewer equivalents of the pre-flight and the gate) and the reference search MUST be recorded, before the change is called done.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_validation_gate_defs.py` | modify: replace the gate `manage_workitem_stage_list` by `view_workitem_list` running the viewer's `list --kind <kind> --status <status>` | The gate runs the command being removed; `rules/tool-gates.md` and this table must agree. | REQ-001; AC-01 | Gate `manage_workitem_stage_list` with command `tools/manage_workitem_stage.py list --kind <kind> --status <status>`, patterns `plans/**` and `implementations/**`, mode fast, source `SOURCE_ROUTING`; the only other occurrence of the name is the Issue (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `rules/tool-gates.md` | modify: the row "Need the current list of in-flight ... workitems" runs the viewer's `list --kind <kind> --status <status>` and `show <path> --section "Execution Status"` | The row names the removed commands and is the drift-checked source of the gate. | REQ-001, REQ-002; AC-01, AC-02 | The row exists in "When to run which tool"; `tools/_validation_gate_drift.py` compares its Run cell with the gate table by checker id; `check_skill_size.py --headroom` reports 158 B headroom against the 20480 B limit, so the replacement must not grow the file by more than that (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `skills/code-implementation/workflow.md` | modify: the Question policy pre-flight bullet runs `view_workitem.py list` or `show PATH --section "Execution Status"` instead of the stage tool's `list` or `show` | The bullet names the removed commands. | REQ-002; AC-02 | The bullet reads "`uv run python tools/manage_workitem_stage.py list` or `show` for work-item stage"; the other mentions of the stage tool in the file name `close-implementation` and `set-step-status` only; headroom 1384 B against the baseline ceiling (checked in Step 3) | N/A: skill text; verified by `tools/check_skill_size.py` and `tools/check_skills_heading_cycles.py` | Verified |
| `tools/manage_workitem_stage.py` | modify: delete `cmd_list_order`, `cmd_list`, `cmd_show`, the `list` and `show` dispatch branches, their docstring usage lines, and the imports they alone use | The read commands move to the viewer. | REQ-003, REQ-006; AC-03, AC-06 | `cmd_list_order`, `cmd_list`, `cmd_show` and the two dispatch branches are in this file; `_get_workitem_files` and `_get_status_from_file` stay because `cmd_detect_stale` uses them; `parse_execution_status_rows` and `EXECUTION_STATUS_HEADING` stay because `cmd_close_implementation` uses them; `tools/close_procedures_batch.py`, `tools/complete_doc_procedure.py`, and `tools/compute_plan_dependency_order.py` import only `MoveResult`, `move_to_done`, and `parse_execution_status_rows` from it (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py` | Verified |
| `tools/_workitem_stage_parser.py` | modify: delete the `list` and `show` subparsers | The parser must no longer accept the removed commands. | REQ-003; AC-03 | The `list` subparser (`--kind`, `--status`, `--plan`, `--order`) and the `show` subparser (`kind`, `path`) end `build_parser`; `_valid_status_type` stays because `set-status` uses it (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py` | Verified |
| `tools/check_module_size_tools_baseline.txt` | modify: remove the `manage_workitem_stage.py` entry | The file drops under the 24576 B gate after the removal, and a baseline entry for a file under the limit is stale and fails the check. | REQ-005; AC-05 | The entry records 28672 B; the file is 26018 B now and about 22174 B without the three command functions; `tools/check_module_size.py` reports a stale entry as a failure (checked in Step 3) | N/A: data file; verified by `tools/check_module_size.py` | Verified |
| `tests/tools/test_manage_workitem_stage.py` | modify: remove the twelve tests of `list --plan --order`, `list` grouping, and `show` and the fixtures only they use; import `parse_execution_status_rows` and `parse_execution_status_table` from `tools/_workitem_status_table.py` | The tests exercise removed commands. | REQ-004, REQ-006; AC-04, AC-06 | Tests `test_list_order_*` (eight), `test_list_without_order_output_is_unchanged`, `test_list_groups_members_of_one_release_unit`, `test_list_same_unit_name_under_two_plans_makes_two_groups`, `test_list_without_units_prints_the_ungrouped_format`, `test_show_prints_release_unit_only_for_a_member`; the module imports `cmd_list`, `cmd_show`, and the two table parsers from the stage tool (checked in Step 3) | `tests/tools/test_manage_workitem_stage.py` | Verified |
| `tests/tools/test_manage_workitem_stage_new.py` | modify: remove `TestList` and `TestShow`; import `EXECUTION_STATUS_HEADING` and `parse_execution_status_table` from `tools/_workitem_status_table.py` if the remaining tests use them | The tests exercise removed commands. | REQ-004, REQ-006; AC-04, AC-06 | `TestList` (four tests) and `TestShow` (three tests); the module imports `cmd_list`, `cmd_show`, `EXECUTION_STATUS_HEADING`, and `parse_execution_status_table` from the stage tool (checked in Step 3) | `tests/tools/test_manage_workitem_stage_new.py` | Verified |
| `tools/_workitem_plan_order.py` | modify: the module docstring says it is shared by the stage tool and the viewer | After the removal only the viewer uses it. | REQ-005; AC-05 | The first docstring paragraph reads "Shared by `manage_workitem_stage.py` and `view_workitem.py`"; no other module imports it (checked in Step 3) | `tests/tools/test_workitem_plan_order.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | modify: drop the `list` and `show` bullets of the stage tool's subcommand reference, and update the `_workitem_plan_order.py` row | Tool inventory must match `tools/` (`check_tool_descriptions_sync.py`). | REQ-005; AC-05 | The subcommand reference has the bullets `list` (with `list --plan --order`) and `show` under "Status updates and queries"; the `_workitem_plan_order.py` row says it is shared by both tools (checked in Step 3) | N/A: documentation; verified by `tools/check_tool_descriptions_sync.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/view_workitem.py` | The viewer commands that replace the removed ones (`list --status`, `order`, `show --section`); their exact flags are what the callers must name | `rules/tool-gates.md`, `skills/code-implementation/workflow.md`, REQ-002 |
| `tests/tools/test_view_workitem.py` | Shows which behavior of the removed commands the viewer tests already cover, so removing the stage tests loses no coverage | `tests/tools/test_manage_workitem_stage.py`, REQ-004 |
| `tools/_workitem_status_table.py` | Defines the table parser names that tests must import after the stage tool stops importing them | `tests/tools/test_manage_workitem_stage_new.py`, REQ-004 |
| `tests/tools/test_run_validation_gates.py` | Holds the drift and checker-id tests that compare the gate table with `rules/tool-gates.md` | `tools/_validation_gate_defs.py`, REQ-001 |
| `tools/_validation_gate_drift.py` | Derives the checker id from a Run cell and compares it with the gate table | `rules/tool-gates.md`, REQ-001 |
| `tools/check_module_size.py` | Defines the stale-baseline-entry rule that the removal triggers | `tools/check_module_size_tools_baseline.txt`, REQ-005 |
| `tools/close_procedures_batch.py` | Imports `MoveResult`, `move_to_done`, and `parse_execution_status_rows` from the stage tool, which must stay | `tools/manage_workitem_stage.py`, REQ-003 |
| `tools/complete_doc_procedure.py` | Imports `move_to_done` from the stage tool, which must stay | `tools/manage_workitem_stage.py`, REQ-003 |
| `tools/compute_plan_dependency_order.py` | Imports `parse_execution_status_rows` from the stage tool, which must stay | `tools/manage_workitem_stage.py`, REQ-003 |
| `tools/check_tool_descriptions_sync.py` | The checker that fails when `tools/` and `tools/TOOL_DESCRIPTIONS.md` drift | `tools/TOOL_DESCRIPTIONS.md`, REQ-005 |

## Acceptance Criteria
- `AC-01` (REQ-001): `tools/_validation_gate_defs.py` has no gate `manage_workitem_stage_list` and has `view_workitem_list` with the viewer command and unchanged patterns and mode; `uv run python tools/run_validation_gates.py drift` and `uv run pytest tests/tools/test_run_validation_gates.py` pass; the `rules/tool-gates.md` row names the same command.
- `AC-02` (REQ-002): A search of `tools/`, `tests/`, `rules/`, `skills/`, `prompts/`, `docs/`, `templates/`, `.pre-commit-config.yaml`, and `.github/` (excluding `done/`) finds no instruction to run `manage_workitem_stage.py list` or `show`; the pre-flight bullet and the rule row name viewer commands that run on the live tree.
- `AC-03` (REQ-003): `uv run python tools/manage_workitem_stage.py list` and `... show plan x.md` exit with the usage error (exit 2) and `--help` no longer lists them; the module defines none of the removed functions; no remaining module imports a removed symbol (`uv run python tools/scan_change_consumers.py --seed cmd_list` and `--seed cmd_show` list no consumer outside the viewer's own `cmd_list` and `cmd_show`, which are different functions).
- `AC-04` (REQ-004): `uv run pytest tests/tools -q` passes; the stage tests of the removed commands are gone; tests that need the table parser import it from `tools/_workitem_status_table.py`.
- `AC-05` (REQ-005): `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` pass; `tools/TOOL_DESCRIPTIONS.md` has no `list` or `show` bullet for the stage tool; the docstring of `tools/_workitem_plan_order.py` names the viewer only.
- `AC-06` (REQ-006): The tests of the remaining subcommands pass unchanged, and `tests/tools/test_close_procedures_batch.py` and `tests/tools/test_workitem_status_update.py` pass.
- `AC-07` (REQ-007): The viewer equivalents of the gate and the pre-flight (`list --kind K --status X`, `order P`, `show P --section "Execution Status"`) run on the live tree with exit 0, and the reference search result is recorded in the implementing change.

## Tests
- Gate drift (`REQ-001`): `tests/tools/test_run_validation_gates.py` (id derivation, drift against the real `rules/tool-gates.md`) and `uv run python tools/run_validation_gates.py drift`.
- Removed commands (`REQ-003`): a manual check that `list` and `show` exit 2; no new test is written, because a removed argparse subcommand is not behavior worth pinning.
- Regression (`REQ-004`, `REQ-006`): `uv run pytest tests/tools -q`, including `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py`, `tests/tools/test_close_procedures_batch.py`, `tests/tools/test_workitem_status_update.py`, `tests/tools/test_view_workitem.py`, and `tests/tools/test_workitem_plan_order.py`.
- Docs and baseline (`REQ-005`): `check_tool_descriptions_sync.py` and `check_module_size.py`.
- Live tree (`REQ-007`): the viewer commands of `AC-07`.

## Documentation Impact
N/A: no `docs/*.md` change is required. The routing and skill text (`rules/tool-gates.md`, `skills/code-implementation/workflow.md`) and `tools/TOOL_DESCRIPTIONS.md` are rows of this Plan (REQ-001, REQ-002, REQ-005). Skill edits that revise a procedure follow the `routing.md` Documentation row exception.

## Assumptions
- The viewer's `list --status` takes the status text literally, while the removed command also normalized aliases (`InProgress`, `in_progress`). The only callers found use the canonical value (`<status>` placeholder, `In Progress`), so the difference is accepted; a caller using an alias passes the canonical value instead.
- The removed `show KIND PATH` printed the whole `### Execution Status` table or exit 1; the replacement `show PATH --section "Execution Status"` prints the section body and exits 3 when the section is missing. Callers read the output, not the exit code, so the difference is accepted.
- The viewer resolves paths from the repository root (its `--root` default) while the removed commands used the current directory; every documented invocation runs from the repository root.
- The gate is renamed to `view_workitem_list` so its name matches the tool it runs; no document or test names the old gate (only the Issue does).
- No caller outside this repository runs the removed commands.
- Overlap judgment (Step 8b, `uv run python tools/check_plan_target_overlaps.py` at HEAD `d3e514c47`): `rules/tool-gates.md` is also targeted by the Frozen Plan adrr012 (its `check_adr_preservation.py` gate row), and `tools/TOOL_DESCRIPTIONS.md` by adrr011 (the `check_adr_structure.py` row) and adrr012 (the two `check_adr_preservation.py` rows). The designs are compatible: this Plan edits different rows (the in-flight status row, the stage tool's `list` and `show` bullets, and the `_workitem_plan_order.py` row), anchored by tool name and not by line number. `rules/tool-gates.md` has only 158 B of size headroom, which adrr012 may also use; whichever Plan lands later re-measures it (UNK-01). No other target file of this Plan is shared with another Frozen Plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the replacement text of the `rules/tool-gates.md` row fits the 20480 B size limit (158 B headroom) | The final length is known only after the edit | Measure with `uv run python tools/check_skill_size.py --headroom rules/tool-gates.md`; keep the Run cell and description no longer than the current text plus the headroom, or move wording out of the row | False |
| UNK-02 | Whether `tools/manage_workitem_stage.py` is under the 24576 B gate after the removal | The size is an estimate of about 22174 B (functions only); the docstring, imports, and dispatch also shrink | Run `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` after the code change; if the file is still over the gate, keep the baseline entry at the new size instead of removing it, which is a Fallout amendment of that row | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_validation_gate_defs.py` | Modify | Medium: imported by `tools/run_validation_gates.py`; the gate table is compared with `rules/tool-gates.md` by the drift check | 15 | High (single author) | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Medium: read by every workflow that runs checkers and by the drift check; 158 B size headroom | 12 | High (single author) | not applicable (rsynced) |
| `skills/code-implementation/workflow.md` | Modify | Medium: loaded by every `code-implementation` run | 27 | High (single author) | not applicable (rsynced) |
| `tools/manage_workitem_stage.py` | Modify | High: imported by `tools/close_procedures_batch.py`, `tools/complete_doc_procedure.py`, `tools/compute_plan_dependency_order.py`, and the stage-tool test modules; only the three command functions and their imports go | 11 | High (single author) | not applicable (rsynced) |
| `tools/_workitem_stage_parser.py` | Modify | Medium: imported only by the stage tool | 6 | High (single author) | not applicable (rsynced) |
| `tools/check_module_size_tools_baseline.txt` | Modify | Low: read only by `tools/check_module_size.py` | 47 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_manage_workitem_stage.py` | Modify | Low: test only | 5 | High (single author) | not applicable (rsynced) |
| `tests/tools/test_manage_workitem_stage_new.py` | Modify | Low: test only | 0 | High (single author) | not applicable (rsynced) |
| `tools/_workitem_plan_order.py` | Modify | Low: docstring only | 1 | High (single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: read by `tools/find_tool.py` and `tools/check_tool_descriptions_sync.py` | 113 | High (single author) | not applicable (rsynced) |

## Design
- **Order of changes**: callers first (Phase 1) while both tools still work, then the code removal and its tests in one release unit (Phases 2 and 3), then the documentation (Phase 4). No phase leaves a dangling reference to the removed commands except inside a release unit.
- **Why release units**: the gate row and the rule row of Phase 1 are a drift-checked pair (unit `gate-rule-pair`). Removing the commands (Phase 2) makes the stage tool's own `list` and `show` tests fail until Phase 3 removes them, and the module-size gate needs the baseline row that Phase 2 also carries; the two phases cannot be validated alone.
- **Gate and rule pair**: the drift check compares the Run cell of the `rules/tool-gates.md` row with the gate command by checker id (`view_workitem:list`), so Phase 1 changes both together. The gate keeps its placeholders (`<kind>`, `<status>`), so it stays hidden from the default summary as before.
- **Names that stay in the stage tool**: `MoveResult`, `move_to_done`, `parse_execution_status_rows`, `EXECUTION_STATUS_HEADING`, `build_parser`, `_get_workitem_files`, `_get_status_from_file`, and the remaining `cmd_*`. The table-printing helpers (`build_table_header_line`, `build_table_separator_line`, `build_data_row_line`) and `parse_execution_status_table` are imported by the stage tool only for `show`; tests that need them import them from `tools/_workitem_status_table.py`.
- **Consumer scan** (`scan_change_consumers.py --seed cmd_list`, `--seed cmd_show`, `--seed cmd_list_order`, `--seed _get_workitem_files`, `--seed _get_status_from_file`): the direct consumers of `cmd_list`, `cmd_show`, and `cmd_list_order` are the stage tool and its two test modules (the viewer's own `cmd_show` is a different function); the helpers `_get_workitem_files` and `_get_status_from_file` are used only inside the stage tool, by `cmd_detect_stale` as well. Other modules: `not affected: they import only names that stay`.
- **Predictable fallout check**: module size — `tools/manage_workitem_stage.py` shrinks below the gate, so its baseline row goes (row 6); skill size — `rules/tool-gates.md` has 158 B headroom, `skills/code-implementation/workflow.md` 1384 B (UNK-01); pinned counts — no test pins the gate count or the subcommand list (`test_find_tool.py` only checks that `manage_workitem_stage.py` is found); tool inventory — no tool is added or removed, only descriptions change (row 10); generated blocks — `not affected: no generated-reference domain changes`.
- **Path classification**: Path B (more than 3 target files and removal of a runtime-facing CLI contract). Architecture: `tools/` is outside the `scripts/` import-linter contracts. Dependency graph: see Affected areas. Operational dependencies: none (no network, DB, or port).
- **Validation quality baseline** (before any change): `radon cc` grades of `tools/manage_workitem_stage.py` — `cmd_list` `D (21)`, `_update_rows` `C (15)`, `move_to_done` `C (11)`, `cmd_close_implementation` `C (11)`; the removal deletes `cmd_list`, `cmd_list_order`, and `cmd_show`. `vulture scripts/` and `bandit -r scripts/` findings are pre-existing and unrelated (no row is under `scripts/`). `diff-cover` measures `scripts/` only, so changed-line coverage is vacuously met.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Move the callers to the viewer**
   - [ ] Replace the gate by `view_workitem_list` (REQ-001; `tools/_validation_gate_defs.py`)
   - [ ] Update the matching row so the drift check passes (REQ-001, REQ-002; `rules/tool-gates.md`)
   - [ ] Update the pre-flight bullet (REQ-002; `skills/code-implementation/workflow.md`)
2. **Phase 2: Remove the read commands and the stale baseline entry**
   - [ ] Delete `cmd_list_order`, `cmd_list`, `cmd_show`, their dispatch, usage text, and unused imports (REQ-003, REQ-006; `tools/manage_workitem_stage.py`)
   - [ ] Delete the `list` and `show` subparsers (REQ-003; `tools/_workitem_stage_parser.py`)
   - [ ] Remove the stale baseline entry once the module is under the gate (REQ-005; `tools/check_module_size_tools_baseline.txt`)
3. **Phase 3: Remove the stage tests of the removed commands**
   - [ ] Remove the twelve tests and their fixtures; redirect the table-parser imports (REQ-004, REQ-006; `tests/tools/test_manage_workitem_stage.py`)
   - [ ] Remove `TestList` and `TestShow`; redirect the imports (REQ-004, REQ-006; `tests/tools/test_manage_workitem_stage_new.py`)
4. **Phase 4: Documentation and live-tree verification**
   - [ ] State in the docstring that the helper is used by the viewer (REQ-005; `tools/_workitem_plan_order.py`)
   - [ ] Drop the `list` and `show` bullets and update the helper row (REQ-005; `tools/TOOL_DESCRIPTIONS.md`)
   - [ ] Run the reference search and the viewer equivalents on the live tree and record the results in the implementing change (REQ-002, REQ-007; `rules/tool-gates.md`)
   - [ ] No deploy step: no file under `scripts/` or `config/` changes, so `skills/deploy/SKILL.md` is not involved.

### Release units
**Unit**: gate-rule-pair | **Phases**: 1 | **Reason**: the gate table in `tools/_validation_gate_defs.py` and the `rules/tool-gates.md` row are compared by the drift check, so after one of the two rows is changed the drift test fails until the other is, and the two procedures cannot be validated alone.
**Unit**: stage-read-removal | **Phases**: 2, 3 | **Reason**: removing the `list` and `show` commands in Phase 2 makes the stage tool's own tests of them fail until Phase 3 removes those tests, and the module-size gate needs the baseline row Phase 2 also removes, so the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_validation_gate_defs.py`, `rules/tool-gates.md` | Drift and id tests | `uv run pytest tests/tools/test_run_validation_gates.py -v`; `uv run python tools/run_validation_gates.py drift` | pass, no drift |
| `skills/code-implementation/workflow.md`, `rules/tool-gates.md` | Size and cross-reference checks | `uv run python tools/check_skill_size.py --headroom skills/code-implementation/workflow.md rules/tool-gates.md`; `uv run python tools/check_skills_heading_cycles.py` | within ceilings, no cycle |
| `tools/manage_workitem_stage.py`, `tools/_workitem_stage_parser.py` | Regression | `uv run pytest tests/tools -q`; `uv run python tools/manage_workitem_stage.py list` exits 2 | pass; usage error for the removed command |
| All changed `tools/*.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `uv run bandit tools/<file>.py` | clean |
| `tools/check_module_size_tools_baseline.txt` | Gate | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | pass, no stale entry |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| Whole change | Reference search and gates | `rg -n "manage_workitem_stage" tools tests rules skills prompts docs templates .github .pre-commit-config.yaml` filtered for `list` and `show`; `uv run python tools/run_validation_gates.py` | no instruction to run the removed commands; no `Fail` or `Blocked` |

## Risks
- **Risk**: Deleting a symbol that another module imports breaks it (likelihood: low; blast radius measured: 3 tool modules and 2 test modules import from the stage tool) → **Mitigation**: only the three command functions and imports used by them alone are removed; `scan_change_consumers.py` found no consumer of the removed names outside the stage tool and its two test modules; the full `tests/tools` run covers the importers.
- **Risk**: The gate table and `rules/tool-gates.md` drift apart if only one is changed (likelihood: medium) → **Mitigation**: both change in Phase 1, and `run_validation_gates.py drift` plus `tests/tools/test_run_validation_gates.py` verify the pair.
- **Risk**: A caller depends on a behavior the viewer does not reproduce, such as status aliases (likelihood: low) → **Mitigation**: the Assumptions record each difference; all callers found use canonical values; the live-tree run of `REQ-007` confirms the replacements.
- **Risk**: The module-size baseline entry becomes stale and fails the gate, or the file stays over the gate (likelihood: medium) → **Mitigation**: row 6 removes the entry, UNK-02 gives the fallback of lowering it instead.
- **Risk**: The `rules/tool-gates.md` edit exceeds its 20480 B limit (likelihood: low; 158 B headroom) → **Mitigation**: UNK-01; keep the replacement within the headroom.
- **Risk**: Removing tests loses coverage of `_get_workitem_files` or the status reader (likelihood: low) → **Mitigation**: `cmd_detect_stale` keeps its tests and uses both; the removed commands' behavior is covered by the viewer tests added with wkitem002.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the callers to the viewer: the gate, the rule row, and the pre-flight bullet | Completed | — | 20261201-110504 |  |
| 2 | Remove the read commands from `tools/manage_workitem_stage.py` and `tools/_workitem_stage_parser.py` and the stale baseline entry | Completed | — | 20261201-112722 |  |
| 3 | Remove the stage tests of the removed commands | Completed | — | 20261201-112722 |  |
| 4 | Update the docstring and `tools/TOOL_DESCRIPTIONS.md`, and run the live-tree verification | Completed | — | 20261201-112722 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-101508_01_tools__validation_gate_defs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-101508_02_rules_tool-gates.md.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261201-101508_03_skills_code-implementation_workflow.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-101508_04_tools_manage_workitem_stage.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-101508_05_tools__workitem_stage_parser.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-101508_06_tools_check_module_size_tools_baseline.txt.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-101508_07_tests_tools_test_manage_workitem_stage.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-101508_08_tests_tools_test_manage_workitem_stage_new.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-101508_09_tools__workitem_plan_order.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-101508_10_tools_TOOL_DESCRIPTIONS.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-100952
- **Evidence revision**: d3e514c47a29cff9f0621c204f50bf8a0f3dde0f
- **Related target files**: `tools/_validation_gate_defs.py`, `rules/tool-gates.md`, `skills/code-implementation/workflow.md`, `tools/manage_workitem_stage.py`, `tools/_workitem_stage_parser.py`, `tools/check_module_size_tools_baseline.txt`, `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage_new.py`, `tools/_workitem_plan_order.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; gate `manage_workitem_stage_list` | `tools/_validation_gate_defs.py` | Phase 1 | AC-01 | Tests: gate drift | Confirmed by repository evidence |
| REQ-001 | Required Changes; drift check | `rules/tool-gates.md` | Phase 1 | AC-01 | Tests: gate drift | Confirmed by repository evidence |
| REQ-002 | Required Changes; Documentation Impact | `rules/tool-gates.md` | Phase 1, Phase 4 | AC-02 | Validation plan: reference search | Explicit in issue |
| REQ-002 | Required Changes | `skills/code-implementation/workflow.md` | Phase 1 | AC-02 | Validation plan: size and cross-reference checks | Explicit in issue |
| REQ-003 | Implementation Intent | `tools/manage_workitem_stage.py` | Phase 2 | AC-03 | Validation plan: regression | Confirmed by repository evidence |
| REQ-003 | Implementation Intent | `tools/_workitem_stage_parser.py` | Phase 2 | AC-03 | Validation plan: regression | Confirmed by repository evidence |
| REQ-004 | Required Changes | `tests/tools/test_manage_workitem_stage.py` | Phase 3 | AC-04 | Tests: regression | Confirmed by repository evidence |
| REQ-004 | Required Changes | `tests/tools/test_manage_workitem_stage_new.py` | Phase 3 | AC-04 | Tests: regression | Confirmed by repository evidence |
| REQ-005 | Required Changes; Documentation Impact | `tools/TOOL_DESCRIPTIONS.md` | Phase 4 | AC-05 | Validation plan: consistency | Explicit in issue |
| REQ-005 | Target Files or Areas; stale baseline rule | `tools/check_module_size_tools_baseline.txt` | Phase 2 | AC-05 | Validation plan: module size gate | Derived from confirmed evidence |
| REQ-005 | Derived: the helper is no longer shared | `tools/_workitem_plan_order.py` | Phase 4 | AC-05 | Validation plan: consistency | Derived from confirmed evidence |
| REQ-006 | Constraints | `tools/manage_workitem_stage.py` | Phase 2 | AC-06 | Tests: regression | Explicit in issue |
| REQ-006 | Constraints | `tests/tools/test_manage_workitem_stage.py` | Phase 3 | AC-06 | Tests: regression | Explicit in issue |
| REQ-006 | Constraints | `tests/tools/test_manage_workitem_stage_new.py` | Phase 3 | AC-06 | Tests: regression | Explicit in issue |
| REQ-007 | Testing Expectations | `rules/tool-gates.md` | Phase 4 | AC-07 | Tests: live tree | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-101508 -->
