## Goal
- Implement REQ-002 and REQ-003: use the shared helper and the module key constant.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/mcp_servers/git/git_server.py`.

## Assumptions
- The file audit boundary Plan edits `call_tool` and the audit helpers of the same server files; the regions are separate.
- `server_key` moving after `disabled_reason` in each entry is accepted (Plan UNK-01, recommendation applied): every consumer parses the body.
- `with_availability` exists in `scripts/mcp_servers/server.py` (seq 02) and the characterization test is green.

## Design decisions
- The helper attaches only the availability fields; `build_tools_response()` adds `server_key`.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/mcp_servers/git/git_server.py`
### Procedure
- Delete `_annotate_tool`, add `with_availability` (new) to the `mcp_servers.server` import list, and edit `list_tools`.
### Method
- In `list_tools`, for each tool call `_git_tool_availability(_cfg, t["name"])` and pass the pair to `with_availability`.
### Details
- Pass `GIT_SERVER_KEY` to `build_tools_response()` in place of the string literal.
- Keep the `cast` to `list[McpTool]` if mypy needs it; drop unused imports.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/mcp_servers/test_tools_endpoint_annotation.py tests/mcp_servers/git/test_tools_endpoint.py tests/mcp_servers/test_tool_schema_contract.py -q` passes.
- `uv run ruff check`, `uv run mypy`, `uv run lint-imports`, `uv run python tools/check_import_cycles.py` report no new finding.
- Deploy hand-off (`skills/deploy/SKILL.md`) after the whole Plan lands.

## Completion criteria
- No `_annotate_tool` and no `"git"` literal remains in `list_tools`; `rg -n "_annotate_tool" scripts` returns no line.

## Out of Scope
- The other six servers, audit emission, availability semantics, documentation, and the `server_key = "git"` class attribute.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | |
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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261222-100235_mcpconv008_tool-annotation-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222837_mcpconv008_tool-annotation-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092833
- **Related target files**: `scripts/mcp_servers/git/git_server.py`
