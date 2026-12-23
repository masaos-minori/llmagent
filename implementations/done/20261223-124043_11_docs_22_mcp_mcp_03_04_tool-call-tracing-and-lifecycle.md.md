## Goal
- Modify the "Process Ownership" note to drop the handle from the record members and name the manager as its owner.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`.

## Assumptions
- The overlap with the rotation Plan on the launcher, manager, document, and lifecycle test is sequential, not contradictory.

## Design decisions
- Path B: more than three files.
- Option chosen: the dict stays owner. The alternative (record owns after a launcher-local pre-record window) moves closing into several paths for no gain.
- Consumer scan (`rg`): no reader of `record.stderr_log` or `record.confirmed` in `scripts/` or `tests/`; six test modules construct the record (the Issue names five; `test_startup_mcp_lifecycle.py` is the sixth).
- Predictable fallout check: files shrink; the generated `agent_api` entry keeps its summary.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
### Procedure
- Update both paragraphs (`REQ-005`; `docs/23_agent/agent_02_runtime-architecture.md`, `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`).
### Method
- It lists the stderr-log handle as a record member.
### Details
- It lists the stderr-log handle as a record member.
- `REQ-005`: The two documents no longer say the record holds the handle or the log path.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (`REQ-001`, `REQ-005`): Both documents name the manager as the owner; documentation gates pass.

## Out of Scope
- Stderr rotation; `TerminationOutcome.confirmed`; `ProcessInfoSnapshot.stderr_log`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261223-002426_startref006_process-record-duplicate-tracking.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013601_startref006_process-record-duplicate-tracking.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124043
- **Related target files**: `docs/22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md`
