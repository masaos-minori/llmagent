## Goal
Make `cmd_close_plan` refuse to archive a Plan whose procedures are not recorded: `REQ-001` (refusal and override), `REQ-002` (no change for recorded rows or no procedure), `REQ-004` (other subcommands unchanged).

## Scope
**Release unit**: close-plan-gate

## Assumptions
- `_find_plan_dir(path)` returns the `plans/` directory of a path, so the repository root is its parent (lines 296-302).
- `finalize_procedures.find_procedures(plan, root, include_done)` lists procedures whose `Source plan` base name equals the Plan's; `finalize_procedures` does not import this module, so the import adds no cycle (checked in Step 3a).
- Depends on seq 02 (flags) and seq 03 (predicate); the new code reads `args.force` and `args.reason`.

## Design decisions
- Mirror `cmd_close_issue`: check `--force` requires `--reason`, compute the blocking condition, refuse unless forced, report the forced reason in the OK message.
- The helper `_unrecorded_procedures` (new) returns the list of procedure paths when the Plan's Work Items Created table holds only the placeholder row, else an empty list; a missing table or malformed table gives an empty list.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/manage_workitem_stage.py`

### Procedure
1. Import `only_placeholder_rows` from `tools._workitem_items_table` and `find_procedures` from `tools.finalize_procedures`.
2. Add `_unrecorded_procedures(plan: Path) -> list[Path]`: root is `_find_plan_dir(plan).parent`; read the text; if `only_placeholder_rows(text)` is false return an empty list; otherwise return `find_procedures(plan.resolve(), root, True)`; catch `WorkItemsError` and return an empty list.
3. In `cmd_close_plan`: first the `--force requires --reason` error; then, when the source is a file, compute the list; if it is non-empty and `--force` is not set, print `ERROR: blocked by unrecorded procedures: <names>. Run tools/append_plan_work_items.py first.` to stderr and return 1; then call `move_to_done` as before, passing an extra note `forced past unrecorded procedures; reason: <reason>` to `_report_move_result` when forced past a non-empty list.
4. Update the module docstring paragraph that lists the extra refusals so it includes `close-plan`.

### Method
- Keep the function bodies short; no new subprocess.

### Details
- New symbol: `_unrecorded_procedures` (new). Existing names used: `cmd_close_plan`, `move_to_done`, `_report_move_result`, `_find_plan_dir`.
- Size 21198 bytes before; measure after.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_manage_workitem_stage.py tests/tools/test_manage_workitem_stage_new.py -q`; the seq 01 tests pass; mutation check: remove the refusal and confirm the refusal test fails; `uv run ruff format`, `uv run ruff check`, `uv run mypy tools/manage_workitem_stage.py`, `uv run bandit tools/manage_workitem_stage.py`; size gate.

## Completion criteria
- `close-plan` refuses with exit 1 for the placeholder row plus a procedure, moves otherwise, honors `--force --reason`, and the existing stage tests pass (`REQ-001`, `REQ-002`, `REQ-004`).

## Out of Scope
- `close-issue`, `close-implementation`, and writing the rows from `close-plan`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the imports and `_unrecorded_procedures` (new) | Completed | 20261211-113801 | 20261211-113801 | Files: tools/manage_workitem_stage.py Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Gate `cmd_close_plan` and update the docstring | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 3 | Run the stage tests and the mutation check | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 4 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/20261211-104218_toolwf001_close-plan-work-items.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105248_toolwf001_close-plan-work-items.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-110058
- **Related target files**: `tools/manage_workitem_stage.py`
