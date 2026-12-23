## Goal
- Modify: remove `pause_on_critical_failure`, the pause check in `handle_turn`, `_on_pause_blocked`, the unread attributes and the `OutputTag` import.

## Scope
**Release unit**: change
- One target file: `scripts/agent/orchestrator.py`, with its companion tests.

## Assumptions
- rg pause_on_critical hits only orchestrator.py and bg_task_monitor.py (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/orchestrator.py`
### Procedure
- Modify: remove `pause_on_critical_failure`, the pause check in `handle_turn`, `_on_pause_blocked`, the unread attributes and the `OutputTag` import.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The pause flag, pause state and blocked-turn handling no longer exist.
- `REQ-002`: The unread orchestrator attributes and the orphaned `OutputTag.WORKFLOW` member are removed.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: Modify: drop the `pause_on_critical_failure` helper parameter, the two pause-state tests and `TestHandleTurnPauseGuard`.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/integration/test_orchestrator_integration.py`
  - Procedure: Modify: drop the `pause_on_critical_failure` parameter of `_make_orchestrator`.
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
- `rg 'OutputTag.WORKFLOW' scripts tests` and `rg -e 'self._tracer' -e 'self._on_first_turn' scripts/agent/orchestrator.py` find nothing.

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-234524_repl001_remove-unused-turn-pause.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001112_repl001_remove-unused-turn-pause.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003341
- **Related target files**: `scripts/agent/orchestrator.py`, `tests/agent/test_orchestrator.py`, `tests/integration/test_orchestrator_integration.py`
