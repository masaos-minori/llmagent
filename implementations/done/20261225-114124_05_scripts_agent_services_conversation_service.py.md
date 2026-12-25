## Goal
The placeholder has one definition (REQ-003).

## Scope
**Release unit**: conditional-title

## Assumptions
- The stored text does not change.

## Design decisions
- Import the constant from the store module.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/services/conversation_service.py`
### Procedure
1. Replace the literal.
### Method
Pass the shared constant to `set_title`.
### Details
No behaviour change.

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/services/test_conversation_service.py -q`.

## Completion criteria
- The literal appears once under `scripts/`.

## Out of Scope
Everything else.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114916 | 20261225-114916 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114916 | 20261225-114916 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114916 | 20261225-114916 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114916 | 20261225-114916 |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091909_sess002_session-title-overwrite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-114124
- **Related target files**: `scripts/agent/services/conversation_service.py`
