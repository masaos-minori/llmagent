## Goal

Register the 4 File write tool names against their request models at module import so write calls are
validated through the models on `POST /v1/call_tool` (REQ-001: single validation authority), including
the nested `EditOperation` definition.

## Scope
**Release unit**: registry helper and its registrations

- Registration only; `TOOL_LIST` entries and schemas are not changed.

## Assumptions

- `register_model_validator()` exists in `scripts/mcp_servers/tool_validators.py` (row 1, earlier seq).
- Nested rejection comes from the model graph, not from a separate registration: `EditOperation`
  (`scripts/mcp_servers/file/write_models.py:79`) is reached through `EditFileRequest.edits`
  (`scripts/mcp_servers/file/write_models.py:97`), so registering `edit_file` against `EditFileRequest` covers the item level.
- Cross-plan overlap: none for this file.

## Design decisions

- One name per `TOOL_LIST` entry, using the same model the entry's `inputSchema` is generated from, so
  discovery and enforcement read one mapping.

## Alternatives considered

- Registering `EditOperation` separately as its own tool name: rejected, it is not a tool and the
  registry is keyed by tool name.

## Implementation
### Target file
`scripts/mcp_servers/file/write_tools.py`

### Procedure

- Build the 4-name mapping (`write_file`, `edit_file`, `create_directory`, `move_file`).
- Register each name with `register_model_validator()` at module import.

### Method

- Import `register_model_validator` (new) from `mcp_servers.tool_validators`; no change to `TOOL_LIST`.

### Details

- The write servers are side-effecting, so the registration is what gates durable dedup acquisition:
  `scripts/mcp_servers/file/write_server.py:223` validates before the dispatch call that acquires the lease
  (`scripts/mcp_servers/dispatch.py:457`).

## Compatibility considerations

- `dry_run` stays an ordinary model field for write tools; existing dry-run calls pass unchanged (AC-4).
- `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 stays green: no schema change.

## Security considerations

- Unknown top-level and nested arguments become rejected before any write side effect and before the
  dedup lease is taken, so a rejected call cannot consume an idempotency key.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py` including the nested `edit_file`
  operation-item case (row 7).
- `uv run pytest tests/mcp_servers/file/test_file_schema_consistency.py`
- `uv run ruff check`, `uv run mypy`, `lint-imports`

## Completion criteria

- All 4 write names resolve in the registry; `edit_file` rejects an unknown key inside an operations item;
  existing valid and dry-run calls are unchanged.

## Out of Scope

- Read and delete registrations (rows 2, 4); the write-back to the request (row 5); tests (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the name-to-model mapping and import-time registration | Completed | 20261203-181808 | 20261203-181808 | Files: scripts/mcp_servers/file/write_tools.py |
| 2 | Add or update tests per Validation plan (row 7 document) | N/A | — | — | tests owned by row 6/7 (plan batch) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-182541 | 20261203-182541 | Files: scripts/mcp_servers/file/write_tools.py; fast gates pass; end-of-unit full suite: 17679 passed, 4 skipped (259s); diff-cover 100% (33 changed lines, >=90 gate) vs master; bandit/pre-commit Fail only on pre-existing baseline findings, changed files clean |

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
- **Requirement ID**: `REQ-001` (single validation authority, nested `EditOperation`), `AC-4` (valid calls unchanged)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `scripts/mcp_servers/file/write_tools.py`
