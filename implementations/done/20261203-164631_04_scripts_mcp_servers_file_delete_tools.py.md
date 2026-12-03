## Goal

Register the 2 File delete tool names against their request models at module import so delete calls are
validated through the models on `POST /v1/call_tool` (REQ-001: single validation authority).

## Scope
**Release unit**: registry helper and its registrations

- Registration only; `TOOL_LIST` entries and schemas are not changed.

## Assumptions

- `register_model_validator()` exists in `scripts/mcp_servers/tool_validators.py` (row 1, earlier seq).
- `DeleteFileRequest` and `DeleteDirectoryRequest` combine `PathMixin` with `StrictRequestModel`
  (`scripts/mcp_servers/file/delete_models.py:75`), so the strict posture comes from the model, not from this file.
- Cross-plan overlap: `scripts/mcp_servers/file/delete_models.py` is a target row of the filemcp003 Plan;
  that Plan adds the `write_outcome` response field only, which does not change `extra="forbid"`. Compatible;
  serialize so this registration lands before the response-field change.

## Design decisions

- N/A beyond the plan: one entry per `TOOL_LIST` name, same mapping as the schema export.

## Alternatives considered

- N/A: the frozen table fixes registration in this module; per-server lookup inside the delete service
  would duplicate the enforcement point.

## Implementation
### Target file
`scripts/mcp_servers/file/delete_tools.py`

### Procedure

- Build the 2-name mapping (`delete_file`, `delete_directory`).
- Register each name with `register_model_validator()` at module import.

### Method

- Import `register_model_validator` (new) from `mcp_servers.tool_validators`; no change to `TOOL_LIST`.

### Details

- The delete server validates before the dispatch call that acquires the durable dedup lease
  (`scripts/mcp_servers/file/delete_server.py:244`).

## Compatibility considerations

- `dry_run` behavior for `delete_directory` is unchanged (AC-4).
- `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 stays green.

## Security considerations

- A rejected delete call never consumes an idempotency key or reaches the service layer (AC-3).

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py` (row 7)
- `uv run pytest tests/mcp_servers/file/test_file_schema_consistency.py`
- `uv run ruff check`, `uv run mypy`, `lint-imports`

## Completion criteria

- Both delete names resolve in the registry and an unknown top-level argument is rejected over direct HTTP;
  existing valid and dry-run delete calls are unchanged.

## Out of Scope

- Read and write registrations (rows 2, 3); the write-back to the request (row 5); tests (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the name-to-model mapping and import-time registration | Completed | 20261203-181808 | 20261203-181808 | Files: scripts/mcp_servers/file/delete_tools.py |
| 2 | Add or update tests per Validation plan (row 7 document) | N/A | — | — | tests owned by row 6/7 (plan batch) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: scripts/mcp_servers/file/delete_tools.py; fast gates pass; end-of-unit full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001` (single validation authority), `AC-4` (valid calls unchanged)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `scripts/mcp_servers/file/delete_tools.py`
