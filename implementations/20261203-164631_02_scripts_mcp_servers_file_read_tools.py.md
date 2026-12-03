## Goal

Register the 9 File read tool names against their request models at module import so the shared
registry can validate them on `POST /v1/call_tool` (REQ-001: request model as the single validation
authority).

## Scope
**Release unit**: registry helper and its registrations

- Registration only: the existing `TOOL_LIST` entries and their schemas are not changed.

## Assumptions

- `register_model_validator()` exists in `scripts/mcp_servers/tool_validators.py` (row 1, earlier seq); this
  document depends on row 1 landing first.
- The mapping is not one-name-per-model: `list_directory` and `list_directory_with_sizes` share
  `ListDirectoryRequest` (`scripts/mcp_servers/file/read_tools.py:40` and `scripts/mcp_servers/file/read_tools.py:58`), so the
  registration table must map names individually rather than derive names from model class names.
- Cross-plan overlap: none for this file.

## Design decisions

- Register from the same module-level table that `build_input_schema()` already uses, so the schema
  source and the validation source stay one mapping (`skills/DESIGN.md` single-source rule).

## Alternatives considered

- Deriving the name from the model class name: rejected, `list_directory_with_sizes` breaks the
  derivation and would silently register the wrong key.

## Implementation
### Target file
`scripts/mcp_servers/file/read_tools.py`

### Procedure

- Build a name-to-model mapping covering the 9 `TOOL_LIST` names.
- Register each name with `register_model_validator()` at module import.

### Method

- Import `register_model_validator` (new) from `mcp_servers.tool_validators`; no change to `TOOL_LIST`
  contents or field order.

### Details

- Import-time registration is what makes the route handler's `req.validate_args()` call effective for
  these names (`scripts/mcp_servers/file/read_server.py:185`).

## Compatibility considerations

- `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 pins `inputSchema` equality with
  `build_input_schema(model)`; registration adds no schema change, so that assertion stays green.
- The server imports this module at startup (`scripts/mcp_servers/file/read_server.py:39`), so registration
  completes before the first request is served.

## Security considerations

- Makes `extra="forbid"` effective on the wire for read tools; read tools have no side effects, so the
  change adds rejection only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_call_tool_validation.py` (wire-level unknown-field cases, row 7).
- `uv run pytest tests/mcp_servers/file/test_file_schema_consistency.py`
- `uv run ruff check`, `uv run mypy`, `lint-imports` (new edge `mcp_servers.file.read_tools → mcp_servers.tool_validators`).

## Completion criteria

- Every one of the 9 read tool names resolves in the registry to the model its `inputSchema` was
  generated from, and an unknown top-level argument is rejected over direct HTTP.

## Out of Scope

- The write and delete tool registrations (rows 3, 4); the validated-dump write-back (row 5); tests (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the name-to-model mapping and import-time registration | Pending | — | — | |
| 2 | Add or update tests per Validation plan (row 7 document) | Pending | — | — | |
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
- **Requirement ID**: `REQ-001` (single validation authority), `AC-4` (valid calls and schema export unchanged)
- **Source issue**: `issues/done/20261130-093453_filemcp001_file-tool-request-contract.md` (the Plan records it as `issues/`; the issue file is archived in `issues/done/`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261203-154409_filemcp001_file-tool-request-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-164631
- **Related target files**: `scripts/mcp_servers/file/read_tools.py`
