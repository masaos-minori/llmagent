## Goal
- Modify: update the message saving rules and the repository-rebuild paragraph to drop counters and strict mode and name `replace_session_messages`.

## Scope
**Release unit**: change
- One target file: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.

## Assumptions
- Message Saving Rules section and the session_id restore paragraph (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
### Procedure
- Modify: update the message saving rules and the repository-rebuild paragraph to drop counters and strict mode and name `replace_session_messages`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `AgentSession.replace_messages` and `clear_degraded` are removed; the repository `replace_messages` stays.
- `REQ-002`: `strict_mode`, `roles_source` and the skipped-row counters are removed from the session and the repository.
- `REQ-003`: A skipped write still logs a warning.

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
- Tests assert the warning for a missing session id and for an invalid role.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-013258 | 20261224-013258 |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261224-013258 | 20261224-013258 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/done/20261223-234642_session001_remove-unused-session-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001139_session001_remove-unused-session-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003442
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
