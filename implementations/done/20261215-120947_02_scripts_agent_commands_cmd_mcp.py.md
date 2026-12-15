## Goal
Add the count and table helpers and use them (``REQ-001`, `REQ-002`, `REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Add the count and table helpers and use them. Not in scope: the other documents of this Plan.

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
`scripts/agent/commands/cmd_mcp.py`

### Procedure
1. Complete the companion test first. 2. Add module-level `llm_visible_tool_count(diag_rows: Sequence[Mapping[str, Any]]) -> int` returning the number of rows with a truthy `enabled_for_llm`. 3. Add `_write_tool_table(self, diag_rows)` that calls `self._out.write_table(_TOOL_DIAGNOSTIC_HEADERS, _format_tool_diagnostic_rows(diag_rows))`. 4. Use the count helper in `_write_tool_summary` (replacing the `llm_visible` sum) and the table helper in `_write_tool_diagnostics` and `_cmd_mcp_tools`. 5. Do not touch any message text or `None` guard.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `cmd_mcp.py:187-200,281-297,373-400,435-449`. Names created here: `llm_visible_tool_count` (new), `_write_tool_table` (new). Import `Mapping` from `collections.abc` if not present.

### Companion test files
- `tests/agent/commands/test_cmd_mcp.py`
  - Procedure: Add a unit test for `llm_visible_tool_count` (new): empty rows give 0, none visible gives 0, mixed rows count only truthy `enabled_for_llm`, rows lacking the key do not count.
  - Validation: `uv run pytest tests/agent/commands/test_cmd_mcp.py` passes and no existing assertion is edited.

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
| 1 | Apply the change in this file | Completed | 20261215-180352 | 20261215-180352 | Step2 clean; Files: scripts/agent/commands/cmd_mcp.py, tests/agent/commands/test_cmd_mcp.py; OUT-OF-SCOPE FALLOUT (generated, plan archived, owner precedent): registry/manifests/agent_api.yaml and docs/23_agent/agent_14_reference-api-subpackages-generated.md regenerated for the new public helper llm_visible_tool_count (the drift test caught it) |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261214-102125_replrev007_dedup-runtime-tools-reporting.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-114953_replrev007_dedup-runtime-tools-reporting.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-120947
- **Related target files**: `scripts/agent/commands/cmd_mcp.py`, `tests/agent/commands/test_cmd_mcp.py`
