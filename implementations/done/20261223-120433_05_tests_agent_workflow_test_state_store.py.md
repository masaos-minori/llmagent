## Goal
- Capture recovery and purge records from the new module's logger.

## Scope
**Release unit**: move and test capture
- One file: `tests/agent/workflow/test_state_store.py`.

## Assumptions
- The move is behavior-neutral: SQL, transaction boundaries, log messages and return values stay.

## Design decisions
- Operations take the `SQLiteHelper`; `StateStore` keeps the operation lock and the public methods.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/workflow/test_state_store.py`
### Procedure
- Change the logger name in the capture calls.
### Method
- String replacement.
### Details
- Use `agent.workflow.recovery_ops`.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py tests/agent/test_session_persister.py` passes.

## Completion criteria
- Tests pass with only logger-name changes.

## Out of Scope
- Recovery and purge rules; `StateStore._scalar_count`; removing public `StateStore` methods.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-003113_wfref006_split-state-store-recovery.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021614_wfref006_split-state-store-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-120433
- **Related target files**: `tests/agent/workflow/test_state_store.py`
