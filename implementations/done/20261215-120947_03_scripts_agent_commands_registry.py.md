## Goal
Use the shared count in `_cmd_help` (``REQ-001`, `REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Use the shared count in `_cmd_help`. Not in scope: the other documents of this Plan.

## Assumptions
- The count helper consumes `diagnostics()` rows, not `llm_tool_definitions()`: `test_command_def_sync.py:99-110` stubs only `diagnostics`.
- The fallback strings stay per context (`test_cmd_mcp.py:152` and `:1280` pin two of them); only the count and the table call are extracted.
- `registry.py` already imports from `cmd_mcp.py`, so the helper import adds no module edge.
- `cmd_mcp.py:199` reads `enabled_for_llm` with a display default; it is a different expression and stays.

## Design decisions
- Extract the two duplicated expressions; keep each site's wording.

## Alternatives considered
A registry-accessor helper was rejected: the four sites share no handling.

## Implementation
### Target file
`scripts/agent/commands/registry.py`

### Procedure
1. Import `llm_visible_tool_count` from `agent.commands.cmd_mcp` beside the existing `_McpMixin` import. 2. Replace the `sum(1 for row in tool_registry.diagnostics() if row.get("enabled_for_llm"))` expression with `llm_visible_tool_count(tool_registry.diagnostics())`, keeping `str(...)` and the `N/A` branch.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `registry.py:97-107`; the reserved-command Plan edits the reserved lines of the same method (`:119-125`).

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands -q` (no existing assertion edited)
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`
- `rg -n 'get\("enabled_for_llm"\)' scripts/agent` shows one count expression; `rg -n "_TOOL_DIAGNOSTIC_HEADERS" scripts/agent/commands` shows one use

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- Unifying fallback strings, removing `None` guards, `McpStatusService.probe_all`, a registry-accessor helper.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-180352 | 20261215-180352 | Step2 clean; Files: scripts/agent/commands/registry.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-180352 | 20261215-180352 |  |
| 3 | Update documentation: none expected (output is byte-identical) | Completed | 20261215-180352 | 20261215-180352 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261214-102125_replrev007_dedup-runtime-tools-reporting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114953_replrev007_dedup-runtime-tools-reporting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120947
- **Related target files**: `scripts/agent/commands/registry.py`
