## Goal
Modify `memory_finalized_marker` to return the larger of the in-process and stored positions, and `record_memory_finalized_marker` to append a position row when the marker advances.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/session.py`
### Procedure
1. Modify `memory_finalized_marker` to return the larger of the in-process and stored positions, and `record_memory_finalized_marker` to append a position row when the marker advances.
### Method
The marker lives only in process memory.
### Details
- `REQ-001`: the extraction position of a session MUST be stored in `session.sqlite` and survive a process restart; a session without a stored position defaults to 0.
- `REQ-002`: the change MUST NOT alter the database schema, so existing session databases stay accepted and unchanged in shape.

### Companion test files
- `tests/agent/test_agent_session.py`
  - Procedure: Modify `TestMemoryFinalizedMarker` to start real sessions before recording.
  - Validation: `uv run pytest tests/agent/test_agent_session.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_agent_session.py tests/agent/test_memory_position.py -q`.

## Completion criteria
- `REQ-001`, `REQ-002` / `AC-1`, `AC-2` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124556 | 20261225-124556 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124556 | 20261225-124556 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124556 | 20261225-124556 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124556 | 20261225-124556 |  |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261224-211822_ltm010_memory-extraction-position-persistence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-094242_ltm010_memory-extraction-position-persistence.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123223
- **Related target files**: `scripts/agent/session.py`, `tests/agent/test_agent_session.py`
