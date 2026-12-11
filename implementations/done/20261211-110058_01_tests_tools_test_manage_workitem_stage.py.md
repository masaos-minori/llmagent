## Goal
Pin the `close-plan` gate with fixtures that fail before the tool change: `REQ-001` (refusal with the placeholder row and a generated procedure), `REQ-002` (moves with recorded rows or with no procedure), `REQ-004` (`close-issue` and `close-implementation` unchanged).

## Scope
**Release unit**: close-plan-gate

## Assumptions
- The module's `temp_git_repo` fixture builds `plans/`, `plans/done/`, `implementations/`, and `implementations/done/` in a throwaway repository, so the gate can find procedures by Source plan.
- A procedure counts when its `Source plan` bullet names the Plan's base name (`find_procedures` rule); the fixtures write that bullet.
- The new tests fail before seq 04 and pass after it; seq 01 to 04 form one release unit.

## Design decisions
- Reuse `build_parser().parse_args([...])` and `cmd_close_plan(args)` as the existing `close-issue` fixtures do (`test_close_issue_blocked_by_non_frozen_plan`).
- One helper writes a Plan with a `### Work Items Created` table (placeholder or recorded row) and one procedure that names it.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tests/tools/test_manage_workitem_stage.py`

### Procedure
1. Add a module helper that writes `plans/<name>.md` with the Work Items Created table in the requested state, and `implementations/<name>.md` whose `Source plan` names the Plan.
2. Add the tests below after the existing `close_plan` (new) tests.
3. Run the module against the unchanged tool and confirm the refusal tests fail.

### Method
- Refusal: placeholder row plus one procedure; `cmd_close_plan` returns 1, the Plan still exists in `plans/`, stderr names `append_plan_work_items.py`.
- Recorded rows plus one procedure: returns 0 and the Plan is in `plans/done/`.
- Placeholder row and no procedure: returns 0.
- Override: placeholder row plus a procedure with `--force --reason`: returns 0 and the OK message mentions the reason; `--force` alone returns 1 with `--force requires --reason`.
- Regression: one existing-style `close-issue` and `close-implementation` call still behaves as before (reuse the existing tests; no change).

### Details
- New test names: `test_close_plan_refused_with_placeholder_row_and_procedure` (new), `test_close_plan_allowed_with_recorded_rows` (new), `test_close_plan_allowed_without_procedures` (new), `test_close_plan_force_with_reason_overrides` (new), `test_close_plan_force_requires_reason` (new).
- The helper is `_write_plan_with_procedure` (new).
- Do not touch existing tests.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_manage_workitem_stage.py -q`; the new fixtures fail before the matching change and pass after it; `uv run ruff format` and `uv run ruff check` on the file.

## Completion criteria
- Five new tests exist; the refusal, override, and `--force` without reason tests fail on the unchanged tool and pass after seq 04; the others pass both ways (`REQ-001`, `REQ-002`, `REQ-004`).

## Out of Scope
- Editing any tool; changing existing tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and the five `close-plan` tests | Completed | 20261211-113801 | 20261211-113801 | Files: tests/tools/test_manage_workitem_stage.py Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 2 | Run the module against the unchanged tool and confirm the refusal tests fail | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |
| 3 | Run ruff format and ruff check on the file | Completed | 20261211-113801 | 20261211-113801 | Validated 2026-12-11; full suite: 1 failure unrelated to this change (testfail001, an audit_store test that depends on the host store) |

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
- **Related target files**: `tests/tools/test_manage_workitem_stage.py`
