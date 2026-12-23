## Goal
- Modify: delete the listing truncation test.

## Scope
**Release unit**: change
- One target file: `tests/agent/commands/test_agent_cmd_session.py`.

## Assumptions
- test_long_titles_are_truncated_at_the_display_limit (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/agent/commands/test_agent_cmd_session.py`
### Procedure
- Modify: delete the listing truncation test.
### Method
- Direct edit of the file.
### Details
- `REQ-002`: `/session list` prints the stored title without its own truncation.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `_session_list` has no title slicing and no lazy title import.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/done/20261223-234645_session004_unify-session-title-limit.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001158_session004_unify-session-title-limit.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003534
- **Related target files**: `tests/agent/commands/test_agent_cmd_session.py`
