## Goal
- Implement REQ-001: state the module path rule once, with the launcher dependency.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`.

## Assumptions
- Other Plans edit other lines of the same documents; the edits do not overlap.
- The placeholders `<dir>` (package directory) and `<prefix>` (module name prefix) equal the server name except in `scripts/mcp_servers/file/`, where one directory holds three servers. `<name>` stays the configuration key and binary name.

## Design decisions
- State the naming rule once in the checklist; other places carry the pattern and a reference.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
### Procedure
- Replace the first checklist line (the `_server.py` creation step) and add the naming rule directly with it.
### Method
- Reword in place; English only; no file tree and no per-file description.
### Details
- Checklist line: create `scripts/mcp_servers/<dir>/<prefix>_server.py` (inherit from `MCPServer`, override `dispatch()`).
- Rule: a server lives in a package directory under `scripts/mcp_servers/`; its entry module's file name ends in `_server.py` and defines the `MCPServer` subclass, because `scripts/mcp_launcher.py` discovers servers by that suffix; a directory with one server uses the server name for `<dir>` and `<prefix>` (`<prefix>_server.py`, `<prefix>_tools.py`); a directory with several servers (`file/`) names each server's modules by role.
- Name only the suffix and the launcher file; do not describe the launcher logic.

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
- The suffix dependency appears once, in this file, with a reference to `scripts/mcp_launcher.py`.

## Out of Scope
- Renaming any file or directory, code changes, and the test-path sentence in the Verification paragraph of the schema export policy.
- The code comment in `tests/mcp_servers/file/test_mcp_tools_validation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | First checklist line replaced with <dir>/<prefix>_server.py; naming rule added with the scripts/mcp_launcher.py suffix reference. Citation drifted +2 lines from a later edit; implemented at the real position. |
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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: issues/20261222-100233_mcpconv006_file-server-naming-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222246_mcpconv006_file-server-naming-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092718
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
