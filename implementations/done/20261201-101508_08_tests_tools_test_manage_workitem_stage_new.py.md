## Goal
Remove `TestList` and `TestShow` from the second stage-tool test module and redirect its table-parser imports (`REQ-004`: tests of removed commands are gone, remaining tests unchanged; `REQ-006`: remaining behavior unchanged).

## Scope
**Release unit**: stage-read-removal

- In scope: `class TestList` (`test_list_all_statuses`, `test_list_filter_by_status`, `test_list_filter_by_kind`, `test_list_no_items`), `class TestShow` (`test_show_displays_table`, `test_show_missing_file_refuses`, `test_show_no_table_refuses`), and the imports.
- Out of scope: every other test class, including `TestDetectStale` and the set-status tests.

## Assumptions
- The module-level fixtures the two classes use (`EXECUTION_STATUS_COMPLETED`, `EXECUTION_STATUS_MULTI_ROW`, `EXECUTION_STATUS_NO_TABLE`, `EXECUTION_STATUS_PENDING`, `_make_temp_workitem`) are all used by other tests too, so they stay (checked in Step 3a with `ast` and `rg`).
- The module imports `cmd_list`, `cmd_show`, `EXECUTION_STATUS_HEADING`, and `parse_execution_status_table` from `tools.manage_workitem_stage`; after seq 04 the stage tool exports `EXECUTION_STATUS_HEADING` still but no longer `cmd_list`, `cmd_show`, or `parse_execution_status_table`, so `parse_execution_status_table`, which the remaining tests use, is imported from `tools._workitem_status_table`. `EXECUTION_STATUS_HEADING` is used only by `TestShow`, so its import is removed.
- Coverage of the removed behavior: the viewer tests added with wkitem002 (`tests/tools/test_view_workitem.py`).
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Delete the classes, do not skip them.

## Alternatives considered
N/A: removal specified by the Plan.

## Implementation
### Target file
`tests/tools/test_manage_workitem_stage_new.py`

### Procedure
1. Delete `class TestList` and `class TestShow` together with the `# list` and `# show` section comment banners directly above them.
2. Remove `cmd_list` and `cmd_show` from the import list; import `parse_execution_status_table` from `tools._workitem_status_table`, and drop the `EXECUTION_STATUS_HEADING` import (only `TestShow` used it).
3. Run `uv run ruff check tests/tools/test_manage_workitem_stage_new.py --fix` and remove any other import the deleted classes alone used.

### Method
- Keep two blank lines between the remaining top-level definitions.

### Details
- Do not edit the surrounding classes.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: test file.

## Rollback considerations
Revert the commit, together with seq 04 to seq 07 (the same unit).

## Validation plan
- `uv run ruff format tests/tools/test_manage_workitem_stage_new.py`, `uv run ruff check tests/tools/test_manage_workitem_stage_new.py`.
- `uv run pytest tests/tools/test_manage_workitem_stage_new.py -v`; at least one test collected.
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- Neither class remains and no import of a removed name remains.
- The remaining tests of the module pass unchanged.

## Out of Scope
- `tests/tools/test_manage_workitem_stage.py` (seq 07) and the viewer tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261201-112643 | 20261201-112643 | Files: tests/tools/test_manage_workitem_stage_new.py TestList and TestShow removed (31 -> 24 tests); TestSetStatusWithNotes onward restored after an over-cut and verified by diff |
| 2 | Run the remaining tests of the module and the taxonomy gate per Validation plan | Completed | 20261201-112643 | 20261201-112643 | Remaining tests pass (24 collected), taxonomy gate: no findings |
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
- **Related target files**: `tests/tools/test_manage_workitem_stage_new.py`
