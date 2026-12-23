## Goal
- Implement REQ-006: list both file servers under the exactly-once guarantee.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`.

## Assumptions
- The tool-annotation helper Plan edits `_annotate_tool` and `list_tools` of the same server files; the regions are separate.
- A cancelled call records `error`/`unexpected_error` (Plan UNK-01, recommendation applied); the documents extend the exactly-once guarantee to both file servers (UNK-02).
- The server changes (seq 03, 04) have landed.

## Design decisions
- State the guarantee and failure behavior, not code layout.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
### Procedure
- Edit the paragraph that starts `The exactly-once guarantee holds for`.
### Method
- Add file-write-mcp and file-delete-mcp to the list.
### Details
- Say that their boundary, like git-mcp, is the `AuditEmission` guard `call_tool()` builds at the start and emits from once in `finally`.
- Leave the audit-write failure policy and health paragraphs unchanged.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- Both servers are listed under the guarantee.

## Out of Scope
- `write_service.py`, `delete_service.py`, `audit.py`, `audit_store`, the event contract, and the read server.
- Changing any recorded value; a postcondition failure stays `rejected` as today.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | Exactly-once paragraph extended to file-write-mcp and file-delete-mcp with the guard shape and the cancelled-call error/unexpected_error mapping (UNK-01, UNK-02). |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-111148 | 20261223-111148 | Gates pass. |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261222-100234_mcpconv007_file-audit-single-boundary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222521_mcpconv007_file-audit-single-boundary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092736
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
