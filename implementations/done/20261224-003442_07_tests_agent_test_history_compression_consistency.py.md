## Goal
- Modify: route the stand-in boundary and the round-trip test through `replace_session_messages`.

## Scope
**Release unit**: change
- One target file: `tests/agent/test_history_compression_consistency.py`.

## Assumptions
- _Boundary.replace_messages and the restore round-trip test (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`tests/agent/test_history_compression_consistency.py`
### Procedure
- Modify: route the stand-in boundary and the round-trip test through `replace_session_messages`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `AgentSession.replace_messages` and `clear_degraded` are removed; the repository `replace_messages` stays.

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
- **Source issue**: issues/done/20261223-234642_session001_remove-unused-session-members.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-001139_session001_remove-unused-session-members.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-003442
- **Related target files**: `tests/agent/test_history_compression_consistency.py`
