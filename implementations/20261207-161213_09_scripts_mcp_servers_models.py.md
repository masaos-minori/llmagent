## Goal
Give the shared response model the field that carries the stable code, so the code a server decided can reach the Agent instead of stopping at the server's own result object (REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One shared response model. The field is added to the existing shape; no server's status mapping changes.

## Assumptions
- `CallToolResponse` fields end at `write_outcome` (`scripts/mcp_servers/models.py:62-85`), so there is no code field today and `DispatchResult.error_type` (`scripts/mcp_servers/dedup_gate.py:70`) has no response carrier.
- The field name stays `error_type`, the name the Agent's DTO already reads (`scripts/shared/transport_dto.py:63`) and the transport already validates (row 14); the plan records this as the design decision for UNK-04.
- The field is added with an empty default, so a server that reports nothing keeps the current serialized shape and the transport's `tool` fallback stays.
- The documented response-body shape is row 31; this row changes the model, not the document.
- Plan row 23 lists `tests/mcp_servers/test_mcp_dispatch.py`, the test row shared by rows 9, 10, and 12, so it is covered by its own document rather than as a companion here.

## Design decisions
- The response carries the code as a name from the closed registry, so the model documents the vocabulary source the same way `write_outcome` does (`scripts/mcp_servers/models.py:85-90`) rather than accepting any string.
- Display text and the code stay separate fields: `result` is the formatted text, `error_type` is the code (REQ-004).
- No new field is added for the audit outcome, because the audit record's outcome is derived from the code by the shared rule (row 4), not carried as a second value.

## Alternatives considered
- Reuse `execution_mode` to signal the failure kind: rejected, because `execution_mode` records what the call did (`preview`, `applied`, `no_op`) and cannot express which condition failed.
- Keep the code only in `DispatchResult` and let the Agent parse `detail`: rejected, because REQ-010 requires the code to reach every consumer through the existing carrier, and the transport reads `detail` as display text (`scripts/shared/http_transport.py:184-186`).

## Implementation
### Target file
`scripts/mcp_servers/models.py`
### Procedure
1. Add `error_type` to `CallToolResponse` after `write_outcome` (`scripts/mcp_servers/models.py:85`) with an empty default.
2. Document the field as the stable code from the registry in `scripts/audit_store/events.py`, with the empty value meaning no code was reported.
3. Keep the existing fields and their defaults unchanged.

### Method
Field addition to a shared response model; no serialization logic change.

### Details
- The dispatch layer fills the field in row 10; every other server keeps the empty default, so no other server's response shape changes.
- The model is in the `mcp_servers` layer and reads `WriteOutcome` from `scripts/shared/`, so the import-layer contract is unaffected (`mcp_servers must not import from agent`, 10 kept contracts).

### Companion test files
N/A: Plan row 23 (`tests/mcp_servers/test_mcp_dispatch.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` asserts the response body shape (`:151-155`, `:192-210`); the added field with an empty default keeps those assertions valid.
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` compares the tool registry and dispatch keys, not the response fields, so it is unaffected.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- A closed-vocabulary code in a machine-readable field is what keeps raw exception text and secrets out of the response (`docs/91_security/security_01_architecture-and-trust-boundaries.md`).

## Rollback considerations
N/A: revert the commit; the field is written by row 10 and read by row 14, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/models.py`, `uv run mypy scripts/mcp_servers/models.py`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The response model carries the code, the field documents the closed vocabulary as its source, and existing servers keep the empty default (REQ-010, AC-4, AC-5).

## Out of Scope
- The code vocabulary (row 3) and the dispatcher that fills the field (row 10).
- The transport parser that validates the code (row 14).
- The documented response-body shape (row 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Field name follows the plan's design decision for UNK-04; needs confirmation that no other server's envelope shape is affected. Not blocking. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Plan row 23 has its own procedure document. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is row 31 of the Plan. |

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
- **Requirement ID**: REQ-010
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/models.py`
