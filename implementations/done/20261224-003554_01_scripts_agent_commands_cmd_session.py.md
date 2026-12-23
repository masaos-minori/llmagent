## Goal
- Modify: catch `SessionNoMessagesError` in `_load_session` and report it with `write_no_data`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/commands/cmd_session.py`, with its companion tests.

## Assumptions
- restore_session raises it; no handler in scripts (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/commands/cmd_session.py`
### Procedure
- Modify: catch `SessionNoMessagesError` in `_load_session` and report it with `write_no_data`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: Loading an empty session prints the specific message and keeps the current session.

### Companion test files
- `tests/agent/commands/test_agent_cmd_session.py`
  - Procedure: Modify: add a test for the empty-session load message.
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
- A test with the transition service raising `SessionNoMessagesError` sees its text reported as no data and no `[error]` line.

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
- **Source issue**: issues/done/20261223-234646_session005_report-empty-session-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001205_session005_report-empty-session-load.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003554
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`
