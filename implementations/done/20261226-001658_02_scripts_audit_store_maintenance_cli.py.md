## Goal
Modify `run_command` and `main`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/audit_store/maintenance_cli.py`.

## Assumptions
- None beyond the Plan.

## Design decisions
- CLI wait = `request_timeout_seconds` + 5 s; exit code 2 for unknown outcomes.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/audit_store/maintenance_cli.py`
### Procedure
Derive the timeout; add MaintenanceOutcomeUnknownError; print append_unknown as unknown.
### Method
Direct edit.
### Details
REQ-002: The CLI waits longer than the configured server timeout and reports a lost or unknown reply as outcome unknown, distinct from a connect failure.

### Companion test files
- `tests/audit_store/test_maintenance_cli.py`
  - Procedure: Cover the wait, both messages, and the new exit code.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_cli.py -q`

## Compatibility considerations
CLI: a lost reply now prints `outcome unknown` instead of `cannot be reached`.

## Security considerations
No control is relaxed; a false refusal is replaced by an unknown outcome.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store -q`

## Completion criteria
- The requirements hold and the validation passes.

## Out of Scope
- Background job tracking, progress, the append timeout.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261226-001707 | 20261226-001707 | Implemented and validated |
| 2 | Run the validation | Completed | 20261226-001707 | 20261226-001707 | Implemented and validated |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261226-000044_auditmaint001_wait-for-maintenance-results.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-001651_auditmaint001_wait-for-maintenance-results.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001658
- **Related target files**: `scripts/audit_store/maintenance_cli.py`, `tests/audit_store/test_maintenance_cli.py`
