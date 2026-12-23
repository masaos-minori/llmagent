## Goal
- Modify: remove the flag, `_bg_pause_state`, `bg_pause_state`, `check_pause_state` and the pause mentions in docstrings and comments.

## Scope
**Release unit**: change
- One target file: `scripts/agent/bg_task_monitor.py`, with its companion tests.

## Assumptions
- BgTaskMonitor._pause_on_critical_failure, on_task_done, notify_bg_failure_threshold (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/bg_task_monitor.py`
### Procedure
- Modify: remove the flag, `_bg_pause_state`, `bg_pause_state`, `check_pause_state` and the pause mentions in docstrings and comments.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The pause flag, pause state and blocked-turn handling no longer exist.
- `REQ-003`: Failure counting and user notification behave as before.

### Companion test files
- `tests/agent/test_orchestrator_bg_failure_threshold.py`
  - Procedure: Modify: remove `TestPauseResumePath` and the typed pause-state test, and reword the module docstring.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg pause_on_critical scripts tests docs` and `rg bg_pause scripts tests docs` find nothing.
- The background-failure notification and counter tests pass.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-011055 | 20261224-011055 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-011055 | 20261224-011055 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-011055 | 20261224-011055 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/done/20261223-234524_repl001_remove-unused-turn-pause.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001112_repl001_remove-unused-turn-pause.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003341
- **Related target files**: `scripts/agent/bg_task_monitor.py`, `tests/agent/test_orchestrator_bg_failure_threshold.py`
