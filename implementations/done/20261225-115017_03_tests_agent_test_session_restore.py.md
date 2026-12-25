## Goal
A restore from a session database logs no sanitizing warning (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one test case.
- Out of scope: production code.

## Assumptions
- The session database is in memory.

## Design decisions
- Real `AgentSession` and `restore_session`.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`tests/agent/test_session_restore.py`
### Procedure
1. Store clean messages and restore them.
### Method
Assert the restored messages equal the stored ones and no `Sanitizing` record is logged.
### Details
Use the shared fake helper.

## Compatibility considerations
N/A: no signature or schema change.

## Security considerations
The marker is still attached whenever an ephemeral key is present, so the ephemeral-key check is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_session_restore.py -q`.

## Completion criteria
- The case passes with the change and fails without it.

## Out of Scope
Other cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-115725 | 20261225-115725 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-115725 | 20261225-115725 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-115725 | 20261225-115725 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-115725 | 20261225-115725 |  |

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
- **Source issue**: issues/20261224-211812_sess007_restore-source-key-warnings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-092028_sess007_restore-source-key-warnings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-115017
- **Related target files**: `tests/agent/test_session_restore.py`
