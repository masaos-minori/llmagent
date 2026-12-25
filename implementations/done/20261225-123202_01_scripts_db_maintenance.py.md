## Goal
Modify `_delete_sessions_by_age` and `_delete_sessions_beyond_limit` (and the `RetentionConfig` docstring) to use last activity.

## Scope
**Release unit**: activity-rule

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/db/maintenance.py`
### Procedure
1. Modify `_delete_sessions_by_age` and `_delete_sessions_beyond_limit` (and the `RetentionConfig` docstring) to use last activity.
### Method
Both rules use `sessions.created_at` and count empty sessions.
### Details
- `REQ-001`: the age rule MUST compare the newest `messages.created_at` of a session, falling back to `sessions.created_at` when it has no message.
- `REQ-002`: the count rule MUST rank and delete only sessions that have at least one message, newest activity first, equal activity deleting the lowest `session_id` first.
- `REQ-003`: the active-session exemption and the single-transaction behaviour MUST be unchanged.

### Companion test files
- `tests/db/test_db_maintenance.py`
  - Procedure: Modify: give ranked fixture sessions messages and add activity and empty-session cases.
  - Validation: `uv run pytest tests/db/test_db_maintenance.py -q`
- `tests/agent/services/test_db_maintenance_service.py`
  - Procedure: Modify: give the sessions of the max-sessions override case messages.
  - Validation: `uv run pytest tests/agent/services/test_db_maintenance_service.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/db/test_db_maintenance.py tests/agent/services/test_db_maintenance_service.py -q`.

## Completion criteria
- `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124352 | 20261225-124352 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124352 | 20261225-124352 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124352 | 20261225-124352 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124352 | 20261225-124352 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261224-211811_sess006_session-purge-activity-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-093230_sess006_session-purge-activity-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123202
- **Related target files**: `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`, `tests/agent/services/test_db_maintenance_service.py`
