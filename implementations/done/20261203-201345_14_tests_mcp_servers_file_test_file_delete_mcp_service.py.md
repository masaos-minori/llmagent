## Goal

Assert the control response carries the outcome end to end for file and directory deletion, pinning the service-to-response propagation, per `REQ-001` (closed-vocabulary outcome on the MCP response) and `REQ-004` (populate from completion-audit failures).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The end-to-end path is complete only after the dispatch mapping (document 28) and the `DispatchResult` field (document 26) land; this row is referenced by documents 01 and 06, so it is a standalone test row.

## Design decisions

- Pins the structured field on the response, not formatter text (display text is secondary per REQ-005).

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
`tests/mcp_servers/file/test_file_delete_mcp_service.py`

### Procedure
Add end-to-end assertions: an applied delete whose completion audit failed exposes `write_outcome` on `CallToolResponse` for both file and directory tools; a normal success shows the empty default (AC-4).

### Method
Extend the existing response-shape assertions; follow the file-level steps in documents 01, 05, 06, 26, 28.

### Details

- Covers Plan rows 1 and 6; no source-file modification.
- Verification correction (2026-12-03 recheck): the Method line says "extend the existing response-shape assertions", but this file has no response-shape assertions — it tests the service layer only. Executed as: pins through `dispatch_tool` plus `_to_call_tool_response` against the service dispatch table (overlay-isolation fixture with the delete tools' declared retry policies), and the existing dry-run pins updated to unpack the text-plus-outcome pair.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py`; full sequence per `rules/toolchain.md`.

## Completion criteria

- The outcome reaches the control response for both paths (AC-1); absent-outcome responses stay valid (AC-4).

## Out of Scope

- Transport parsing (document 03); audit records (document 19).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-214202 | 20261203-214202 | Executed per the recorded correction: dispatch_tool + _to_call_tool_response pins for both tools, dry-run pins unpack the pair |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-221022 | 20261203-221022 | Targeted tests pass (85 in the three file-layer test files); full suite at end of batch |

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
- **Requirement ID**: `REQ-001` (closed-vocabulary outcome on the MCP response), `REQ-004` (populate from completion-audit failures)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `tests/mcp_servers/file/test_file_delete_mcp_service.py`
