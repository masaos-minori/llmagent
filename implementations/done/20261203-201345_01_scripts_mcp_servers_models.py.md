## Goal

Add the optional `write_outcome` (new) field to `CallToolResponse` so the MCP control response carries the structured write outcome, per `REQ-001` (closed-vocabulary outcome on the MCP response).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The response body key is `write_outcome`; existing clients that ignore unknown keys keep working, and an absent key means no classified outcome (Plan Assumptions).
- Pydantic response models accept an optional field with an empty-string default, matching the existing `dedup_state` pattern.

## Design decisions

- Type the field with `WriteOutcome` from `scripts/shared/write_outcome.py` (single vocabulary source); the `mcp_servers -> shared` import edge is contract-legal and `shared.write_outcome` has fan-out 0 (Plan Design).
- Default `""` keeps every existing response valid (AC-4), same convention as `dedup_state` and `execution_mode`.

## Alternatives considered

- Untyped `str` field without `WriteOutcome`: rejected — the closed vocabulary must be expressed at the contract level, and the reference file keeps the spelling unchanged.

## Compatibility considerations

- Optional field with empty default is backward compatible; consumers that do not read the key are unaffected (AC-4, UNK-02 in the Plan).

## Security considerations

- N/A: field addition only, no new trust boundary.

## Rollback considerations

- N/A: revert the commit.

## Implementation
### Target file
`scripts/mcp_servers/models.py`

### Procedure
Add a `write_outcome` (new) field to `CallToolResponse` typed with `WriteOutcome`, default `""`, with a `Field(description=...)` in the existing style.

### Method
Follow the existing optional-field pattern in the same class (`dedup_state`, `execution_mode`, `side_effect_applied`): `Field(default="", description=...)`; add the import `from shared.write_outcome import WriteOutcome` (new).

### Details
- Verified field list at lines 61-83 (`result`, `is_error`, `dedup_state`, `execution_mode`, `side_effect_applied`); append the new field after `side_effect_applied` (line 83).
- No existing field or default changes.
- Blast radius at execution (2026-12-03): the exact response-shape pins in `tests/mcp_servers/test_models.py:118-126` and the four server endpoint test files (`test_github_server_endpoints.py` two pins, `test_shell_server_endpoints.py`, `test_rag_pipeline_server_endpoints.py`, `test_cicd_server_endpoints.py`) gained the `write_outcome` key; these files have no plan target row, so the pins were updated as blast radius of this field.

## Validation plan

- Field presence, default, and closed-vocabulary type: `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py` (pinned by the standalone test row, procedure document `20261203-201345_14_tests_mcp_servers_file_test_file_delete_mcp_service.py.md`).
- Full sequence per `rules/toolchain.md` (ruff, mypy, import-linter).

## Completion criteria

- `CallToolResponse` exposes `write_outcome` with an empty default; existing response tests pass; the end-to-end assertion in document 14 passes.

## Out of Scope

- No parsing or control flow in this module; the response is populated by `scripts/mcp_servers/file/delete_server.py` (document 06) through the dispatch mapping (document 28).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-212019 | 20261203-212019 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261203-221022 | 20261203-221022 | Executed: document 14 pins plus blast-radius response-shape pins in test_models.py and the four server endpoint test files updated to include write_outcome |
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
- **Requirement ID**: `REQ-001` (closed-vocabulary outcome on the MCP response)
- **Source issue**: `issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-160520_filemcp003_applied-audit-failed-outcome.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-201345
- **Related target files**: `scripts/mcp_servers/models.py`
