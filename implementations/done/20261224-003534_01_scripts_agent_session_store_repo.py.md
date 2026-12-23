## Goal
- Modify: rename the storage constant to `SESSION_TITLE_MAX_CHARS` (new) and update the docstrings.

## Scope
**Release unit**: change
- One target file: `scripts/agent/session_store_repo.py`, with its companion tests.

## Assumptions
- set_title truncates with it (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/session_store_repo.py`
### Procedure
- Modify: rename the storage constant to `SESSION_TITLE_MAX_CHARS` (new) and update the docstrings.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: One constant, `SESSION_TITLE_MAX_CHARS` (new) in `session_store_repo.py`, expresses the title limit.
- `REQ-003`: Stored and fallback titles keep their current lengths.

### Companion test files
- `tests/agent/test_session_store_repo.py`
  - Procedure: Modify: import and use the renamed constant.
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
- The storage truncation and fallback ellipsis tests pass.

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/done/20261223-234645_session004_unify-session-title-limit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001158_session004_unify-session-title-limit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003534
- **Related target files**: `scripts/agent/session_store_repo.py`, `tests/agent/test_session_store_repo.py`
