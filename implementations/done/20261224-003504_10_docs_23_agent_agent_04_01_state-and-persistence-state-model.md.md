## Goal
- Modify: replace the repository-rebuild sentence with a statement that writes take the current session id.

## Scope
**Release unit**: change
- One target file: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.

## Assumptions
- session_id mutable on restore paragraph (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
### Procedure
- Modify: replace the repository-rebuild sentence with a statement that writes take the current session id.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `AgentSession` constructs exactly one `SessionMessageRepository` for its lifetime and the repository holds no session id.
- `REQ-002`: Every write uses the current session id.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'SessionMessageRepository\(' scripts` shows one construction and `rg 'def _message_repo' scripts` finds nothing.
- Session start and restore tests show rows attributed to the current id.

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/done/20261223-234643_session002_build-one-message-repository.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001145_session002_build-one-message-repository.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003504
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
