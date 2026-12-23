## Goal
- Implement REQ-006: make the two `Audit` bullets agree with the code.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`.

## Assumptions
- The tool-annotation helper Plan edits `_annotate_tool` and `list_tools` of the same server files; the regions are separate.
- A cancelled call records `error`/`unexpected_error` (Plan UNK-01, recommendation applied); the documents extend the exactly-once guarantee to both file servers (UNK-02).
- The characterization results (seq 02 companion) are the source of the corrected facts.

## Design decisions
- Describe one record emitted once from the call boundary.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
- Rewrite the `- **Audit:**` bullet of file-write-mcp and of file-delete-mcp.
### Method
- Keep the statements about the dedicated service record, its ordering, and the best-effort and fail-closed policies.
### Details
- `outcome`: `ok`; `rejected` for disabled `allowed_dirs` (`tool_disabled`), validation (`validation_error`), authorization (`authorization_error`), and any error result of the handler, which includes a postcondition failure; `error` (`unexpected_error`) for any other exception. Remove the claims that the dispatch result gives `error` and that a postcondition failure is recorded as `error`.
- `details_json` carries `requested_target` (the root-relative or hashed identifier); remove the claim that it is not supplied. `canonical_target` is not supplied.
- The logical-call id is the `idempotency_key_hash` field, not `detail=call=<id>`.
- Name `tests/mcp_servers/file/test_file_call_tool_audit_branches.py` (new) as the proving test.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- Both bullets agree with the characterization tests.

## Out of Scope
- `write_service.py`, `delete_service.py`, `audit.py`, `audit_store`, the event contract, and the read server.
- Changing any recorded value; a postcondition failure stays `rejected` as today.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | Both Audit bullets rewritten from the characterization results: one emission from the call boundary, the outcome mapping, target_id via path_identifier, requested_target in details_json, and idempotency_key_hash as the logical-call id; the dedicated-record and best-effort statements kept. |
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
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
