## Goal
- `close-plan` refuses a direct-route Plan that has an unfinished Execution Status row.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `tools/manage_workitem_stage.py` and its companion tests.
- Out of scope: The checker, the template.

## Assumptions
- `cmd_close_plan` checked only unrecorded procedures before; `parse_execution_status_rows` and `describe_rows` already exist in `tools/_workitem_status_table.py`.
- A finished row is `Completed`, `N/A`, or `Superseded`.
- Record: the user decided on 2026-12-23 to skip the trial (former REQ-005) and to hold the per-file items in an optional `### Direct route details` section; the Plan was amended accordingly. This document was written after the change was applied, so it records what was done and why.

## Design decisions
- New `_unfinished_direct_rows(plan)`; the existing `--force --reason` override is kept for consistency.
- A procedure-route Plan is never gated.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`tools/manage_workitem_stage.py`

### Procedure
Add `_unfinished_direct_rows`, call it in `cmd_close_plan` before the move, and update the docstring.

### Method
Edit the imports (`is_direct`, `SUPERSEDED_STATUS`, `TERMINAL_STATUSES`) and `cmd_close_plan`.

### Details
- Refusal message: `ERROR: direct route Plan has unfinished rows: Step N: ...`, exit 1, nothing moved.

### Companion test files
- `tests/tools/test_manage_workitem_stage.py`
  - Procedure: Add `_route_plan` fixture and close-plan cases: refuse `Pending`, `In Progress`, `Blocked`; accept `Completed`, `Superseded`, `N/A`; ignore an absent or `procedure` route; `--force --reason` passes.
  - Validation: `uv run pytest tests/tools/test_manage_workitem_stage.py`.

## Compatibility considerations
N/A: additive change; a Plan without the route field behaves as before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_manage_workitem_stage.py`: all pass; `mypy`, `ruff`.

## Completion criteria
- `AC-3` (`REQ-003`): `close-plan` refuses an unfinished direct Plan and accepts a finished one and any procedure-route Plan.

## Out of Scope
- The checker, the template.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — | Companion tests listed below |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261222-225611_wfflow001_skip-procedure-small-tasks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231318_wfflow001_skip-procedure-small-tasks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094607
- **Related target files**: `tools/manage_workitem_stage.py`, `tests/tools/test_manage_workitem_stage.py`
