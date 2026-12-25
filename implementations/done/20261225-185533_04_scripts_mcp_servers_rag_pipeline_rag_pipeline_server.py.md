## Goal
Annotate every MCP `/v1/tools` body through `server.with_availability()`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify `list_tools` to call `with_availability()`.

## Assumptions
N/A: none

## Design decisions
- Comprehension `with_availability(t, *_x_tool_availability(..., t["name"]))`, the form `git_server.py` uses; github keeps its single evaluation and passes the same pair to each tool. The helper returns the same three-part merge as each literal. The availability functions are still called once per tool.

## Alternatives considered
N/A: single function-level refactor without contract impact.

## Implementation
### Target file
`scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
### Procedure
Modify `list_tools` to call `with_availability()`.
### Method
Edit in place; no behavior change.
### Details
Comprehension `with_availability(t, *_x_tool_availability(..., t["name"]))`, the form `git_server.py` uses; github keeps its single evaluation and passes the same pair to each tool. The helper returns the same three-part merge as each literal. The availability functions are still called once per tool.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Endpoint annotation tests and mypy.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/mcp_servers/ -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n '"disabled_reason":' scripts/mcp_servers` matches only `server.py`. `tests/mcp_servers/` passes with no test edits.

## Out of Scope
Availability rules, `build_tools_response()`, `call_tool` handlers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-165155_toolavail001_reuse-availability-annotation-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-185440_toolavail001_reuse-availability-annotation-helper.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-185533
- **Related target files**: `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`
