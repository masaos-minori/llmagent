## Goal
- Modify: remove `SESSION_TITLE_DISPLAY_MAX_CHARS`.

## Scope
**Release unit**: change
- One target file: `scripts/agent/session.py`, with its companion tests.

## Assumptions
- session.py module constant (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/session.py`
### Procedure
- Modify: remove `SESSION_TITLE_DISPLAY_MAX_CHARS`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: One constant, `SESSION_TITLE_MAX_CHARS` in `session_store_repo.py`, expresses the title limit.

### Companion test files
- `tests/agent/test_agent_session.py`
  - Procedure: Modify: delete the two-names test and its imports.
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
- `rg -e 'SESSION_TITLE_DISPLAY_MAX_CHARS' -e 'SESSION_TITLE_STORAGE_MAX_CHARS' -e 'SESSION_TITLE_TRUNCATE_AT' scripts tests` finds nothing.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-234645_session004_unify-session-title-limit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001158_session004_unify-session-title-limit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003534
- **Related target files**: `scripts/agent/session.py`, `tests/agent/test_agent_session.py`
