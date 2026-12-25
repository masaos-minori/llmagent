## Goal
Name the authorizer action codes with `sqlite3` constants in both audit authorizers, with identical decisions.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: key `MAINTENANCE_GRANTS` and `PASSTHROUGH_CODES` by `sqlite3` constants.

## Assumptions
N/A: none

## Design decisions
- Replace the numbers with `sqlite3.SQLITE_*`. Runtime: keep the deny set (codes 1-16 and 26), then the transaction-verb table rule, then `UPDATE`/`TRANSACTION` limited to `audit_stream_heads`, `INSERT` on two tables, and `SELECT`/`READ`/FUNCTION/`PRAGMA`. Maintenance: key the grant map and pass-through set by the same constants and drop the `AUTH_*` names.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/audit_store/maintenance_store.py`
### Procedure
Modify: key `MAINTENANCE_GRANTS` and `PASSTHROUGH_CODES` by `sqlite3` constants.
### Method
Edit in place; no behavior change.
### Details
Replace the numbers with `sqlite3.SQLITE_*`. Runtime: keep the deny set (codes 1-16 and 26), then the transaction-verb table rule, then `UPDATE`/`TRANSACTION` limited to `audit_stream_heads`, `INSERT` on two tables, and `SELECT`/`READ`/FUNCTION/`PRAGMA`. Maintenance: key the grant map and pass-through set by the same constants and drop the `AUTH_*` names.

### Companion test files
- `tests/audit_store/test_maintenance_store.py`
  - Procedure: Modify: add the decision-table test and replace the constant tests.
  - Validation: `uv run pytest tests/audit_store/test_maintenance_store.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
The decision table covers codes 0-33 against every table argument and is run against the old code first.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/audit_store -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
Both modules name actions only through `sqlite3.SQLITE_*`. A decision-table test written against the old code passes unchanged.

## Out of Scope
Schema, grants, pragmas, connection lifecycle, and any stricter decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-192132 | 20261225-192132 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-192132 | 20261225-192132 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-192132 | 20261225-192132 | Implemented and verified |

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
- **Source issue**: issues/20261225-165432_auditauthz001_name-the-audit-store.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-191911_auditauthz001_name-the-audit-store.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-191918
- **Related target files**: `scripts/audit_store/maintenance_store.py`, `tests/audit_store/test_maintenance_store.py`
