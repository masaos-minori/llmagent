## Goal

Assert that the `tool_exec` audit record carries the structured outcome for an applied call, pinning the writer and bridge path, per `REQ-007` (record in the Agent audit).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Asserts against the event field added in document 08, the writer parameter in document 09, and the bridge in document 10; this row is referenced by documents 08 and 10, so it is a standalone test row.

## Design decisions

- Pins the audit record data, not display text; the outcome is event data per REQ-007.

## Alternatives considered

- N/A: test-only row.

## Compatibility considerations

- N/A: test-only change.

## Security considerations

- N/A: test-only change.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`tests/agent/test_tool_audit.py`

### Procedure
Add assertions that an applied call whose result carries an outcome produces a `tool_exec` audit record with the same value, end to end from `ToolCallResult` through the writer.

### Method
Extend the existing writer fixtures; keep current records without an outcome at the empty default (AC-4).

### Details

- Covers Plan rows 8, 9, 10; no source-file modification.

## Validation plan

- `uv run pytest tests/agent/test_tool_audit.py`; full sequence per `rules/toolchain.md`.

## Completion criteria

- The audit record shows the side effect was applied with the outcome recorded (AC-2); outcome-less records keep current behavior.

## Out of Scope

- The audit-store `audit_events` emitter gap (auditsql004 plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-007` (record in the Agent audit)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `tests/agent/test_tool_audit.py`
