## Goal
Delete the DTO (REQ-001).

## Scope
**Release unit**: remove-reload-request

## Assumptions
- The Plan evidence still matches the source.

## Design decisions
- Delete or simplify only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`scripts/agent/services/models.py`
### Procedure
Delete `ConfigReloadRequest` and the `shared.config_field_types` and `ConfigReloadValidationError` imports.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/services/test_config_reload_transaction.py`
  - Procedure: Delete `TestConfigReloadRequestShape` and its import.
  - Validation: Remaining tests pass.
- `tests/agent/services/test_config_pending_state.py`
  - Procedure: Delete the request construction test and its import.
  - Validation: Remaining tests pass.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run mypy scripts/agent/services/models.py`.

## Completion criteria
Class gone.

## Out of Scope
Candidate, prepare, and commit phases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-171814 | 20261225-171814 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-171814 | 20261225-171814 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`; AC-1
- **Source issue**: issues/20261225-164425_reloadreq001_remove-test-only-reload.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-171517_reloadreq001_remove-test-only-reload.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-171523
- **Related target files**: `scripts/agent/services/models.py`, `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py`
