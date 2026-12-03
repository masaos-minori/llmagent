## Goal

Pass the outcome from `ToolCallResult` to the audit writer, per `REQ-007` (record in the Agent audit).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The result field exists per document 02 and the writer parameter per document 09.

## Design decisions

- This bridge is the single point where the result outcome enters the audit record; no derived or re-parsed value is used.

## Alternatives considered

- N/A: single-line bridge, no meaningful alternative once REQ-007 fixes the data path.

## Compatibility considerations

- An outcome-less result passes the empty default unchanged (AC-4).

## Security considerations

- N/A: bridge plumbing only.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/agent/tool_result_audit.py`

### Procedure
In `record_tool_exec` (line 24, which builds the event from `ToolCallResult` fields only), pass `result.write_outcome` to the audit writer.

### Method
Add the outcome to the writer call using the parameter added in document 09; keep the rest of the event construction unchanged.

### Details

- No other file is touched; the writer and event field are covered by documents 08 and 09.

## Validation plan

- Bridge passes the outcome: `uv run pytest tests/agent/test_tool_audit.py` (standalone test row, document 19).
- Full sequence per `rules/toolchain.md`.

## Completion criteria

- The audit record for a call whose result carries an outcome shows the same value, end to end from the DTO (AC-2).

## Out of Scope

- Result-handling classification (`scripts/agent/tool_runner.py`, document 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-221022 | 20261203-221022 | Executed: bridge passes result.write_outcome to the writer |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Executed: pins in document 19 cover the bridge end to end |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Related target files**: `scripts/agent/tool_result_audit.py`
