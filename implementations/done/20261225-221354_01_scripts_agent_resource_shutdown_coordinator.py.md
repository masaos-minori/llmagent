## Goal
Modify `_step_checkpoint` and `_step_backup`; add `_run_wal_step` (new).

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
`scripts/agent/resource_shutdown_coordinator.py`
### Procedure
Modify `_step_checkpoint` and `_step_backup`; add `_run_wal_step` (new).
### Method
Direct edit.
### Details
REQ-001: `_run_wal_step` (new) takes the gate step, display word, label prefix, window and the bound worker method; it calls the worker inside `authorize`, as today. The value is `None` only when the worker did not return.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no control is removed or weakened.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_repl.py tests/agent/test_repl_shutdown_machine.py -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- Step order, deadlines, `_WORKER_REPORT_GRACE_S`, `WalCheckpointManager`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-222041 | 20261225-222041 | implemented and validated |
| 2 | Run the validation | Completed | 20261225-222041 | 20261225-222041 | implemented and validated |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-210328_shutwal001_merge-shutdown-wal-steps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-221303_shutwal001_merge-shutdown-wal-steps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-221354
- **Related target files**: `scripts/agent/resource_shutdown_coordinator.py`
