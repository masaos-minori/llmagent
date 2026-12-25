## Goal
Modify `open_log`; delete `clear`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- See the Plan Design section.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/agent/http_lifecycle_stderr_log_manager.py`
### Procedure
Modify `open_log`; delete `clear`.
### Method
Direct edit.
### Details
REQ-001, REQ-002: Every `wait_exited` behavior already has a `terminate_with_timeout` test: resolved group (`test_killpg_targets_resolved_group_when_pid_differs`), deadline (`test_clamped_window_still_sends_sigterm_and_sigkill`), interrupt (`test_requested_interrupt_ends_the_waits_and_still_kills`), exited unreaped child (`test_child_exiting_on_sigterm_is_detected_promptly`). The tests are deleted, not moved. The launcher keeps storing the handle in `stderr_files`.

### Companion test files
- `tests/agent/test_http_lifecycle_stderr_log_manager.py`
  - Procedure: update the cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_stderr_log_manager.py -q`
- `tests/agent/test_lifecycle.py`
  - Procedure: update the cases for REQ-001, REQ-002.
  - Validation: `uv run pytest tests/agent/test_lifecycle.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent -n logical -q`

## Completion criteria
- REQ-001, REQ-002 holds and the validation passes.

## Out of Scope
- The record registry, the SIGINT guard, startup failure handling.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-222709 | 20261225-222709 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-222709 | 20261225-222709 | implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-210328_lcsurf001_remove-unused-lifecycle-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221322_lcsurf001_remove-unused-lifecycle-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221407
- **Related target files**: `scripts/agent/http_lifecycle_stderr_log_manager.py`, `tests/agent/test_http_lifecycle_stderr_log_manager.py`, `tests/agent/test_lifecycle.py`
