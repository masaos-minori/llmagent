## Goal
- Implement REQ-003: state module paths with `<dir>` and `<prefix>`.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `skills/mcp-server-add/SKILL.md`.

## Assumptions
- Other Plans edit other lines of the same documents; the edits do not overlap.
- The placeholders `<dir>` (package directory) and `<prefix>` (module name prefix) equal the server name except in `scripts/mcp_servers/file/`, where one directory holds three servers. `<name>` stays the configuration key and binary name.

## Design decisions
- State the naming rule once in the checklist; other places carry the pattern and a reference.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`skills/mcp-server-add/SKILL.md`
### Procedure
- Reword the `Module paths` paragraph under `## Existing MCP servers (reference)`.
- Change the tests-directory bullet in the completion list to `tests/mcp_servers/<dir>/`.
### Method
- Reword in place; English only; no file tree and no per-file description.
### Details
- `Module paths`: `scripts/mcp_servers/<dir>/<prefix>_server.py` (plus `<prefix>_service.py`, `<prefix>_models.py`, `<prefix>_tools.py`); define the two placeholders there in one sentence and refer to `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` for the rule; keep the `web_search` example.
- Keep `<name>` in configuration-key and binary names.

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
- No module or test directory path in the file uses `<name>`.

## Out of Scope
- Renaming any file or directory, code changes, and the test-path sentence in the Verification paragraph of the schema export policy.
- The code comment in `tests/mcp_servers/file/test_mcp_tools_validation.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-111148 | 20261223-111148 | Module paths paragraph defines <dir> and <prefix> in one sentence with the checklist reference and keeps the web_search example; completion tests bullet changed to tests/mcp_servers/<dir>/. |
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
- **Requirement ID**: `REQ-003`, `REQ-005`
- **Source issue**: issues/20261222-100233_mcpconv006_file-server-naming-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222246_mcpconv006_file-server-naming-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092718
- **Related target files**: `skills/mcp-server-add/SKILL.md`
