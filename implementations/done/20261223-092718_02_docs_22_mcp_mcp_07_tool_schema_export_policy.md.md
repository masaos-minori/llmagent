## Goal
- Implement REQ-002: make the tool module pattern hold for a shared directory.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/22_mcp/mcp_07_tool_schema_export_policy.md`.

## Assumptions
- Other Plans edit other lines of the same documents; the edits do not overlap.
- The placeholders `<dir>` (package directory) and `<prefix>` (module name prefix) equal the server name except in `scripts/mcp_servers/file/`, where one directory holds three servers. `<name>` stays the configuration key and binary name.

## Design decisions
- State the naming rule once in the checklist; other places carry the pattern and a reference.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/22_mcp/mcp_07_tool_schema_export_policy.md`
### Procedure
- Replace the path in the opening rule sentence under `## Standard Export Name: `TOOL_LIST``.
### Method
- Reword in place; English only; no file tree and no per-file description.
### Details
- Write `scripts/mcp_servers/<dir>/<prefix>_tools.py` and add a short reference to the checklist `mcp_06_12_new-mcp-server-addition-checklist.md` for the naming rule, as a relative Markdown link.
- Leave the Verification paragraph unchanged.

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
- The opening sentence matches the file servers and refers to the checklist.

## Out of Scope
- Renaming any file or directory, code changes, and the test-path sentence in the Verification paragraph of the schema export policy.
- The code comment in `tests/mcp_servers/file/test_mcp_tools_validation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | Opening rule sentence path replaced with scripts/mcp_servers/<dir>/<prefix>_tools.py plus a relative Markdown link to the checklist. Verification paragraph left unchanged (out of scope); its citation drift reported. |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-111148 | 20261223-111148 | Gates pass; plan-level rg check empty after all four documents. |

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
- **Requirement ID**: `REQ-002`, `REQ-005`
- **Source issue**: issues/20261222-100233_mcpconv006_file-server-naming-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222246_mcpconv006_file-server-naming-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092718
- **Related target files**: `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
