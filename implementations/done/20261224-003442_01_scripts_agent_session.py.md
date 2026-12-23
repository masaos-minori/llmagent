## Goal
- Modify: remove `replace_messages`, `clear_degraded`, `strict_mode`, both skipped-count properties and the docstring references to them.

## Scope
**Release unit**: change
- One target file: `scripts/agent/session.py`, with its companion tests.

## Assumptions
- context.py constructs AgentSession(db_config=...) only (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/session.py`
### Procedure
- Modify: remove `replace_messages`, `clear_degraded`, `strict_mode`, both skipped-count properties and the docstring references to them.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `AgentSession.replace_messages` and `clear_degraded` are removed; the repository `replace_messages` stays.
- `REQ-002`: `strict_mode`, `roles_source` and the skipped-row counters are removed from the session and the repository.

### Companion test files
- `tests/agent/test_agent_session.py`
  - Procedure: Modify: delete the `clear_degraded` and `TestReplaceMessages` tests and assert skip warnings instead of counters.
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
- `rg -e 'clear_degraded' -e 'session\.replace_messages' scripts tests` finds nothing and repository-level compression tests pass.
- `rg -e 'strict_mode' -e 'roles_source' -e 'skipped_no_session' -e 'skipped_invalid_role' scripts/agent/session.py scripts/agent/session_message_repo.py tests/agent` finds nothing that refers to the session or message repository.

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
- **Source issue**: issues/done/20261223-234642_session001_remove-unused-session-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001139_session001_remove-unused-session-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003442
- **Related target files**: `scripts/agent/session.py`, `tests/agent/test_agent_session.py`
