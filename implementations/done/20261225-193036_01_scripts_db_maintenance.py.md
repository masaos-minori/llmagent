## Goal
State each DB retention default once, on `DbMaintenanceConfig`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: reference the field defaults in `from_mapping` and both projections.

## Assumptions
N/A: none

## Design decisions
- `from_mapping` passes `cls.<field>` as each default; the three projection classes take `DbMaintenanceConfig.<field>` as their field defaults.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/db/maintenance.py`
### Procedure
Modify: reference the field defaults in `from_mapping` and both projections.
### Method
Edit in place; no behavior change.
### Details
`from_mapping` passes `cls.<field>` as each default; the three projection classes take `DbMaintenanceConfig.<field>` as their field defaults.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
A test pins every value and is run against the old code first.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/db -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
No repeated literal remains. `tests/db` passes, including a default-equality test.

## Out of Scope
`config/agent.toml`, the projection classes, `SQLiteHelper.checkpoint`'s own default.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-193121 | 20261225-193121 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-193121 | 20261225-193121 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-193121 | 20261225-193121 | Implemented and verified |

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
- **Source issue**: issues/20261225-165433_dbdefault001_state-each-db-retention.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-193029_dbdefault001_state-each-db-retention.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-193036
- **Related target files**: `scripts/db/maintenance.py`
