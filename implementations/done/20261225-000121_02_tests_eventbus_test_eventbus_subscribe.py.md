## Goal
Remove the dead assignment and state the documented behaviour.

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/eventbus/test_eventbus_subscribe.py`.

## Assumptions
N/A: none

## Design decisions
- Behaviour not named in the Plan stays unchanged.

## Alternatives considered
N/A: private helpers or test change only

## Implementation
### Target file
`tests/eventbus/test_eventbus_subscribe.py`

### Procedure
1. Rename the heartbeat test and assert that the connection closes near the idle timeout.
2. Remove patches of the constant if it is no longer read.

### Method
Direct edit.

### Details
N/A: the procedure steps are complete

## Compatibility considerations
N/A: private helpers or test change only

## Security considerations
N/A: private helpers or test change only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run ruff check`, `uv run mypy`, and `uv run pytest` for the module

## Completion criteria
- The procedure steps are applied and the checks pass.

## Out of Scope
- Any other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-002308 | 20261225-002308 | Checks passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-002308 | 20261225-002308 | Checks passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-002308 | 20261225-002308 | Checks passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-002308 | 20261225-002308 | Checks passed |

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
- **Source issue**: issues/20261224-235805_ssecomment001_sse-idle-timeout-dead-code.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-235940_ssecomment001_sse-idle-timeout-dead-code.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-000121
- **Related target files**: `tests/eventbus/test_eventbus_subscribe.py`
