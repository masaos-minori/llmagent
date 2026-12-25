## Goal
The session DDL declares the messages index (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the index and its test module.
- Out of scope: other tables.

## Assumptions
- The Plan is Frozen; the maintainer approved the ADR-020 DD-09 exception on 2026-12-25.

## Design decisions
- Declare the index after the `messages` table.

## Alternatives considered
N/A: decided in the Plan's Assumptions (D-1 to D-4).

## Implementation
### Target file
`scripts/db/schema_sql.py`
### Procedure
1. Add the index.
### Method
`CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, message_id);`
### Details
No column change.

### Companion test files
- `tests/db/test_session_messages_index.py`
  - Procedure: query plans, old-shape refusal, upgrade without data loss.
  - Validation: `uv run pytest tests/db/test_session_messages_index.py -q`

## Compatibility considerations
The session fingerprint moves; an existing file needs the one operator statement of D-1.

## Security considerations
N/A: no security surface.

## Rollback considerations
N/A: revert the commit; `DROP INDEX idx_messages_session` on an upgraded file.

## Validation plan
`uv run pytest tests/db -q`.

## Completion criteria
- AC-1, AC-2.

## Out of Scope
Query rewrites.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-121730 | 20261225-121730 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-121730 | 20261225-121730 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-121730 | 20261225-121730 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-121730 | 20261225-121730 |  |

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
- **Source issue**: issues/20261224-211810_sess005_messages-session-index.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-092826_sess005_messages-session-index.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-120401
- **Related target files**: `scripts/db/schema_sql.py`, `tests/db/test_session_messages_index.py`
