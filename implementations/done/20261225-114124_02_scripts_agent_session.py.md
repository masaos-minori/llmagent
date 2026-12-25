## Goal
The session facade exposes the title-needed read and the conditional generated-title write (REQ-002, REQ-004).

## Scope
**Release unit**: conditional-title

## Assumptions
- The repository methods of procedure 01 exist.

## Design decisions
- Same target check and pending-flag handling as `set_title`.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/session.py`
### Procedure
1. Add both methods after `set_title`.
### Method
`needs_title(session_id) -> bool` (new) delegates to the store; `set_generated_title(title, *, target) -> bool` (new) refuses a stale target, clears the pending flag and returns the store result.
### Details
`target` is required for the generated write.

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run mypy scripts`.

## Completion criteria
- Both methods are covered by the preservation tests.

## Out of Scope
Callers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114900 | 20261225-114900 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114900 | 20261225-114900 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114900 | 20261225-114900 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114900 | 20261225-114900 |  |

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
- **Requirement ID**: REQ-002, REQ-004
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091909_sess002_session-title-overwrite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-114124
- **Related target files**: `scripts/agent/session.py`
