## Goal
Modify: add the position-row prefix, a latest-position read, and exclude position rows in `fetch_messages`, `fetch_messages_after` and `delete_messages_from`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/session_message_repo.py`
### Procedure
1. Modify: add the position-row prefix, a latest-position read, and exclude position rows in `fetch_messages`, `fetch_messages_after` and `delete_messages_from`.
### Method
The repository has no stored position and returns or deletes every row.
### Details
- `REQ-001`: the extraction position of a session MUST be stored in `session.sqlite` and survive a process restart; a session without a stored position defaults to 0.
- `REQ-003`: the position record MUST NOT be read as conversation: it is excluded from `fetch_messages` and `fetch_messages_after`.
- `REQ-004`: turn compensation MUST NOT delete a position record.

### Companion test files
- `tests/agent/test_session_message_repo.py`
  - Procedure: Modify: add the exclusion and compensation cases for position rows.
  - Validation: `uv run pytest tests/agent/test_session_message_repo.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_session_message_repo.py tests/agent/test_memory_position.py -q`.

## Completion criteria
- `REQ-001`, `REQ-003`, `REQ-004` / `AC-1`, `AC-3`, `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124550 | 20261225-124550 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124550 | 20261225-124550 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124550 | 20261225-124550 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124550 | 20261225-124550 |  |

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
- **Requirement ID**: REQ-001, REQ-003, REQ-004
- **Source issue**: issues/20261224-211822_ltm010_memory-extraction-position-persistence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-094242_ltm010_memory-extraction-position-persistence.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123223
- **Related target files**: `scripts/agent/session_message_repo.py`, `tests/agent/test_session_message_repo.py`
