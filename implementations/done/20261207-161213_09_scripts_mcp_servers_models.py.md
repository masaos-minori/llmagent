## Goal
Give the shared response model the field that carries the stable code, so the code a server decided can reach the Agent instead of stopping at the server's own result object (REQ-010).

## Scope
**Release unit**: Code carrier and audit derivation
One shared response model. The field is added to the existing shape; no server's status mapping changes.

## Assumptions
- `CallToolResponse` fields end at `write_outcome` (`scripts/mcp_servers/models.py:62-91`, the field at `:85`), so there is no code field today and `DispatchResult.error_type` (`scripts/mcp_servers/dedup_gate.py:70`) has no response carrier.
- The field name stays `error_type`, the name the Agent's DTO already reads (`scripts/shared/transport_dto.py:63`) and the transport already validates (row 14); the plan records this as the design decision for UNK-04.
- The field is added with an empty default, so a server that reports nothing keeps the current serialized shape and the transport's `tool` fallback stays.
- The documented response-body shape is row 31; this row changes the model, not the document.
- Plan row 23 lists `tests/mcp_servers/test_mcp_dispatch.py`, the test row shared by rows 9, 10, and 12, so it is covered by its own document rather than as a companion here.

## Design decisions
- The response carries the code as a name from the closed set in `scripts/shared/error_codes.py`, so the model documents the vocabulary source the same way `write_outcome` does (`scripts/mcp_servers/models.py:85-91`) rather than accepting any string.
- Display text and the code stay separate fields: `result` is the formatted text, `error_type` is the code (REQ-004).
- No new field is added for the audit outcome, because the audit record's outcome is derived from the code by the shared rule (row 4), not carried as a second value.

## Alternatives considered
- Reuse `execution_mode` to signal the failure kind: rejected, because `execution_mode` records what the call did (`preview`, `applied`, `no_op`) and cannot express which condition failed.
- Keep the code only in `DispatchResult` and let the Agent parse `detail`: rejected, because REQ-010 requires the code to reach every consumer through the existing carrier, and the transport reads `detail` as display text (`scripts/shared/http_transport.py:184-186`).

## Implementation
### Target file
`scripts/mcp_servers/models.py`
### Procedure
1. Add `error_type` (new) to `CallToolResponse` after `write_outcome` (`scripts/mcp_servers/models.py:85`) with an empty default.
2. Document the field as the stable code from the closed set in `scripts/shared/error_codes.py`, with the empty value meaning no code was reported.
3. Keep the existing fields and their defaults unchanged.

### Method
Field addition to a shared response model; no serialization logic change.

### Details
- The dispatch layer fills the field in row 10; every other server keeps the empty default, so no other server's response shape changes.
- The model is in the `mcp_servers` layer and reads `WriteOutcome` from `scripts/shared/`, so the import-layer contract is unaffected (`mcp_servers must not import from agent`, 10 kept contracts).

### Companion test files
N/A: Plan row 23 (`tests/mcp_servers/test_mcp_dispatch.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` asserts the response body as an exact shape (`:161-168` in `test_dispatches_known_tool_and_audit_logs`, defined at `:140-169`), so the added field with an empty default breaks that equality and the expected shape gains the field. The test row for this file is Plan row 22 (procedure 22), which owns the assertion update; the `is_error` pins are at `:134` and `:214`.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-170000 | 20261208-171000 | Step 3b recorded: the field type stays str, because the vocabulary is a 44-member set validated at the boundary (procedure 13 decision, scripts/shared/transport_dto.py:63) and a Literal of the set would be a second copy of the vocabulary, so the description names scripts/shared/error_codes.py as the source instead of typing it. Implemented: error_type added after write_outcome with an empty default, and the description states that the empty value means no code was reported. Order note: this row landed before row 10, which fills the field, per the owner decision on 2026-12-08. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Plan row 23 (tests/mcp_servers/test_mcp_dispatch.py) carries its own procedure document, so no test is written here. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-192500 | 20261208-192500 | ruff format --check and ruff check pass, the CI mypy invocation reports no issues in 721 source files, import-linter reports 10 kept 0 broken, and check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table_check, and run_validation_gates pass. The exact-shape response-body pin that this row was blocked on now passes, because procedure 08 (plan row 22) added error_type to the pinned body; tests/mcp_servers/shell/test_shell_server_endpoints.py passes 11 tests. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 31 of the Plan, not this row. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | The exact-shape response-body pin in `tests/mcp_servers/shell/test_shell_server_endpoints.py` asserted the body without `error_type`, so this row could not pass while the pin was owned by plan row 22. Procedure 08 updated the pin, which resolved the blocker. | Yes | 2026-12-08 |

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
