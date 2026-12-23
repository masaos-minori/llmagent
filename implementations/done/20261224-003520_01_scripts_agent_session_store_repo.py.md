## Goal
- Modify: remove the try/except around the pre-flight and insert, drop the unused `sqlite3` import and correct the `create_session` docstring.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/session_store_repo.py`, with its companion tests.

## Assumptions
- create_session except sqlite3.OperationalError branch (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/session_store_repo.py`
### Procedure
- Modify: remove the try/except around the pre-flight and insert, drop the unused `sqlite3` import and correct the `create_session` docstring.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: A missing `sessions` table raises `SchemaMissingError`.
- `REQ-002`: Any `sqlite3.OperationalError` from the insert propagates unchanged.

### Companion test files
- `tests/agent/test_session_store_repo.py`
  - Procedure: Modify: change the vanished-table test to expect the original error and update the module docstring.
  - Validation: the file's tests pass, or the file is gone when deleted.
- `tests/agent/test_agent_session.py`
  - Procedure: Modify: change the after-pre-flight fallback test to expect `OperationalError` and rename the class.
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
- The unseeded-database tests raise `SchemaMissingError`.
- Tests with an injected insert error, including one with error code 1, receive the original `OperationalError`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-013258 | 20261224-013258 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-013258 | 20261224-013258 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-013258 | 20261224-013258 |  |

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
- **Source issue**: issues/done/20261223-234644_session003_narrow-session-schema-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001152_session003_narrow-session-schema-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003520
- **Related target files**: `scripts/agent/session_store_repo.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_agent_session.py`
