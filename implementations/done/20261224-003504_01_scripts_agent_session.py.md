## Goal
- Modify: construct `_message_repo` in `__init__`, remove the property, setter, class defaults and the construction in `start`, and pass `self.session_id` to `save` and `save_phase_grouped`.

## Scope
**Release unit**: change
- One target file: `scripts/agent/session.py`.

## Assumptions
- AgentSession._message_repo, start (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/session.py`
### Procedure
- Modify: construct `_message_repo` in `__init__`, remove the property, setter, class defaults and the construction in `start`, and pass `self.session_id` to `save` and `save_phase_grouped`.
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
- **Source issue**: issues/done/20261223-234643_session002_build-one-message-repository.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001145_session002_build-one-message-repository.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003504
- **Related target files**: `scripts/agent/session.py`
