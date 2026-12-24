## Goal
- Modify: await the async entry for turn_start and turn_end.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/agent/audit_event_emitter.py`, with its companion tests.

## Assumptions
- `emit_turn_start` and `emit_turn_end` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/agent/audit_event_emitter.py`
### Procedure
- Modify: await the async entry for turn_start and turn_end.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: The turn_start, turn_end, tool_approval, stage_completed, and session-title fallback appends run on the append worker and the loop keeps running meanwhile.

### Companion test files
- `tests/agent/test_orchestrator.py`
  - Procedure: Modify: replace the `audit_stage_completed` mock with an async mock.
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
- The contract test shows each of the five events appended on the `audit-append` worker while another task progresses.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-112536 | 20261224-112536 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-112536 | 20261224-112536 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-112536 | 20261224-112536 |  |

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
- **Source issue**: issues/20261224-104317_audit001_async-audit-append.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-111622_audit001_async-audit-append.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-112107
- **Related target files**: `scripts/agent/audit_event_emitter.py`, `tests/agent/test_orchestrator.py`
