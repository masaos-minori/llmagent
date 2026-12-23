## Goal
- Implement REQ-004: use `<dir>` and `<prefix>` in every module and directory path.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `skills/mcp-server-add/workflow.md`.

## Assumptions
- Other Plans edit other lines of the same documents; the edits do not overlap.
- The placeholders `<dir>` (package directory) and `<prefix>` (module name prefix) equal the server name except in `scripts/mcp_servers/file/`, where one directory holds three servers. `<name>` stays the configuration key and binary name.

## Design decisions
- State the naming rule once in the checklist; other places carry the pattern and a reference.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`skills/mcp-server-add/workflow.md`
### Procedure
- Edit the existing-server check (`ls scripts/mcp_servers/<name>/`), the Step 1 file list, the two check rows for `_server.py` and `_models.py`, the syntax-check row, the deploy note on Python files, the `ENTRIES` example, the `BINARY_SOURCES` staleness path, the `http_port` command, and the two test-directory bullets and command of Step 5.
- Define `<dir>` and `<prefix>` in one sentence where they first appear.
### Method
- Reword in place; English only; no file tree and no per-file description.
### Details
- Module files become `<prefix>_server.py`, `<prefix>_service.py`, `<prefix>_models.py`, `<prefix>_tools.py` under `scripts/mcp_servers/<dir>/`.
- `ENTRIES` example: `mcp_servers.<dir>.<prefix>_server:mcp_<name>:<ServerClass>:<name>_mcp_server.toml`.
- The `http_port` command names `scripts/mcp_servers/<dir>/<prefix>_server.py`; test paths are `tests/mcp_servers/<dir>/`.
- Keep `<name>` for `config/<name>_mcp_server.toml`, `[mcp_servers.<name>]`, `mcp_<name>`, and log searches. Do not rename any heading.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` passes (docs content policy, skill references, heading cycles).
- `rg -n "<name>/<name>_|<server_name>/<server_name>_" docs skills` returns no line after all four documents are edited.
- `git diff --stat` lists only the four documents of this Plan.

## Completion criteria
- `rg -n "mcp_servers/<name>|<name>\.<name>_" skills` returns no line.

## Out of Scope
- Renaming any file or directory, code changes, and the test-path sentence in the Verification paragraph of the schema export policy.
- The code comment in `tests/mcp_servers/file/test_mcp_tools_validation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | Definition sentence added at first appearance; edited the existing-server check, Step 1 file list, the two check rows, syntax-check row, deploy note, ENTRIES example, BINARY_SOURCES path, http_port command, and the two Step 5 test bullets and command. <name> kept for config key, section, binary, and log names. |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-111148 | 20261223-111148 | Gates pass; completion-criteria rg still matches skills/python-design/workflow.md:101, outside this procedure's target file (report-only). |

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
- **Requirement ID**: `REQ-004`, `REQ-005`
- **Source issue**: issues/20261222-100233_mcpconv006_file-server-naming-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222246_mcpconv006_file-server-naming-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092718
- **Related target files**: `skills/mcp-server-add/workflow.md`
