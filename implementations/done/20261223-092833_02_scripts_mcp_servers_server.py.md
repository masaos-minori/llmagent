## Goal
- Implement REQ-002: add one shared availability helper.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/mcp_servers/server.py`.

## Assumptions
- The file audit boundary Plan edits `call_tool` and the audit helpers of the same server files; the regions are separate.
- `server_key` moving after `disabled_reason` in each entry is accepted (Plan UNK-01, recommendation applied): every consumer parses the body.

## Design decisions
- Define it beside `build_tools_response()`, so no new import edge appears.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Procedure
- Add the function just above `build_tools_response()`.
### Method
- `with_availability` (new): `(tool: McpTool, enabled: bool, disabled_reason: str) -> dict[str, Any]`.
### Details
- Return `{**tool, "enabled": enabled, "disabled_reason": disabled_reason}` with a one-line docstring; it does not set `server_key`.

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
- The function exists once; the other six servers are untouched.

## Out of Scope
- The other six servers, audit emission, availability semantics, documentation, and the `server_key = "git"` class attribute.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-102600 | 20261223-103157 | Files: scripts/mcp_servers/server.py (with_availability), tests/mcp_servers/test_tools_endpoint_annotation.py (helper unit test) |
| 2 | Add or update tests per Validation plan | Completed | 20261223-102600 | 20261223-103157 | Files: scripts/mcp_servers/server.py (with_availability), tests/mcp_servers/test_tools_endpoint_annotation.py (helper unit test) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-105345 | 20261223-105345 | Validation-plan pytest command: 50 passed; targeted selection run 20570 passed / 1 skipped; ruff/mypy/lint-imports (10 kept, 0 broken)/check_import_cycles clean; run_validation_gates all Pass; Steps 5-6: matched docs/00_index.md MCP row 'MCP server implementation'; its reference docs (mcp_02_01:174, mcp_07:32, mcp_07:51) already describe the handler annotating its own TOOL_LIST through build_tools_response() and server_key as added by build_tools_response(), so no edit was needed (Plan Documentation Impact: None required) end-of-batch run (run_validation_gates.py --full --only pytest,diff-cover): pytest Pass, diff-cover Pass (100% of the 3 measured added lines; scripts/mcp_servers/file/*_server.py are coverage-omitted by pyproject [tool.coverage.run]) |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261222-100235_mcpconv008_tool-annotation-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-222837_mcpconv008_tool-annotation-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-092833
- **Related target files**: `scripts/mcp_servers/server.py`
