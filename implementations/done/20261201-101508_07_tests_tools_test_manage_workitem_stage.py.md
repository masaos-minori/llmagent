## Goal
Remove the stage tool's tests of the removed `list` and `show` commands and redirect the table-parser imports (`REQ-004`: tests of removed commands are gone, tests of the remaining subcommands pass unchanged; `REQ-006`: remaining behavior unchanged).

## Scope
**Release unit**: stage-read-removal

- In scope: the block of `tests/tools/test_manage_workitem_stage.py` that starts at the comment `# --- list --plan --order (flowimp003, REQ-004)` and ends with `test_show_prints_release_unit_only_for_a_member`, and the imports.
- Out of scope: every other test of the module.
- Their behavior is covered by the viewer tests added with wkitem002 (`tests/tools/test_view_workitem.py`: `order`, `--by-unit`, the `Release unit:` line, the status filter).

## Assumptions
- The block holds exactly these items, and the fixtures `_ORDER_PLAN`, `_order_plan_text`, `_order_procedure_text`, `_order_fixture`, and `_unit_procedure` are used nowhere outside the block (checked with `ast` and `rg` in Step 3a):
  - tests: `test_list_order_groups_procedures_by_plan_phase`, `test_list_order_warns_for_procedure_no_step_cites`, `test_list_order_sorts_by_seq_within_a_phase`, `test_list_order_plan_without_procedures`, `test_list_order_archived_plan_path_selects_same_procedures`, `test_list_order_marks_gated_procedure`, `test_list_order_flag_errors`, `test_list_without_order_output_is_unchanged`, `test_list_groups_members_of_one_release_unit`, `test_list_same_unit_name_under_two_plans_makes_two_groups`, `test_list_without_units_prints_the_ungrouped_format`, `test_show_prints_release_unit_only_for_a_member`;
  - helpers: the five names above.
- The module imports `cmd_list`, `cmd_show`, `parse_execution_status_rows`, and `parse_execution_status_table` from `tools.manage_workitem_stage`; after seq 04 the stage tool no longer exports `cmd_list`, `cmd_show`, or `parse_execution_status_table`, so `parse_execution_status_table` (used by later tests of the module) is imported from `tools._workitem_status_table` instead; `parse_execution_status_rows` stays imported from the stage tool, which still exports it.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Delete, do not skip or xfail (`python-test-and-fix`: a removed command's tests are deleted with the command, not turned green by a marker).

## Alternatives considered
N/A: removal specified by the Plan.

## Implementation
### Target file
`tests/tools/test_manage_workitem_stage.py`

### Procedure
1. Delete the block named under Scope, including its comment header.
2. Remove `cmd_list` and `cmd_show` from the import list; import `parse_execution_status_table` from `tools._workitem_status_table`.
3. Run `uv run ruff check tests/tools/test_manage_workitem_stage.py --fix` and remove any other import the deleted block alone used.

### Method
- Keep exactly two blank lines between the remaining top-level definitions.

### Details
- Do not touch the lock-retry, close, set-status, set-step-status, or detect-stale tests.

## Compatibility considerations
N/A: test-only change; the removed tests exercised removed behavior.

## Security considerations
N/A: test file.

## Rollback considerations
Revert the commit, together with seq 04 to seq 06 and seq 08 (the same unit).

## Validation plan
- `uv run ruff format tests/tools/test_manage_workitem_stage.py`, `uv run ruff check tests/tools/test_manage_workitem_stage.py`.
- `uv run pytest tests/tools/test_manage_workitem_stage.py -v`; confirm at least one test is collected and none that remains is skipped by this change.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- None of the twelve tests or five helpers remains, and no import of a removed name remains.
- The remaining tests of the module pass unchanged.

## Out of Scope
- `tests/tools/test_manage_workitem_stage_new.py` (seq 08) and the viewer tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-112643 | 20261201-112643 | Files: tests/tools/test_manage_workitem_stage.py 12 tests and 5 helpers removed (55 -> 43 tests); parse_execution_status_table imported from tools._workitem_status_table |
| 2 | Run the remaining tests of the module and the taxonomy gate per Validation plan | Completed | 20261201-112643 | 20261201-112643 | Remaining tests pass (43 collected), taxonomy gate: no findings |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-112643 | 20261201-112643 | ruff pass. End-of-batch full suite (Unit B and seq 09, 10 together): 17077 passed (19 fewer than before = the removed tests), 4 skipped, 2 failed (tests/mcp_servers/git test_check_repo_path_equivalence, tests/eventbus test_health_ok 503); both directories pass whole in isolation (661 passed), none import a file this change edited; classified unrelated load-dependent failures (run 724 s), recorded and continued; diff-cover N/A (no scripts/ change) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (tests of removed commands gone), `REQ-006` (remaining behavior unchanged)
- **Source issue**: issues/20261201-090710_wkitem003_retire-stage-list-show.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-100952_wkitem003_retire-stage-list-show.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-101508
- **Related target files**: `tests/tools/test_manage_workitem_stage.py`
