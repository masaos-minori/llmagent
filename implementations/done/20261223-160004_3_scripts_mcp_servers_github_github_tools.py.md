## Goal
The tool-list docstring and comment name only files that exist (REQ-001, REQ-002).

## Scope
**Release unit**: docstrings and baseline
- In scope: `scripts/mcp_servers/github/github_tools.py`.
- Out of scope: Code.

## Assumptions
- srvref004 is implemented, so `__init__.py` already has the lazy alias; only its docstring changes here.
- A new description has no second em-dash, which the checker would report as `empty description`.

## Design decisions
- Drop the layout and endpoint blocks and keep a one-line description per module, so no list can drift again.

## Alternatives considered
N/A: correcting the lists was rejected because `ls` and the route decorators already state them.

## Implementation
### Target file
`scripts/mcp_servers/github/github_tools.py`

### Procedure
Replace the module docstring and correct the `TOOL_LIST` comment.

### Method
Edit the file.

### Details
- Docstring: `scripts/mcp_servers/github/github_tools.py — MCP tool schema definitions for the github-mcp server (inputSchema format), combined from the tools_* domain modules.`
- Comment: `# Canonical export — github_server.py imports TOOL_LIST.` becomes `# Canonical export: github_server.py imports TOOL_LIST.` (keep exactly one em-dash-free wording).
- `rg -n 'tools\.py|server\.py' scripts/mcp_servers/github/github_tools.py` returns nothing afterwards.

## Compatibility considerations
Docstring and comment only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`: no new violation.
- `uv run pytest tests/mcp_servers/github/test_github_tool_schema.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-3`: no `tools.py` or `server.py` remains.

## Out of Scope
- Code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-160141 | 20261223-160141 | Implemented; checker passes |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-160141 | 20261223-160141 | Implemented; checker passes |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-160141 | 20261223-160141 | Implemented; checker passes |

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
- **Source issue**: issues/20261223-004350_srvref005_github-stale-docstrings.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021250_srvref005_github-stale-docstrings.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-160004
- **Related target files**: `scripts/mcp_servers/github/github_tools.py`
